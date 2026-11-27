from typing import Optional

from app.models import DocumentType
from app.repositories.base import BaseRepository


class DocumentTypeRepository(BaseRepository[DocumentType]):
    model = DocumentType

    async def list_all(self) -> list[DocumentType]:
        return await self._all(self._select().order_by(DocumentType.name))

    async def get_by_name(self, name: str) -> Optional[DocumentType]:
        return await self._one(self._select().where(DocumentType.name == name))
