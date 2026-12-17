"""Same-origin JSON API. Only staff can change housing and payroll records."""

import json
import logging
from functools import wraps

import segno
from django import forms
from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.core.exceptions import RequestDataTooBig, ValidationError
from django.db import IntegrityError, transaction
from django.http import HttpResponse, JsonResponse
from django.utils.timezone import localdate
from django.views.decorators.cache import never_cache

from .models import (
    Bed,
    Building,
    Deduction,
    Floor,
    Hiring,
    Resident,
    Room,
    Stay,
    Ticket,
    WriteLock,
)
from .resident_import import ResidentForm, import_residents, template
from .services import (
    Problem,
    beds,
    checkout,
    forecast,
    place,
    require,
    search,
    statement,
    validate_stay,
)

log = logging.getLogger(__name__)


def error(message, status):
    return JsonResponse(
        {"error": {"message": message, "status": status}}, status=status
    )


def csrf_error(request, reason=""):
    return error("Session token expired. Refresh the page.", 403)


def missing(request, exception=None):
    return error("Resource not found.", 404)


def failed(request):
    return error("Unexpected server error.", 500)


def endpoint(method="POST", access="staff", status=200, lock=True, upload=False):
    def decorate(fn):
        @never_cache
        @wraps(fn)
        def handle(request, **kwargs):
            try:
                if request.method != method:
                    response = error(f"Use {method}.", 405)
                    response["Allow"] = method
                    return response
                if access != "public":
                    require(request.user.is_authenticated, "Sign in to continue.", 401)
                if access in ("staff", "admin"):
                    require(request.user.is_staff, "Staff access required.", 403)
                if access == "admin":
                    require(request.user.is_superuser, "Admin access required.", 403)
                if upload:
                    require(
                        request.content_type == "multipart/form-data",
                        "Upload an Excel workbook.",
                        415,
                    )
                    data = request.POST
                elif method == "POST":
                    require(
                        request.content_type == "application/json", "Send JSON.", 415
                    )
                    data = json.loads(request.body or b"{}")
                    require(isinstance(data, dict), "Expected a JSON object.")
                else:
                    data = request.GET
                with transaction.atomic():
                    if method == "POST" and lock:
                        WriteLock.objects.get_or_create(pk=1)
                        WriteLock.objects.select_for_update().get(pk=1)
                    result = fn(request, Input(data), **kwargs)
                if isinstance(result, HttpResponse):
                    return result
                return JsonResponse(result or {"ok": True}, status=status)
            except Problem as exc:
                return error(exc.message, exc.status)
            except IntegrityError:
                return error("A record with these details already exists.", 409)
            except (ValueError, UnicodeError, RequestDataTooBig, OverflowError):
                return error("Invalid data or date.", 400)
            except Exception:
                log.exception("API failure")
                return failed(request)

        return handle

    return decorate


class Input:
    def __init__(self, data):
        self.data = data

    def get(self, name, field):
        raw = self.data.get(name)
        require(type(raw) in (str, int, float, type(None)), f"Invalid {name}.")
        try:
            return field.clean(raw)
        except ValidationError as exc:
            raise Problem(
                f"{name.replace('_', ' ').title()} · {exc.messages[0]}"
            ) from exc

    def text(self, name, limit=80, required=True):
        return self.get(name, forms.CharField(max_length=limit, required=required))

    def number(self, name, minimum=1, maximum=2147483647, required=True):
        return self.get(
            name,
            forms.IntegerField(min_value=minimum, max_value=maximum, required=required),
        )

    def money(self, name):
        return self.get(
            name, forms.DecimalField(min_value=0, max_digits=9, decimal_places=2)
        )

    def day(self, name, required=True):
        result = self.get(
            name, forms.DateField(input_formats=["%Y-%m-%d"], required=required)
        )
        require(
            not result or 1900 <= result.year <= 2200,
            "Choose a year between 1900 and 2200.",
        )
        return result

    def month(self):
        month = self.get("month", forms.DateField(input_formats=["%Y-%m"]))
        require(1900 <= month.year <= 2200, "Choose a year between 1900 and 2200.")
        return month.replace(day=1)

    def record(self, model, name):
        return find(model, self.number(name))


