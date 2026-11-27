from typing import Optional

from sqlalchemy import func, select

from app.enums import ApplicationStatus, DocumentStatus
from app.models import Application, ApplicationItem, Document
from app.repositories.base import BaseRepository


class ApplicationRepository(BaseRepository[Application]):
    model = Application

    async def list_by_student(self, student_id: int) -> list[Application]:
        return await self._all(
            self._select().where(Application.student_id == student_id).order_by(Application.id.desc())
        )

    async def list_by_collection(
        self, collection_id: int, status: Optional[ApplicationStatus] = None
    ) -> list[Application]:
        stmt = self._select().where(Application.collection_id == collection_id)
        if status is not None:
            stmt = stmt.where(Application.status == status)
        return await self._all(stmt.order_by(Application.id))

    async def find_by_document(self, document_id: int) -> list[Application]:
        return await self._all(
            self._select()
            .join(ApplicationItem, ApplicationItem.application_id == Application.id)
            .where(ApplicationItem.document_id == document_id)
        )

    async def status_counts(self, collection_id: int) -> dict[str, int]:
        result = await self.session.execute(
            select(Application.status, func.count())
            .where(Application.collection_id == collection_id)
            .group_by(Application.status)
        )
        return {status.value: count for status, count in result.all()}

    async def review_count(self, collection_id: int) -> int:
        """Reviewable applications holding at least one document that still waits for a decision."""
        result = await self.session.execute(
            select(func.count(func.distinct(Application.id)))
            .join(ApplicationItem, ApplicationItem.application_id == Application.id)
            .join(Document, Document.id == ApplicationItem.document_id)
            .where(
                Application.collection_id == collection_id,
                Application.status.in_([ApplicationStatus.SUBMITTED, ApplicationStatus.ACCEPTED]),
                Document.status == DocumentStatus.UPLOADED,
            )
        )
        return int(result.scalar_one())

    async def student_ids_in_collection(self, collection_id: int) -> set[int]:
        result = await self.session.execute(
            select(Application.student_id).where(Application.collection_id == collection_id)
        )
        return set(result.scalars().all())
