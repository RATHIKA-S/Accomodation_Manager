import os
from datetime import timedelta

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils.timezone import localdate

from core.models import (
    Bed,
    Building,
    Deduction,
    Floor,
    Hiring,
    Resident,
    Room,
    Stay,
    Ticket,
)
from core.services import next_month


class Command(BaseCommand):
    help = "Populate an empty installation with fictional sample data."

    @transaction.atomic
    def handle(self, **options):
        if User.objects.exists() or Building.objects.exists():
            self.stdout.write("Existing installation. Skipping sample data.")
            return
        password = os.getenv("DEMO_PASSWORD")
        if not password or len(password) < 8:
            raise CommandError(
                "Set DEMO_PASSWORD with at least eight characters via run.py."
            )
        for role in ["admin", "manager", "resident"]:
            email = f"{role}@stay.test"
            role_password = (
                os.getenv(role.upper() + "_PASSWORD")
                if role != "resident"
                else password
            )
            if os.getenv("RENDER_EXTERNAL_HOSTNAME") and (
                not role_password or len(role_password) < 12
            ):
                raise CommandError(
                    "Configure a strong, separate password for each hosted role."
                )
            user = User.objects.create_user(
                email,
                email,
                role_password or password,
                is_staff=role != "resident",
                is_superuser=role == "admin",
            )
        today = localdate()
        names = [
            "Maya Patel",
            "Anika Rao",
            "Leah Thomas",
            "Zara Ali",
            "Mei Lin",
            "Sofia Diaz",
            "Noah Wright",
            "Ethan Roy",
            "Omar Khan",
            "Kai Chen",
            "Arjun Dev",
            "Liam Park",
            "Leo Silva",
            "Idris Malik",
            "Jin Kim",
            "Adil Noor",
            "Eli Reed",
            "Nina Jose",
        ]
        people = []
        for i, name in enumerate(names):
            people.append(
                Resident.objects.create(
                    name=name,
                    employee=f"SW-{101 + i}",
                    department=["Operations", "Design", "Engineering"][i % 3],
                    nationality=["Indian", "Canadian", "British", "Emirati"][i % 4],
                    user=user if not i else None,
                    gender="Female" if i < 6 or i == 17 else "Male",
                    shift="Day" if i % 3 else "Night",
                    start=today - timedelta(days=90),
                    end=today + timedelta(days=[100, 45, 77, 255][i % 4]),
                    visa=today + timedelta(days=18 + i * 10),
                    identity=today + timedelta(days=120),
                )
            )
        rooms = []
        for index, letter in enumerate("ABC"):
            b = Building.objects.create(
                name=f"Building {letter}",
                policy=["Female", "Any", "Male"][index],
                distance=[1.2, 2.4, 4.8][index],
            )
            for j in range(4):
                floor, _ = Floor.objects.get_or_create(building=b, number=1 + j // 2)
                capacity = [2, 2, 2, 4][j]
                room = Room.objects.create(
                    floor=floor,
                    number=str(floor.number * 100 + j % 2 + 1),
                    policy="Same",
                    kind="Twin" if capacity == 2 else "Shared",
                    amenities="Wi-Fi, AC, wardrobe",
                    rent=900 if capacity == 2 else 620,
                )
                rooms.append(room)
                for label in range(1, capacity + 1):
                    Bed.objects.create(room=room, label=str(label))
        idx = 0
        for number, count in enumerate([2, 2, 2, 0, 2, 2, 1, 0, 2, 1, 0, 2]):
            for bed in rooms[number].bed_set.all().order_by("id")[:count]:
                person = people[idx]
                end = (
                    today + timedelta(days=idx + 2)
                    if idx in [1, 3, 6, 9]
                    else person.end
                )
                Stay.objects.create(
                    resident=person,
                    bed=bed,
                    start=today - timedelta(days=10 + idx),
                    end=end,
                    rate=bed.room.rent,
                    state="Occupied",
                    issued="1 key, desk, chair",
                )
                idx += 1
        rooms[10].status = "Under Maintenance"
        rooms[10].save()
        Bed.objects.filter(room=rooms[9], label="2").update(status="Reserved")
        for i, issue in enumerate(
            [
                "Window latch is loose",
                "AC leaking near the entrance",
                "Desk lamp flickers",
            ]
        ):
            Ticket.objects.create(
                resident=people[2 * i],
                room=rooms[i],
                issue=issue,
                state="Assigned" if i == 1 else "Open",
                technician="Sam Lee" if i == 1 else "",
            )
        month = today.replace(day=1)
        Deduction.objects.create(
            resident=people[0], month=month, amount=15, description="Laundry service"
        )
        for count in [4, 3, 2]:
            month = next_month(month)
            Hiring.objects.create(month=month, count=count)
        self.stdout.write("Created three demo roles and sample housing records.")