def find(model, pk):
    require(pk <= 2147483647, "Invalid identifier.")
    result = model.objects.filter(pk=pk).first()
    require(result, f"{model.__name__} not found.", 404)
    return result


def save_form(model, d, fields, obj=None):
    for field in fields:
        require(
            type(d.data.get(field)) in (str, int, float, type(None)),
            f"Invalid {field}.",
        )
    form = forms.modelform_factory(model, fields=fields)(d.data, instance=obj)
    if not form.is_valid():
        field = next(iter(form.errors))
        raise Problem(f"{field.title()} · {form.errors[field][0]}")
    return form.save()


def account(d, staff=False):
    email = d.get("email", forms.EmailField(max_length=150)).lower()
    password = d.get(
        "password", forms.CharField(min_length=8, max_length=128, strip=False)
    )
    require(password.strip(), "Choose a stronger password.")
    return User.objects.create_user(
        username=email, email=email, password=password, is_staff=staff
    )


@endpoint(access="public", lock=False)
def sign_in(request, d):
    email = d.text("email", 150).lower()
    password = d.get("password", forms.CharField(max_length=128, strip=False))
    user = authenticate(request, username=email, password=password)
    require(user, "Incorrect email or password.", 401)
    login(request, user)


@endpoint(access="user", lock=False)
def sign_out(request, d):
    logout(request)


@endpoint(access="admin", status=201)
def manager(request, d):
    account(d, True)


def save_resident(d, obj=None, user=None):
    for key in ResidentForm.base_fields:
        require(
            type(d.data.get(key)) in (str, int, float, type(None)), f"Invalid {key}."
        )
    form = ResidentForm(d.data, instance=obj)
    if not form.is_valid():
        field = next(iter(form.errors))
        raise Problem(f"{field.title()} · {form.errors[field][0]}")
    resident = form.save()
    if user:
        resident.user = user
        resident.save()
    if obj:
        for stay in resident.stay_set.exclude(state="Cancelled"):
            require(
                resident.start <= stay.start and stay.end <= resident.end,
                "Contract excludes an existing stay.",
            )
            if stay.state in ("Occupied", "Reserved"):
                validate_stay(stay)
    return {"id": resident.pk}


@endpoint(access="public", status=201)
def signup(request, d):
    require(not request.user.is_authenticated, "Sign out before registering.", 409)
    user = account(d)
    result = save_resident(d, user=user)
    login(request, user)
    return result


@endpoint(status=201)
def resident(request, d):
    return save_resident(d, user=account(d) if d.text("email", 150, False) else None)


@endpoint()
def edit_resident(request, d, pk):
    obj = find(Resident, pk)
    user = account(d) if not obj.user_id and d.text("email", 150, False) else None
    return save_resident(d, obj, user)


@endpoint(status=201)
def building(request, d):
    b = save_form(Building, d, ["name", "policy", "distance"])
    require(b.distance >= 0, "Distance cannot be negative.")
    return {"id": b.id}


@endpoint(status=201)
def room(request, d):
    b = d.record(Building, "building")
    floor, _ = Floor.objects.get_or_create(building=b, number=d.number("floor", 0, 200))
    obj = save_form(
        Room, d, ["number", "kind", "policy", "amenities", "rent"], Room(floor=floor)
    )
    require(obj.rent >= 0, "Rent cannot be negative.")
    require(
        b.policy == "Any" or obj.policy in ["Same", b.policy, "Any"],
        "Conflicting building policy.",
    )
    Bed.objects.bulk_create(
        [Bed(room=obj, label=str(i + 1)) for i in range(d.number("capacity", 1, 40))]
    )
    return {"id": obj.pk}


@endpoint(method="GET")
def room_qr(request, d, pk):
    """QR links identify a room only. A signed-in resident must still be checked in."""
    room = find(Room, pk)
    origin = settings.QR_ORIGIN or request.build_absolute_uri("/").rstrip("/")
    url = f"{origin}/?maintenance={room.pk}"
    code = segno.make_qr(url, error="m")
    return {
        "url": url,
        "location": f"{room.floor.building.name} · F{room.floor.number} · Room {room.number}",
        "png": code.png_data_uri(scale=14, border=4, dark="#103e35", light="white"),
    }


