import asyncio
import io
import os
import re
import zipfile

from openpyxl import Workbook

from app.enums import ApplicationStatus
from app.exceptions import EntityNotFoundException
from app.external import Storage
from app.repositories import ApplicationRepository, CollectionRepository
from app.services.audit_service import AuditService
from app.utils.excel import append_row, export_filename, style_table


def _safe(name: str) -> str:
    return re.sub(r'[\\/:*?"<>|]+', "_", name).strip() or "_"


class ExportService:
    def __init__(
        self,
        collections: CollectionRepository,
        applications: ApplicationRepository,
        storage: Storage,
        audit: AuditService,
    ):
        self._collections = collections
        self._apps = applications
        self._storage = storage
        self._audit = audit

    async def _accepted(self, collection_id: int):
        collection = await self._collections.get_one(collection_id)
        if collection is None:
            raise EntityNotFoundException("Collection", "id", collection_id)
        apps = await self._apps.list_by_collection(collection_id, ApplicationStatus.ACCEPTED)
        return collection, apps

    @staticmethod
    def _xlsx(collection, apps) -> bytes:
        types = [dt.document_type.name for dt in collection.document_types]
        wb = Workbook()
        ws = wb.active
        ws.title = "Принятые заявки"
        append_row(ws, ["№", "ФИО", "ИИН", "Факультет", "Курс", "Группа", "Email", "Телефон", *types])
        for n, app in enumerate(apps, start=1):
            s = app.student
            docs = {i.document_type.name: i.document for i in app.items}
            append_row(ws, [
                n,
                s.full_name,
                s.iin,
                s.group.faculty if s.group else "",
                s.group.course if s.group else "",
                s.group.name if s.group else "",
                s.email,
                s.phone or "",
                *["да" if docs.get(t) else "" for t in types],
            ])
        style_table(ws)
        buf = io.BytesIO()
        wb.save(buf)
        return buf.getvalue()

    async def collection_xlsx(self, collection_id: int, actor_id: int) -> tuple[bytes, str]:
        collection, apps = await self._accepted(collection_id)
        await self._audit.log(actor_id, "export.collection_xlsx", "collection", collection_id)
        filename = export_filename(collection.title, "принятые заявки", extension="xlsx")
        return await asyncio.to_thread(self._xlsx, collection, apps), filename

    async def collection_zip(self, collection_id: int, actor_id: int) -> tuple[bytes, str]:
        collection, apps = await self._accepted(collection_id)
        files: list[tuple[str, bytes]] = [
            (
                export_filename(collection.title, "принятые заявки", extension="xlsx"),
                await asyncio.to_thread(self._xlsx, collection, apps),
            )
        ]
        for app in apps:
            folder = f"{_safe(app.student.full_name)}_{app.student.iin}"
            for item in app.items:
                if item.document is None:
                    continue
                try:
                    content = await self._storage.read(item.document.storage_key)
                except FileNotFoundError:
                    continue
                ext = os.path.splitext(item.document.storage_key)[1]
                files.append((f"{folder}/{_safe(item.document_type.name)}{ext}", content))

        def _zip() -> bytes:
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
                for path, content in files:
                    zf.writestr(path, content)
            return buf.getvalue()

        await self._audit.log(actor_id, "export.collection_zip", "collection", collection_id)
        filename = export_filename(collection.title, "документы", extension="zip")
        return await asyncio.to_thread(_zip), filename
