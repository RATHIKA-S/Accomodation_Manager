from django.contrib.auth.models import User
from django.db import models as m

GENDERS = [("Female", "Female"), ("Male", "Male"), ("Other", "Other")]
POLICIES = [("Any", "Any"), *GENDERS]
STATES = [(s, s) for s in ["Available", "Reserved", "Under Maintenance"]]


class Building(m.Model):
    name = m.CharField(max_length=50, unique=True)
    policy = m.CharField(max_length=12, choices=POLICIES)
    distance = m.DecimalField(max_digits=6, decimal_places=1)  # km to the worksite


class Floor(m.Model):
    building = m.ForeignKey(Building, on_delete=m.PROTECT)
    number = m.PositiveSmallIntegerField()

    class Meta:
        unique_together = ("building", "number")


class Room(m.Model):
    floor = m.ForeignKey(Floor, on_delete=m.PROTECT)
    number = m.CharField(max_length=16)
    kind = m.CharField(max_length=30)
    policy = m.CharField(max_length=12, choices=POLICIES + [("Same", "Same")])
    amenities = m.CharField(max_length=180, blank=True)
    status = m.CharField(max_length=20, choices=STATES, default="Available")
    rent = m.DecimalField(max_digits=9, decimal_places=2)

    class Meta:
        unique_together = ("floor", "number")


class Bed(m.Model):
    room = m.ForeignKey(Room, on_delete=m.PROTECT)
    label = m.CharField(max_length=5)
    status = m.CharField(max_length=20, choices=STATES, default="Available")

    class Meta:
        unique_together = ("room", "label")


class Resident(m.Model):
    user = m.OneToOneField(User, null=True, on_delete=m.PROTECT)
    name = m.CharField(max_length=80)
    employee = m.CharField(max_length=30, unique=True)
    department = m.CharField(max_length=50)
    nationality = m.CharField(max_length=50)
    gender = m.CharField(max_length=12, choices=GENDERS)
    shift = m.CharField(max_length=20)
    start = m.DateField()
    end = m.DateField()
    visa = m.DateField(null=True, blank=True)
    identity = m.DateField(null=True, blank=True)


class Stay(m.Model):
    resident = m.ForeignKey(Resident, on_delete=m.PROTECT)
    bed = m.ForeignKey(Bed, on_delete=m.PROTECT)
    start = m.DateField()
    end = m.DateField()
    rate = m.DecimalField(max_digits=9, decimal_places=2)
    state = m.CharField(max_length=12, default="Reserved")
    issued = m.CharField(max_length=200, blank=True)
    returned = m.CharField(max_length=200, blank=True)

    class Meta:
        constraints = [
            m.CheckConstraint(condition=m.Q(end__gt=m.F("start")), name="positive_stay")
        ]
        indexes = [
            m.Index(fields=["bed", "start", "end"]),
            m.Index(fields=["resident", "start", "end"]),
        ]


class Ticket(m.Model):
    resident = m.ForeignKey(Resident, on_delete=m.PROTECT)
    room = m.ForeignKey(Room, on_delete=m.PROTECT)
    issue = m.CharField(max_length=300)
    opened = m.DateField(auto_now_add=True)
    technician = m.CharField(max_length=80, blank=True)
    state = m.CharField(max_length=16, default="Open")
    resolution = m.CharField(max_length=300, blank=True)
    closed = m.DateField(null=True)


class Deduction(m.Model):
    resident = m.ForeignKey(Resident, on_delete=m.PROTECT)
    month = m.DateField()
    description = m.CharField(max_length=100)
    amount = m.DecimalField(max_digits=9, decimal_places=2)


class Hiring(m.Model):
    month = m.DateField(unique=True)
    count = m.PositiveSmallIntegerField()


class WriteLock(m.Model):
    """One stable row for serializing changes to the housing roster."""