@endpoint()
def block(request, d, resource, pk):
    obj = find(Room if resource == "rooms" else Bed, pk)
    status = d.text("status")
    require(status in ["Available", "Reserved", "Under Maintenance"], "Invalid status.")
    affected = (
        Stay.objects.filter(bed__room=obj)
        if resource == "rooms"
        else Stay.objects.filter(bed=obj)
    )
    if status != "Available":
        require(
            not affected.filter(state__in=["Reserved", "Occupied"]).exists(),
            "Move residents or cancel reservations before blocking.",
            409,
        )
    obj.status = status
    obj.save()


@endpoint(method="GET")
def vacancies(request, d):
    person = d.record(Resident, "resident") if d.data.get("resident") else None
    options = dict(
        building=d.number("building", required=False),
        kind=d.text("kind", 30, False),
        gender=d.text("gender", 12, False),
        count=d.number("count", 1, 40, False) or 1,
    )
    return search(
        d.day("start"), d.day("end"), person, options, d.text("q", 180, False)
    )


@endpoint(status=201)
def allocate(request, d):
    b = d.record(Bed, "bed")
    s = Stay(
        bed=b,
        resident=d.record(Resident, "resident"),
        start=d.day("start"),
        end=d.day("end"),
        rate=b.room.rent,
    )
    action = d.text("action")
    require(action in ("reserve", "checkin"), "Choose reserve or checkin.")
    if action == "checkin":
        s.issued, s.state = d.text("issued", 200), "Occupied"
    else:
        require(s.start >= localdate(), "Cannot reserve past dates.")
    validate_stay(s, action == "checkin")
    s.save()
    return {"id": s.pk}


@endpoint()
def change_stay(request, d, pk):
    s = find(Stay, pk)
    action = d.text("action")
    if action == "cancel":
        require(s.state == "Reserved", "Only reservations can be cancelled.", 409)
        s.state = "Cancelled"
        s.save()
    elif action == "checkin":
        require(s.state == "Reserved", "Reservation required.", 409)
        s.start, s.state, s.issued = d.day("start"), "Occupied", d.text("issued", 200)
        validate_stay(s, True)
        s.save()
    elif action in ["checkout", "transfer"]:
        previous_end = s.end
        checkout(s, d.day("date"), d.text("returned", 200))
        if action == "transfer":
            b = d.record(Bed, "bed")
            require(b != s.bed, "Pick a different bed.")
            moved = Stay(
                resident=s.resident,
                bed=b,
                rate=b.room.rent,
                start=s.end,
                end=previous_end,
                issued=d.text("issued", 200),
                state="Occupied",
            )
            validate_stay(moved, True)
            moved.save()
            return {"id": moved.pk}
    else:
        raise Problem("Unknown action.")


def my_record(request):
    obj = Resident.objects.filter(user=request.user).first()
    require(obj, "A resident profile is required.", 403)
    return obj


@endpoint(access="user", status=201)
def ticket(request, d):
    person = my_record(request)
    stay = person.stay_set.filter(state="Occupied").first()
    require(stay, "Check in before opening a maintenance request.", 409)
    if "room" in d.data:
        require(
            d.number("room") == stay.bed.room_id,
            "This room does not match your current check-in. Scan the code in your assigned room.",
            403,
        )
    obj = Ticket.objects.create(
        resident=person, room=stay.bed.room, issue=d.text("issue", 300)
    )
    return {"id": obj.pk}


@endpoint()
def update_ticket(request, d, pk):
    t = find(Ticket, pk)
    require(t.state != "Closed", "Request already closed.", 409)
    state = d.text("state")
    require(state in ["Assigned", "In progress", "Closed"], "Invalid ticket status.")
    if state == "Assigned":
        require(t.state in ("Open", "Assigned"), "Request already in progress.", 409)
        t.technician = d.text("technician")
    else:
        require(t.technician, "Assign a technician first.", 409)
    if state == "Closed":
        t.closed, t.resolution = localdate(), d.text("resolution", 300)
    t.state = state
    t.save()


