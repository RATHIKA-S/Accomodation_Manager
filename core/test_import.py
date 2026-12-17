from datetime import date
from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from openpyxl import Workbook, load_workbook

from .models import Resident
from .resident_import import COLUMNS, MIME, MAX_BYTES

BASE = "/api/residents/"
PREVIEW = BASE + "import/preview"
COMMIT = BASE + "import"
ROW = [
    "0012",
    "Dev Shah",
    "Engineering",
    "Indian",
    "Male",
    "Day",
    date(2026, 1, 1),
    "2027-01-01",
    None,
    None,
]


def workbook(*rows, headers=None):
    book = Workbook()
    sheet = book.active
    sheet.append(headers or list(COLUMNS.values()))
    for row in rows:
        sheet.append(row)
    output = BytesIO()
    book.save(output)
    return output.getvalue()


class ImportTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.manager = User.objects.create_user("office", is_staff=True)
        cls.other = User.objects.create_user("office2", is_staff=True)
        cls.resident = User.objects.create_user("resident")

    def setUp(self):
        self.client.force_login(self.manager)

    def upload(self, raw, token=None, name="data.xlsx"):
        params = {"file": SimpleUploadedFile(name, raw, content_type=MIME)}
        if token is not None:
            params["token"] = token
        return self.client.post(PREVIEW if token is None else COMMIT, params)

    def test_template_and_sample_round_trip(self):
        response = self.client.get(BASE + "template")
        self.assertEqual(response["Content-Type"], MIME)
        sheet = load_workbook(BytesIO(response.content)).active
        self.assertEqual(sheet.max_row, 1)
        self.assertEqual(len(sheet.data_validations.dataValidation), 2)
        sample = self.client.get(BASE + "template?sample=1").content
        preview = self.upload(sample).json()
        self.assertEqual((preview["total"], preview["invalid"]), (2, 0))
        self.assertEqual(Resident.objects.count(), 0)
        result = self.upload(sample, preview["token"])
        self.assertEqual(result.status_code, 201)
        self.assertEqual(result.json()["imported"], 2)
        self.assertEqual(Resident.objects.filter(user=None).count(), 2)
        self.assertIsNotNone(Resident.objects.get(employee="EX-001").visa)
        self.assertEqual(self.upload(sample, preview["token"]).status_code, 409)
        self.assertEqual(Resident.objects.count(), 2)

    def test_excel_dates_optional_columns_and_leading_zeroes(self):
        data = workbook(ROW[:8], headers=list(COLUMNS.values())[:8])
        token = self.upload(data).json()["token"]
        self.assertEqual(self.upload(data, token).status_code, 201)
        person = Resident.objects.get()
        self.assertEqual(person.employee, "0012")
        self.assertEqual(person.start, date(2026, 1, 1))
        self.assertIsNone(person.identity)

    def test_duplicate_or_invalid_row_blocks_entire_file(self):
        bad = ROW.copy()
        bad[0] = "A"
        bad[7] = "2025-01-01"
        data = workbook(ROW, [], bad, ROW)
        result = self.upload(data).json()
        self.assertEqual(result["invalid"], 2)
        self.assertEqual([r["row"] for r in result["rows"] if r["errors"]], [4, 5])
        self.assertIsNone(result["token"])
        self.assertEqual(self.upload(data, "").status_code, 409)
        self.assertFalse(Resident.objects.exists())

    def test_formula_and_invalid_choice(self):
        bad = ROW.copy()
        bad[1] = "=A2"
        bad[4] = "Unknown"
        result = self.upload(workbook(bad)).json()
        self.assertEqual(len(result["rows"][0]["errors"]), 2)
        self.assertFalse(result["token"])

    def test_file_or_operator_changed_since_preview(self):
        raw = workbook(ROW)
        token = self.upload(raw).json()["token"]
        self.assertEqual(
            self.upload(workbook(["other", *ROW[1:]]), token).status_code, 409
        )
        self.client.force_login(self.other)
        self.assertEqual(self.upload(raw, token).status_code, 409)
        self.assertFalse(Resident.objects.exists())

    def test_recheck_does_not_overwrite_or_partially_save(self):
        raw = workbook(ROW, ["New2", *ROW[1:]])
        token = self.upload(raw).json()["token"]
        Resident.objects.create(
            employee="new2",
            name="Original",
            start=date(2025, 1, 1),
            end=date(2026, 1, 1),
        )
        result = self.upload(raw, token)
        self.assertEqual(result.status_code, 409)
        self.assertEqual(result.json()["invalid"], 1)
        self.assertEqual(Resident.objects.get().name, "Original")

    def test_permissions(self):
        raw = workbook(ROW)
        self.client.force_login(self.resident)
        self.assertEqual(self.client.get(BASE + "template").status_code, 403)
        self.assertEqual(self.upload(raw).status_code, 403)
        self.assertEqual(self.upload(raw, "fake").status_code, 403)
        self.client.logout()
        self.assertEqual(self.upload(raw).status_code, 401)

    def test_limits_and_corrupt_uploads(self):
        self.assertEqual(self.upload(b"x", name="wrong.xls").status_code, 415)
        self.assertEqual(self.upload(b"not Excel").status_code, 400)
        self.assertEqual(self.upload(b"x" * (MAX_BYTES + 1)).status_code, 413)
        self.assertEqual(self.upload(workbook()).status_code, 400)
        self.assertEqual(self.upload(workbook(ROW, headers=["Bad"])).status_code, 400)
        self.assertEqual(self.upload(workbook(*([ROW] * 501))).status_code, 400)
        archive = BytesIO()
        with ZipFile(archive, "w", compression=ZIP_DEFLATED) as z:
            z.writestr("oversized.xml", b"x" * (11 * 1024 * 1024))
        self.assertEqual(self.upload(archive.getvalue()).status_code, 413)

    def test_max_batch(self):
        data = workbook(*[[f"XL-{i}", *ROW[1:]] for i in range(500)])
        result = self.upload(data).json()
        self.assertEqual(result["total"], 500)
        self.assertEqual(self.upload(data, result["token"]).json()["imported"], 500)
