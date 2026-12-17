"""Business rules shared by search, reservations, check-in and transfers."""

import re
from calendar import monthrange
from collections import defaultdict
from datetime import timedelta
from decimal import ROUND_HALF_UP, Decimal

from django.utils.timezone import localdate

from .models import Bed, Building, Deduction, Hiring, Stay


class Problem(Exception):
    def __init__(self, message, status=400):
        self.message = message
        self.status = status
        super().__init__(message)


def require(condition, message, status=400):
    if not condition:
        raise Problem(message, status)


def beds():
    return Bed.objects.select_related("room__floor__building").order_by(
        "room__floor__building__name", "room__floor__number", "room__number", "label"
    )


def place(bed):
    floor = bed.room.floor
    return f"{floor.building.name} · F{floor.number} · {bed.room.number}/{bed.label}"


def overlaps(start, end):
    # Intervals are half-open. A departure frees the bed for that night.
    return Stay.objects.exclude(state="Cancelled").filter(start__lt=end, end__gt=start)


def policy_ok(bed, gender, neighbours):
    building = bed.room.floor.building
    if gender and building.policy not in ("Any", gender):
        return False
    if gender and bed.room.policy not in ("Any", "Same", gender):
        return False
    if bed.room.policy == "Same":
        genders = {s.resident.gender for s in neighbours}
        if gender:
            genders.add(gender)
        return len(genders) <= 1
    return True


def validate_stay(stay, checking_in=False):
    bed, resident = stay.bed, stay.resident
    require(stay.end > stay.start, "Check-out must be after check-in.")
    require(
        resident.start <= stay.start and stay.end <= resident.end,
        "Stay dates must be within the employee contract.",
    )
    require(
        bed.status == bed.room.status == "Available", "Room or bed is blocked.", 409
    )
    others = overlaps(stay.start, stay.end).exclude(pk=stay.pk)
    require(
        not others.filter(bed=bed).exists(),
        "Bed already allocated for these dates.",
        409,
    )
    require(
        not others.filter(resident=resident).exists(),
        "Resident already has a stay on these dates.",
        409,
    )
    neighbours = others.filter(bed__room=bed.room).select_related("resident")
    require(
        policy_ok(bed, resident.gender, neighbours),
        "Building or room gender policy conflict.",
        409,
    )
    if checking_in:
        require(stay.start <= localdate() < stay.end, "Check-in must cover today.")
        current = Stay.objects.filter(state="Occupied").exclude(pk=stay.pk)
        require(
            not current.filter(bed=bed).exists()
            and not current.filter(resident=resident).exists(),
            "Close the previous check-in first.",
            409,
        )
        require(
            policy_ok(bed, resident.gender, current.filter(bed__room=bed.room)),
            "Current occupants conflict with room policy.",
            409,
        )


def checkout(stay, when, inventory):
    require(stay.state == "Occupied", "Only checked-in residents can check out.", 409)
    require(
        stay.start < when <= localdate(),
        "Checkout must be after check-in and no later than today.",
    )
    if when > stay.end:
        stay.end = when
        validate_stay(stay)
    stay.end, stay.returned, stay.state = when, inventory, "Completed"
    stay.save()


def interpret(query, options):
    """Small, deliberately limited English grammar. Group means one shared room."""
    text = query.lower().strip()
    if not text:
        return
    names = sorted(Building.objects.all(), key=lambda b: -len(b.name))
    match = next(
        (
            b
            for b in names
            if re.search(r"\b" + re.escape(b.name.lower()) + r"\b", text)
        ),
        None,
    )
    if match:
        options["building"] = match.id
    elif re.search(r"\bbuilding\s+\w+", text):
        raise Problem("Unknown building. Use the full building name.")
    n = re.search(
        r"\b(\d+|one|two|three|four|five|six)\s+(?:people|persons?|beds?|staff|employees?|men|women|residents?)\b",
        text,
    )
    if n:
        words = ["zero", "one", "two", "three", "four", "five", "six"]
        options["count"] = int(n[1]) if n[1].isdigit() else words.index(n[1])
        require(1 <= options["count"] <= 40, "Choose 1 to 40 people.")
    for word, gender in [("female|women|woman", "Female"), ("male|men|man", "Male")]:
        if re.search(r"\b(" + word + r")\b", text):
            options["gender"] = gender
    for kind in ["single", "twin", "shared", "studio"]:
        if re.search(r"\b" + kind + r"\b", text):
            options["kind"] = kind
    require(
        match
        or n
        or re.search(
            r"\b(beds?|free|vacant|available|rooms?|women|men|female|male)\b", text
        ),
        "Try “free beds in Building B for 3 people from the same team”.",
    )


