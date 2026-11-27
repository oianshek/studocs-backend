import asyncio
import io
import re
from typing import Any, Optional

from openpyxl import Workbook, load_workbook

from app.enums import AccountStatus, StudyStatus
from app.exceptions import BadRequestException, EntityNotFoundException, ValidationException
from app.models import Group, Student
from app.repositories import GroupRepository, StudentRepository
from app.schemas.student_schema import (
    GroupCreate,
    GroupListOut,
    ImportPreview,
    ImportResult,
    ImportRowOut,
)
from app.services.audit_service import AuditService
from app.utils.excel import append_row, export_filename, style_table

_HEADERS = {
    "full_name": {"фио", "full_name", "full name", "студент"},
    "iin": {"иин", "iin"},
    "group": {"группа", "group"},
    "email": {"email", "e-mail", "почта", "эл. почта"},
    "phone": {"телефон", "phone", "тел"},
    "course": {"курс", "course"},
    "faculty": {"факультет", "faculty"},
}


_ACCOUNT_LABELS = {
    AccountStatus.IMPORTED: "импортирован",
    AccountStatus.INVITED: "приглашён",
    AccountStatus.ACTIVE: "активен",
}


def _cell(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return str(value).strip()


class StudentService:
    def __init__(
        self,
        student_repo: StudentRepository,
        group_repo: GroupRepository,
        audit: AuditService,
    ):
        self._students = student_repo
        self._groups = group_repo
        self._audit = audit

    # --- groups ---
    async def list_groups(self) -> list[GroupListOut]:
        counts = await self._groups.studying_counts()
        return [
            GroupListOut(
                id=g.id,
                name=g.name,
                course=g.course,
                faculty=g.faculty,
                students_count=counts.get(g.id, 0),
            )
            for g in await self._groups.list_all()
        ]

    async def create_group(self, data: GroupCreate) -> Group:
        if await self._groups.get_by_name(data.name):
            raise BadRequestException("Group already exists")
        return await self._groups.add(Group(**data.model_dump()))

    # --- students ---
    async def list_students(self, **filters: Any) -> list[Student]:
        return await self._students.list_filtered(**filters)

    async def get_student(self, student_id: int) -> Student:
        student = await self._students.get_one(student_id)
        if student is None:
            raise EntityNotFoundException("Student", "id", student_id)
        return student

    # --- export ---
    async def export_xlsx(self, actor_id: int, **filters: Any) -> tuple[bytes, str]:
        """Same column names as the import, so the file can be edited and imported back."""
        students = await self._students.list_filtered(**filters, limit=100000)
        await self._audit.log(actor_id, "export.students", "student", None, {"rows": len(students)})

        def _build() -> bytes:
            wb = Workbook()
            ws = wb.active
            ws.title = "Студенты"
            append_row(ws, ["ФИО", "ИИН", "Группа", "Email", "Телефон", "Курс", "Факультет", "Аккаунт", "Учёба"])
            for s in students:
                group = s.group
                append_row(ws, [
                    s.full_name,
                    s.iin,
                    group.name if group else "",
                    s.email,
                    s.phone or "",
                    group.course if group else None,
                    group.faculty if group else "",
                    _ACCOUNT_LABELS[s.account_status],
                    "учится" if s.study_status == StudyStatus.STUDYING else "архив",
                ])
            style_table(ws)
            buf = io.BytesIO()
            wb.save(buf)
            return buf.getvalue()

        parts = ["Студенты"]
        if filters.get("group_id") is not None and students and students[0].group:
            parts.append(students[0].group.name)
        if filters.get("study_status") == StudyStatus.ARCHIVED:
            parts.append("архив")
        elif filters.get("study_status") is None:
            parts.append("все")
        if filters.get("account_status") is not None:
            parts.append(_ACCOUNT_LABELS[filters["account_status"]])
        return await asyncio.to_thread(_build), export_filename(*parts, extension="xlsx")

    # --- import ---
    @staticmethod
    def _parse(content: bytes) -> list[dict[str, Any]]:
        try:
            wb = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
        except Exception:
            raise BadRequestException("Cannot read the file: expected .xlsx")
        rows = list(wb.active.iter_rows(values_only=True))
        if not rows:
            raise BadRequestException("File is empty")

        columns: dict[str, int] = {}
        for idx, head in enumerate(rows[0]):
            name = _cell(head).lower()
            for key, aliases in _HEADERS.items():
                if name in aliases:
                    columns[key] = idx
        missing = [k for k in ("full_name", "iin", "group", "email") if k not in columns]
        if missing:
            raise BadRequestException(f"Missing columns: {', '.join(missing)}")

        parsed = []
        for number, row in enumerate(rows[1:], start=2):
            if not any(_cell(v) for v in row):
                continue
            item = {
                key: _cell(row[idx]) if idx < len(row) else "" for key, idx in columns.items()
            }
            item["row"] = number
            parsed.append(item)
        return parsed

    async def _validate(self, parsed: list[dict[str, Any]]) -> list[ImportRowOut]:
        existing_groups = {g.name for g in await self._groups.list_all()}
        seen: set[str] = set()
        result = []
        for item in parsed:
            errors = []
            if not item["full_name"]:
                errors.append("Пустое ФИО")
            if not re.fullmatch(r"\d{12}", item["iin"]):
                errors.append("ИИН должен состоять из 12 цифр")
            elif item["iin"] in seen:
                errors.append("Дубликат ИИН в файле")
            seen.add(item["iin"])
            if not item["group"]:
                errors.append("Пустая группа")
            elif item["group"] not in existing_groups and not (
                item.get("course", "").isdigit() and item.get("faculty")
            ):
                errors.append("Новая группа: укажите курс и факультет")
            if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", item["email"]):
                errors.append("Некорректный email")
            result.append(
                ImportRowOut(
                    row=item["row"],
                    full_name=item["full_name"],
                    iin=item["iin"],
                    group=item["group"],
                    course=int(item["course"]) if item.get("course", "").isdigit() else None,
                    faculty=item.get("faculty") or None,
                    email=item["email"],
                    phone=item.get("phone", ""),
                    errors=errors,
                )
            )
        return result

    async def import_preview(self, content: bytes) -> ImportPreview:
        parsed = await asyncio.to_thread(self._parse, content)
        rows = await self._validate(parsed)
        errors = sum(1 for r in rows if r.errors)
        return ImportPreview(rows=rows, valid_count=len(rows) - errors, error_count=errors)

    async def import_commit(self, content: bytes) -> ImportResult:
        preview = await self.import_preview(content)
        if preview.error_count:
            raise ValidationException(
                f"File has {preview.error_count} invalid rows; fix them and retry"
            )

        groups: dict[str, Group] = {g.name: g for g in await self._groups.list_all()}
        existing = {s.iin: s for s in await self._students.get_by_iins([r.iin for r in preview.rows])}
        created = updated = 0
        for row in preview.rows:
            group = groups.get(row.group)
            if group is None:
                group = await self._groups.add(
                    Group(name=row.group, course=row.course, faculty=row.faculty)
                )
                groups[row.group] = group
            student = existing.get(row.iin)
            if student is None:
                await self._students.add(
                    Student(
                        full_name=row.full_name,
                        iin=row.iin,
                        group_id=group.id,
                        email=row.email,
                        phone=row.phone or None,
                    )
                )
                created += 1
            else:
                student.full_name = row.full_name
                student.group_id = group.id
                student.email = row.email
                student.phone = row.phone or None
                student.study_status = StudyStatus.STUDYING
                updated += 1

        file_iins = {r.iin for r in preview.rows}
        archived = 0
        for student in await self._students.list_studying():
            if student.iin not in file_iins:
                student.study_status = StudyStatus.ARCHIVED
                archived += 1
        await self._students.flush()
        return ImportResult(created=created, updated=updated, archived=archived)
