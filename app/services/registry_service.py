import asyncio
import io
from typing import Optional

from openpyxl import Workbook

from app.enums import StudentStatusState
from app.models import StudentStatus
from app.repositories import StatusCategoryRepository, StudentStatusRepository
from app.schemas.registry_schema import RegistryTile
from app.services.audit_service import AuditService
from app.services.notification_service import NotificationService
from app.utils.excel import append_row, export_filename, style_table


EXPIRING_SOON_DAYS = 30


class RegistryService:
    def __init__(
        self,
        statuses: StudentStatusRepository,
        status_categories: StatusCategoryRepository,
        notifications: NotificationService,
        audit: AuditService,
    ):
        self._statuses = statuses
        self._categories = status_categories
        self._notifications = notifications
        self._audit = audit

    async def tiles(self) -> list[RegistryTile]:
        counts = await self._statuses.counts_by_category()
        expiring = await self._statuses.expiring_counts_by_category(EXPIRING_SOON_DAYS)
        return [
            RegistryTile(
                status_category=c,
                confirmed_count=counts.get(c.id, 0),
                expiring_count=expiring.get(c.id, 0),
            )
            for c in await self._categories.list_all()
        ]

    async def list(self, **filters) -> list[StudentStatus]:
        return await self._statuses.list_filtered(**filters)

    async def export_xlsx(self, actor_id: int, **filters) -> tuple[bytes, str]:
        rows = await self._statuses.list_filtered(**filters)
        await self._audit.log(actor_id, "export.registry", "student_status", None, {"rows": len(rows)})

        def _build() -> bytes:
            wb = Workbook()
            ws = wb.active
            ws.title = "Реестр"
            append_row(ws, ["ФИО", "ИИН", "Факультет", "Курс", "Группа", "Статус", "Действует с", "Действует до", "Состояние"])
            for r in rows:
                group = r.student.group
                append_row(ws, [
                    r.student.full_name,
                    r.student.iin,
                    group.faculty if group else "",
                    group.course if group else "",
                    group.name if group else "",
                    r.status_category.name,
                    r.valid_from,
                    r.valid_until,
                    "подтверждён" if r.state == StudentStatusState.CONFIRMED else "истёк",
                ])
            style_table(ws)
            buf = io.BytesIO()
            wb.save(buf)
            return buf.getvalue()

        parts = ["Реестр льготных статусов"]
        if filters.get("status_category_id") is not None:
            category = await self._categories.get_one(filters["status_category_id"])
            if category:
                parts.append(category.name)
        if filters.get("expiring_within_days") is not None:
            parts.append("истекают скоро")
        elif filters.get("state") is not None:
            parts.append("подтверждённые" if filters["state"] == StudentStatusState.CONFIRMED else "истёкшие")
        if any(filters.get(k) for k in ("faculty", "course", "group_id")):
            parts.append("с фильтром")
        return await asyncio.to_thread(_build), export_filename(*parts, extension="xlsx")

    async def expire_due(self) -> int:
        due = await self._statuses.list_due_for_expiry()
        for entry in due:
            entry.state = StudentStatusState.EXPIRED
            await self._notifications.enqueue(
                entry.student,
                f"Срок статуса «{entry.status_category.name}» истёк. "
                "Деканат запросит новые документы.",
            )
        await self._statuses.flush()
        return len(due)