def search(start, end, resident, options, query):
    require(end > start >= localdate(), "Choose a future date range or start today.")
    interpret(query, options)
    if resident:
        options["gender"] = resident.gender
        require(
            resident.start <= start < end <= resident.end,
            "Choose dates inside the contract.",
        )
    active = list(overlaps(start, end).select_related("bed", "resident"))
    if resident:
        require(
            not any(s.resident_id == resident.id for s in active),
            "Resident already allocated.",
            409,
        )
    taken = {s.bed_id for s in active}
    neighbours = defaultdict(list)
    for s in active:
        neighbours[s.bed.room_id].append(s)
    if start == localdate():
        for s in Stay.objects.filter(state="Occupied", end__lte=start).select_related(
            "bed", "resident"
        ):
            taken.add(s.bed_id)
            neighbours[s.bed.room_id].append(s)
    groups = defaultdict(list)
    for b in beds():
        room, building = b.room, b.room.floor.building
        if b.id in taken or room.status != "Available" or b.status != "Available":
            continue
        if options["building"] and options["building"] != building.id:
            continue
        if options["kind"] and options["kind"].lower() != room.kind.lower():
            continue
        if not policy_ok(b, options["gender"], neighbours[room.id]):
            continue
        groups[room.id].append(b)
    results = []
    for room_id, free in groups.items():
        if len(free) < options["count"]:
            continue
        room = free[0].room
        building = room.floor.building
        km = float(building.distance)
        score = max(0, 20 - km)
        reasons = [f"{km:g} km to work"]
        if resident:
            for field, weight, label in [
                ("department", 50, "Same department"),
                ("shift", 30, "Same shift"),
            ]:
                if any(
                    getattr(s.resident, field).casefold()
                    == getattr(resident, field).casefold()
                    for s in neighbours[room_id]
                ):
                    reasons.append(label)
                    score += weight
        results.append(
            dict(
                room=room_id,
                location=place(free[0]).rsplit("/", 1)[0],
                kind=room.kind,
                amenities=room.amenities,
                rate=room.rent,
                policy=room.policy if room.policy != "Any" else building.policy,
                score=round(score, 1),
                reasons=reasons,
                beds=[dict(id=b.id, label=b.label) for b in free],
            )
        )
    return dict(criteria=options, results=sorted(results, key=lambda r: -r["score"]))


def next_month(d):
    return d.replace(day=monthrange(d.year, d.month)[1]) + timedelta(days=1)


def statement(resident, first):
    after = next_month(first)
    lines = []
    for s in (
        overlaps(first, after)
        .filter(resident=resident, state__in=["Occupied", "Completed"])
        .select_related("bed__room__floor__building")
        .order_by("start")
    ):
        start, end = max(first, s.start), min(after, s.end)
        nights = (end - start).days
        total_days = (after - first).days
        amount = (s.rate * nights / total_days).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        lines.append(
            dict(
                description=place(s.bed),
                detail=f"{start} → {end} · {nights}/{total_days} × {s.rate}",
                amount=amount,
            )
        )
    for item in Deduction.objects.filter(resident=resident, month=first):
        lines.append(
            dict(description=item.description, detail="Deduction", amount=item.amount)
        )
    return dict(
        name=resident.name,
        lines=lines,
        total=sum((l["amount"] for l in lines), Decimal("0.00")),
    )


def forecast(today, capacity):
    plans = dict(Hiring.objects.values_list("month", "count"))
    stays = list(
        Stay.objects.filter(state__in=["Reserved", "Occupied"]).select_related(
            "resident"
        )
    )
    result, hires = [], 0
    month = today
    for _ in range(3):
        month = next_month(month)
        last = next_month(month) - timedelta(days=1)
        booked = sum(s.start <= last < min(s.resident.end, s.end) for s in stays)
        extra = plans.get(month, 0)
        hires += extra
        demand = booked + hires
        result.append(
            dict(
                month=month.strftime("%Y-%m"),
                booked=booked,
                hires=extra,
                demand=demand,
                occupied=min(capacity, demand),
                shortage=max(0, demand - capacity),
            )
        )
    return result
