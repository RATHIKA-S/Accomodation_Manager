from datetime import date, timedelta
from decimal import Decimal
from secrets import token_urlsafe
from unittest import skipUnless

from django.contrib.auth.models import User
from django.db import IntegrityError, connection, transaction
from django.test import Client, TestCase
from django.utils.timezone import localdate

from .models import Bed, Building, Floor, Hiring, Resident, Room, Stay, Ticket
from .services import forecast, next_month, statement


class HousingTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.today = localdate()
        cls.staff = User.objects.create_user("manager", is_staff=True)
        cls.user = User.objects.create_user("resident")
        cls.building = Building.objects.create(
            name="Building B", policy="Any", distance=3
        )
        floor = Floor.objects.create(building=cls.building, number=1)
        cls.room = Room.objects.create(
            floor=floor, number="101", kind="Shared", policy="Same", rent=900
        )
        cls.beds = [Bed.objects.create(room=cls.room, label=str(i)) for i in range(4)]
        cls.other = Room.objects.create(
            floor=floor, number="102", kind="Single", policy="Any", rent=1200
        )
        cls.single = Bed.objects.create(room=cls.other, label="A")
        cls.people = [
            Resident.objects.create(
                name=f"Person {i}",
                employee=f"E{i}",
                department="IT",
                gender=g,
                nationality="Indian",
                shift="Day",
                start=cls.today - timedelta(days=100),
                end=cls.today + timedelta(days=365),
                user=cls.user if i == 0 else None,
            )
            for i, g in enumerate(("Female", "Female", "Male"))
        ]

    def setUp(self):
        self.client.force_login(self.staff)

    def post(self, endpoint, body, expected=200):
        res = self.client.post(
            "/api/" + endpoint, body, content_type="application/json"
        )
        self.assertEqual(res.status_code, expected, res.content)
        if expected >= 400:
            self.assertEqual(res.json()["error"]["status"], expected)
        return res.json()

    def allocate(
        self, person=0, bed=0, start=0, end=10, expected=201, action="reserve"
    ):
        return self.post(
            "stays",
            dict(
                resident=self.people[person].pk,
                bed=self.beds[bed].pk,
                start=self.today + timedelta(days=start),
                end=self.today + timedelta(days=end),
                action=action,
                issued="Key, bed",
            ),
            expected,
        )

    def check_in(self):
        return "stays/" + str(self.allocate(start=-2, action="checkin")["id"])

    def test_bed_and_resident_cannot_overlap_but_boundaries_can_touch(self):
        self.allocate()
        self.allocate(person=1, start=9, end=11, expected=409)
        self.allocate(bed=1, expected=409)
        self.allocate(person=1, start=10, end=20)
        self.assertEqual(Stay.objects.count(), 2)

    def test_cancel_frees_bed_and_duplicate_cancel_is_conflict(self):
        path = "stays/" + str(self.allocate()["id"])
        self.post(path, {"action": "cancel"})
        self.post(path, {"action": "cancel"}, 409)
        self.allocate(person=1)

    def test_maintenance_and_manual_holds(self):
        self.post(f"rooms/{self.room.pk}/status", {"status": "Under Maintenance"})
        self.allocate(expected=409)
        self.post(f"rooms/{self.room.pk}/status", {"status": "Available"})
        self.post(f"beds/{self.beds[0].pk}/status", {"status": "Reserved"})
        self.allocate(expected=409)
        self.allocate(bed=1)
        self.post(f"rooms/{self.room.pk}/status", {"status": "Under Maintenance"}, 409)

    def test_building_policy(self):
        Building.objects.update(policy="Male")
        self.allocate(expected=409)

    def test_roommates_policy(self):
        self.allocate()
        self.allocate(person=2, bed=1, expected=409)
        self.allocate(person=1, bed=1)

    def test_invalid_dates_and_contract(self):
        self.allocate(end=-1, expected=400)
        self.allocate(end=0, expected=400)
        self.allocate(end=400, expected=400)
        path = self.check_in()
        self.post(
            path,
            dict(
                action="checkout", date=self.today - timedelta(days=3), returned="Key"
            ),
            400,
        )
        self.assertEqual(Stay.objects.get().state, "Occupied")

    def test_transfer_rolls_back_on_conflict_then_changes_rate(self):
        path = self.check_in()
        self.allocate(person=1, bed=1)
        change = dict(
            action="transfer", date=self.today, returned="Old key", issued="New key"
        )
        self.post(path, dict(change, bed=self.beds[1].pk), 409)
        self.assertEqual(Stay.objects.get(state="Occupied").bed, self.beds[0])
        self.post(path, dict(change, bed=self.single.pk))
        old = Stay.objects.get(state="Completed")
        new = Stay.objects.get(state="Occupied")
        self.assertEqual((old.end, old.returned), (new.start, "Old key"))
        self.assertEqual((new.rate, new.issued), (1200, "New key"))

    def test_checkin_checkout_inventory(self):
        path = "stays/" + str(self.allocate()["id"])
        self.post(path, dict(action="checkin", start=self.today), 400)
        self.post(
            path,
            dict(action="checkin", start=self.today - timedelta(days=1), issued="Key"),
        )
        self.post(path, dict(action="checkout", date=self.today, returned="Key"))
        self.assertEqual(Stay.objects.get().state, "Completed")
        self.allocate(person=1)

    def test_partial_month_leap_year_and_month_boundary(self):
        person = self.people[0]
        Stay.objects.create(
            resident=person,
            bed=self.single,
            start=date(2024, 2, 27),
            end=date(2024, 3, 2),
            state="Completed",
            rate=1000,
        )
        self.assertEqual(
            statement(person, date(2024, 2, 1))["total"], Decimal("103.45")
        )
        self.assertEqual(statement(person, date(2024, 3, 1))["total"], Decimal("32.26"))

    def test_statement_excludes_reservations_and_includes_deductions(self):
        self.allocate()
        month = self.today.strftime("%Y-%m")
        self.post(
            "deductions",
            dict(
                resident=self.people[0].id,
                month=month,
                description="Key",
                amount="2.75",
            ),
            201,
        )
        result = self.client.get(
            "/api/statement", dict(month=month, resident=self.people[0].id)
        )
        self.assertEqual(result.json()["total"], "2.75")

    def test_query_and_suggestion(self):
        self.allocate()
        params = dict(
            start=self.today,
            end=self.today + timedelta(days=3),
            resident=self.people[1].id,
        )
        results = self.client.get("/api/vacancies", params).json()["results"]
        self.assertEqual(results[0]["score"], 97)
        params["q"] = "free beds in Building B for 3 people from the same team"
        results = self.client.get("/api/vacancies", params).json()["results"]
        self.assertEqual(len(results), 1)
        self.assertEqual(len(results[0]["beds"]), 3)
        params["resident"] = self.people[2].pk
        self.assertFalse(self.client.get("/api/vacancies", params).json()["results"])

    def test_forecast_counts_departures_and_cumulative_hires(self):
        self.allocate(end=60)
        Hiring.objects.create(month=next_month(self.today), count=4)
        result = forecast(self.today, 3)
        self.assertEqual(len(result), 3)
        self.assertEqual((result[-1]["demand"], result[-1]["shortage"]), (4, 1))

    def test_resident_privacy_and_work_order_lifecycle(self):
        self.check_in()
        self.client.force_login(self.user)
        self.post("rooms", {}, 403)
        result = self.client.get("/api/state").json()
        self.assertEqual(len(result["residents"]), 1)
        self.assertNotIn("beds", result)
        statement_data = self.client.get(
            "/api/statement", {"resident": self.people[1].pk, "month": "2025-05"}
        )
        self.assertEqual(statement_data.json()["name"], self.people[0].name)
        path = "tickets/" + str(
            self.post("tickets", dict(issue="Tap", resident=self.people[1].pk), 201)[
                "id"
            ]
        )
        self.assertEqual(Ticket.objects.get().resident, self.people[0])
        self.post(path, {}, 403)
        self.client.force_login(self.staff)
        self.post(path, dict(state="Closed", resolution="Done"), 409)
        self.post(path, dict(state="Assigned", technician="Sam"))
        self.post(path, dict(state="In progress"))
        self.post(path, dict(state="Closed", resolution="Fixed"))
        self.post(path, dict(state="Assigned", technician="Sam"), 409)

    def test_signup_cannot_elevate_and_password_is_hashed(self):
        self.client.logout()
        self.post("buildings", {}, 401)
        secret = token_urlsafe(20)
        profile = dict(
            email="x@example.test",
            password=secret,
            is_staff=True,
            role="Admin",
            name="Casey",
            employee="C1",
            gender="Other",
            shift="Day",
            department="IT",
            nationality="Indian",
            start="2025-04-01",
            end="2026-06-01",
        )
        self.post("signup", profile, 201)
        user = User.objects.get(email=profile["email"])
        self.assertFalse(user.is_staff)
        self.assertNotEqual(user.password, secret)
        self.post("logout", {})
        self.post("login", dict(email=user.email, password=secret))
        self.assertEqual(self.client.get("/api/state").json()["role"], "Resident")

    def test_only_admin_can_create_manager(self):
        self.post("managers", {}, 403)
        self.staff.is_superuser = True
        self.staff.save()
        self.post(
            "managers",
            dict(email="manager@example.test", password=token_urlsafe(20)),
            201,
        )
        self.assertTrue(User.objects.get(email="manager@example.test").is_staff)

    def test_error_envelope_and_csrf(self):
        self.assertEqual(self.client.get("/api/stays").status_code, 405)
        self.post("stays", {}, 400)
        self.post("stays/12345", {}, 404)
        response = Client(enforce_csrf_checks=True).post(
            "/api/login", {}, content_type="application/json"
        )
        self.assertEqual(response.json()["error"]["status"], 403)

    @skipUnless(connection.vendor == "postgresql", "PostgreSQL-only database invariant")
    def test_database_itself_rejects_overlap(self):
        self.allocate()
        with self.assertRaises(IntegrityError), transaction.atomic():
            Stay.objects.create(
                resident=self.people[1],
                bed=self.beds[0],
                start=self.today,
                end=self.today + timedelta(days=2),
                rate=900,
            )

    def test_room_qr_is_different_per_room_and_only_staff_can_generate(self):
        first = f"/api/rooms/{self.room.pk}/qr"
        other = f"/api/rooms/{self.other.pk}/qr"
        result = self.client.get(first, secure=True).json()
        self.assertEqual(
            result["url"], f"https://testserver/?maintenance={self.room.pk}"
        )
        self.assertTrue(result["png"].startswith("data:image/png;base64,"))
        self.assertNotEqual(
            result["png"], self.client.get(other, secure=True).json()["png"]
        )
        self.assertEqual(self.client.get("/api/rooms/999999/qr").status_code, 404)
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(first).status_code, 403)
        self.client.logout()
        self.assertEqual(self.client.get(first).status_code, 401)

    def test_qr_uses_configured_hosted_origin(self):
        with self.settings(QR_ORIGIN="https://staywell.example"):
            result = self.client.get(f"/api/rooms/{self.room.pk}/qr").json()
            self.assertEqual(
                result["url"], f"https://staywell.example/?maintenance={self.room.pk}"
            )

    def test_scanned_request_checks_current_assignment(self):
        self.check_in()
        self.client.force_login(self.user)
        self.post("tickets", {"room": self.other.id, "issue": "Wrong room"}, 403)
        self.assertFalse(Ticket.objects.exists())
        self.post("tickets", {"room": self.room.id, "issue": "Leaking sink"}, 201)
        request = Ticket.objects.get()
        self.assertEqual(request.room, self.room)
        self.assertEqual(request.resident, self.people[0])

    def test_stale_qr_after_transfer(self):
        path = self.check_in()
        self.post(
            path,
            dict(
                action="transfer",
                date=self.today,
                bed=self.single.id,
                issued="New key",
                returned="Old key",
            ),
        )
        self.client.force_login(self.user)
        self.post("tickets", {"room": self.room.id, "issue": "Stale form"}, 403)
        self.post("tickets", {"room": self.other.id, "issue": "New room"}, 201)
        self.assertEqual(Ticket.objects.get().room, self.other)
