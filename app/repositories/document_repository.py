from sqlalchemy import func, select

from app.enums import DocumentStatus
from app.models import Document
from app.repositories.base import BaseRepository


class DocumentRepository(BaseRepository[Document]):
    model = Document

    async def list_by_student(self, student_id: int) -> list[Document]:
        return await self._all(
            self._select().where(Document.student_id == student_id).order_by(Document.id.desc())
        )

    async def list_accepted_by_student(self, student_id: int) -> list[Document]:
        return await self._all(
            self._select()
            .where(Document.student_id == student_id, Document.status == DocumentStatus.ACCEPTED)
            .order_by(Document.id.desc())
        )

    async def count_by_student_and_type(self, student_id: int, document_type_id: int) -> int:
        result = await self.session.execute(
            select(func.count())
            .select_from(Document)
            .where(Document.student_id == student_id, Document.document_type_id == document_type_id)
        )
        return int(result.scalar_one())
