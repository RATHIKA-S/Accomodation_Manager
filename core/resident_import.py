"""Read a small, values-only .xlsx and validate each new resident before saving."""

from datetime import date, datetime, timedelta
from hashlib import sha256
from io import BytesIO
from zipfile import ZipFile

from django import forms
from django.core import signing
from django.http import HttpResponse, JsonResponse
from django.utils.timezone import localdate
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from .models import Resident
from .services import Problem, require

COLUMNS = {
    "employee": "Employee ID",
    "name": "Full name",
    "department": "Department",
    "nationality": "Nationality",
    "gender": "Gender",
    "shift": "Shift",
    "start": "Contract start",
    "end": "Contract end",
    "visa": "Visa expiry",
    "identity": "ID expiry",
}
CHOICES = {"gender": ["Female", "Male", "Other"], "shift": ["Day", "Night", "Rotating"]}
DATE_FIELDS = {"start", "end", "visa", "identity"}
MAX_ROWS = 500
MAX_BYTES = 2 * 1024 * 1024
MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


class ResidentForm(forms.ModelForm):
    """Employee fields shared by self-registration, staff edits and uploads."""

    class Meta:
        model = Resident
        fields = list(COLUMNS)

    def clean(self):
        values = super().clean()
        start, end = values.get("start"), values.get("end")
        if start and end and not (date(1900, 1, 1) <= start < end < date(2201, 1, 1)):
            self.add_error("end", "End must follow start. Use years 1900 to 2200.")
        return values


class ImportForm(ResidentForm):
    """Check employee IDs once per file instead of issuing up to 500 queries."""

    def __init__(self, data, existing):
        super().__init__(data)
        self.existing = existing

    def validate_unique(self):
        employee = self.cleaned_data.get("employee")
        if employee and employee.casefold() in self.existing:
            self.add_error(
                "employee",
                "Already registered. Existing records cannot be overwritten.",
            )


def template(sample=False):
    book = Workbook()
    sheet = book.active
    sheet.title = "Residents"
    sheet.freeze_panes = "C2"
    sheet.sheet_view.showGridLines = True
    sheet.sheet_properties.pageSetUpPr.fitToPage = True
    sheet.page_setup.orientation = "landscape"
    sheet.page_setup.fitToWidth = 1
    sheet.row_dimensions[1].height = 28
    for index, (field, title) in enumerate(COLUMNS.items(), 1):
        letter = get_column_letter(index)
        dim = sheet.column_dimensions[letter]
        dim.width = 26 if field == "name" else 21
        dim.number_format = "yyyy-mm-dd" if field in DATE_FIELDS else "@"
        cell = sheet.cell(1, index, title)
        cell.fill = PatternFill("solid", fgColor="11674F" if index < 9 else "506B82")
        cell.font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        cell.alignment = Alignment(horizontal="center", vertical="center")
        if field in CHOICES:
            rule = DataValidation(
                type="list",
                formula1='"' + ",".join(CHOICES[field]) + '"',
                allow_blank=False,
                showErrorMessage=True,
            )
            rule.error = "Choose a value from the list."
            sheet.add_data_validation(rule)
            rule.add(f"{letter}2:{letter}{MAX_ROWS + 1}")
    if sample:
        today = localdate()
        sheet.append(
            [
                "EX-001",
                "Isha Verma",
                "Engineering",
                "Indian",
                "Female",
                "Day",
                today,
                today + timedelta(days=365),
                today + timedelta(days=15),
                None,
            ]
        )
        sheet.append(
            [
                "EX-002",
                "Daniel King",
                "Operations",
                "Canadian",
                "Male",
                "Night",
                today,
                today + timedelta(days=180),
                None,
                today + timedelta(days=23),
            ]
        )
    guide = book.create_sheet("Instructions")
    guide.column_dimensions["A"].width = 30
    guide.column_dimensions["B"].width = 100
    for idx, (topic, note) in enumerate(
        [
            ("Staywell", "Resident import guide"),
            (
                "Residents sheet",
                "Keep the headers in row 1. Add up to 500 residents, one per row, starting at row 2.",
            ),
            (
                "Green headers",
                "Required fields. Employee ID must be unique. Format IDs as text to preserve leading zeros.",
            ),
            (
                "Blue headers",
                "Visa expiry and ID expiry are optional. Leave them empty when unknown.",
            ),
            (
                "Gender and shift",
                "Use the dropdown lists. Gender accepts Female, Male or Other. Shift accepts Day, Night or Rotating.",
            ),
            (
                "Dates",
                "Use Excel dates or YYYY-MM-DD. Contract end must be later than contract start.",
            ),
            (
                "Before uploading",
                "Use values only. Save as .xlsx. Remove example rows before importing your own data.",
            ),
            (
                "After importing",
                "Staff can add portal access and assign beds from Residents.",
            ),
        ],
        1,
    ):
        guide.append([topic, note])
        guide.row_dimensions[idx].height = 32
        for cell in guide[idx]:
            cell.font = Font(
                name="Calibri",
                bold=(cell.column == 1 or idx == 1),
                color="FFFFFF" if idx == 1 else "173A32",
            )
            cell.fill = PatternFill(
                "solid",
                fgColor="103E35"
                if idx == 1
                else ("E2F1E8" if idx % 2 == 0 else "F8FAF8"),
            )
            cell.alignment = Alignment(vertical="center", wrap_text=True, indent=1)
    buf = BytesIO()
    book.save(buf)
    name = "sample" if sample else "template"
    response = HttpResponse(buf.getvalue(), content_type=MIME)
    response["Content-Disposition"] = (
        f'attachment; filename="Staywell-residents-{name}.xlsx"'
    )
    return response