@endpoint(status=201)
def deduction(request, d):
    amount = d.money("amount")
    require(amount > 0, "Enter a positive deduction.")
    Deduction.objects.create(
        resident=d.record(Resident, "resident"),
        month=d.month(),
        description=d.text("description", 100),
        amount=amount,
    )


@endpoint(method="GET", access="user")
def billing(request, d):
    person = (
        d.record(Resident, "resident") if request.user.is_staff else my_record(request)
    )
    return statement(person, d.month())


@endpoint()
def hiring(request, d):
    month = d.month()
    require(
        month.strftime("%Y-%m") in [f["month"] for f in forecast(localdate(), 0)],
        "Choose a forecast month.",
    )
    Hiring.objects.update_or_create(
        month=month, defaults={"count": d.number("count", 0, 30000)}
    )


@endpoint(method="GET", access="public")
def state(request, d):
    user = request.user
    if not user.is_authenticated:
        return {"user": None}
    today = localdate()
    staff = user.is_staff
    people = Resident.objects.select_related("user").order_by("name")
    tickets = Ticket.objects.select_related(
        "room__floor__building", "resident"
    ).order_by("-id")
    stays = Stay.objects.select_related(
        "bed__room__floor__building", "resident"
    ).order_by("-start", "-id")
    if not staff:
        who = my_record(request)
        people, tickets, stays = (
            people.filter(pk=who.pk),
            tickets.filter(resident=who),
            stays.filter(resident=who),
        )
    role = "Admin" if user.is_superuser else ("Manager" if staff else "Resident")
    roster = [
        dict(
            id=s.id,
            resident=s.resident_id,
            name=s.resident.name,
            bed=s.bed_id,
            room=s.bed.room_id,
            location=place(s.bed),
            start=s.start,
            end=s.end,
            state=s.state,
            rate=s.rate,
            issued=s.issued,
            returned=s.returned,
        )
        for s in stays
    ]
    data = dict(
        user=user.email,
        role=role,
        today=today,
        stays=roster,
        residents=list(
            people.values(
                "id",
                "name",
                "employee",
                "department",
                "nationality",
                "gender",
                "shift",
                "start",
                "end",
                "visa",
                "identity",
                "user__email",
            )
        ),
        tickets=[
            dict(
                id=t.id,
                name=t.resident.name,
                room=f"{t.room.floor.building.name} · F{t.room.floor.number} · {t.room.number}",
                issue=t.issue,
                opened=t.opened,
                technician=t.technician,
                state=t.state,
                resolution=t.resolution,
                closed=t.closed,
            )
            for t in tickets
        ],
    )
    if staff:
        occupied = {s["bed"]: s["name"] for s in roster if s["state"] == "Occupied"}
        held = {
            s["bed"]
            for s in roster
            if s["state"] == "Reserved" and s["start"] <= today < s["end"]
        }
        inventory = []
        capacity = 0
        for b in beds():
            status = b.status if b.room.status == "Available" else b.room.status
            if status == "Available":
                capacity += 1
            if b.id in occupied:
                status = "Occupied"
            elif b.id in held:
                status = "Reserved"
            inventory.append(
                dict(
                    id=b.id,
                    room=b.room_id,
                    building=b.room.floor.building_id,
                    location=place(b),
                    label=b.label,
                    status=status,
                    block=b.status,
                    occupant=occupied.get(b.id),
                )
            )
        data.update(
            buildings=list(Building.objects.order_by("name").values()),
            beds=inventory,
            rooms=list(
                Room.objects.order_by(
                    "floor__building__name", "floor__number", "number"
                ).values(
                    "id",
                    "number",
                    "kind",
                    "amenities",
                    "status",
                    "policy",
                    "rent",
                    "floor__number",
                    "floor__building_id",
                )
            ),
            forecast=forecast(today, capacity),
        )
    return data


@endpoint(method="GET")
def resident_template(request, d):
    return template(sample=d.data.get("sample") == "1")


@endpoint(upload=True, lock=False)
def preview_import(request, d):
    return import_residents(request, confirm=False)


@endpoint(upload=True, status=201)
def commit_import(request, d):
    return import_residents(request, confirm=True)