def read_sheet(raw):
    # Bound archive expansion before parsing XML. defusedxml is installed alongside openpyxl.
    try:
        with ZipFile(BytesIO(raw)) as archive:
            files = archive.infolist()
            require(
                len(files) <= 128
                and sum(f.file_size for f in files) <= 10 * 1024 * 1024,
                "Workbook too large after decompression.",
                413,
            )
            require(
                not any(f.filename.lower().endswith("vbaproject.bin") for f in files),
                "Remove macros and save as .xlsx.",
            )
        book = load_workbook(
            BytesIO(raw), read_only=True, data_only=False, keep_links=False
        )
        try:
            sheet = (
                book["Residents"]
                if "Residents" in book.sheetnames
                else book.worksheets[0]
            )
            require(
                (sheet.max_column or 0) <= len(COLUMNS),
                "Remove extra columns or use the template.",
            )
            require(
                (sheet.max_row or 0) <= MAX_ROWS + 1,
                "Limit the sheet to 500 rows plus the header.",
            )
            # Ignore stale dimensions written by some exporters while bounding empty row gaps.
            sheet.reset_dimensions()
            rows = []
            for number, row in enumerate(sheet.iter_rows(max_col=len(COLUMNS) + 1), 1):
                require(
                    number <= MAX_ROWS + 1,
                    "Limit the sheet to 500 rows plus the header.",
                )
                require(row[-1].value is None, "Unexpected extra column.")
                rows.append([(c.value, c.data_type) for c in row[:-1]])
            return rows
        finally:
            book.close()
    except Problem:
        raise
    except Exception as exc:
        raise Problem(
            "Cannot read this workbook. Save an unencrypted .xlsx file using the template."
        ) from exc


def value_for(field, value, kind):
    require(kind not in ("f", "e"), "Replace formulas and errors with values.")
    if value is None:
        return ""
    if isinstance(value, datetime):
        value = value.date()
    text = str(value).strip()
    if field in DATE_FIELDS and text:
        try:
            return date.fromisoformat(text).isoformat()
        except ValueError as exc:
            raise Problem("Enter an Excel date or YYYY-MM-DD.") from exc
    if field in CHOICES:
        allowed = CHOICES[field]
        match = next((v for v in allowed if v.casefold() == text.casefold()), None)
        require(match, "Choose " + ", ".join(allowed) + ".")
        return match
    return text


def validate_rows(raw):
    rows = read_sheet(raw)
    require(rows, "The workbook is empty.")
    mapping = {title.casefold(): key for key, title in COLUMNS.items()}
    keys = []
    for idx, (value, _) in enumerate(rows[0]):
        title = str(value or "").strip().casefold()
        if not title:
            require(
                not any(r[idx][0] is not None for r in rows[1:]),
                "A populated column has no header.",
            )
            keys.append(None)
            continue
        require(
            title in mapping and mapping[title] not in keys,
            f"Check column {get_column_letter(idx + 1)} for an unknown or repeated header.",
        )
        keys.append(mapping[title])
    missing = [
        name
        for field, name in COLUMNS.items()
        if field not in keys and field not in ("visa", "identity")
    ]
    require(not missing, "Missing headers: " + ", ".join(missing))
    results = []
    candidates = []
    existing = {
        value.casefold()
        for value in Resident.objects.values_list("employee", flat=True)
    }
    seen = {}
    for n, row in enumerate(rows[1:], 2):
        if all(value is None or not str(value).strip() for value, _ in row):
            continue
        values, errors = {}, []
        for field, (value, kind) in zip(keys, row):
            if field is None:
                continue
            try:
                values[field] = value_for(field, value, kind)
            except Problem as exc:
                errors.append(f"{COLUMNS[field]} · {exc.message}")
        employee = values.get("employee", "")
        if employee:
            key = employee.casefold()
            if key in seen:
                errors.append(f"Employee ID repeats row {seen[key]}.")
            else:
                seen[key] = n
        if not errors:
            form = ImportForm(values, existing)
            if form.is_valid():
                candidates.append(form.save(commit=False))
            else:
                errors.extend(
                    f"{COLUMNS.get(field, field)} · {msg}"
                    for field, msgs in form.errors.items()
                    for msg in msgs
                )
        results.append(
            dict(
                row=n,
                employee=employee[:50],
                name=values.get("name", "")[:100],
                department=values.get("department", "")[:60],
                errors=errors,
            )
        )
    require(
        results,
        "No residents found. Enter data below the header or try the sample workbook.",
    )
    return results, candidates


def import_residents(request, confirm):
    upload = request.FILES.get("file")
    require(
        upload and len(request.FILES.getlist("file")) == 1, "Select one Excel workbook."
    )
    require(upload.name.lower().endswith(".xlsx"), "Choose an .xlsx file.", 415)
    require(0 < upload.size <= MAX_BYTES, "Choose a nonempty workbook up to 2 MB.", 413)
    raw = upload.read()
    fingerprint = [request.user.pk, sha256(raw).hexdigest()]
    if confirm:
        try:
            previous = signing.loads(
                request.POST.get("token", ""), salt="import-residents", max_age=900
            )
        except signing.BadSignature as exc:
            raise Problem("Please preview this workbook again.", 409) from exc
        require(previous == fingerprint, "The file changed. Preview it again.", 409)
    rows, models = validate_rows(raw)
    invalid = len(rows) - len(models)
    if not confirm:
        return dict(
            rows=rows,
            total=len(rows),
            invalid=invalid,
            token=None
            if invalid
            else signing.dumps(fingerprint, salt="import-residents"),
        )
    if invalid:
        return JsonResponse(
            {
                "error": {
                    "message": "Data changed since preview. No residents were imported.",
                    "status": 409,
                },
                "rows": rows,
                "invalid": invalid,
                "total": len(rows),
            },
            status=409,
        )
    Resident.objects.bulk_create(models, batch_size=100)
    return {"imported": len(models)}
