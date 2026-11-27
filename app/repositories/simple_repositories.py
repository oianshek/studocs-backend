from typing import Optional

from app.models import Category, RejectReason, StatusCategory
from app.repositories.base import BaseRepository


class CategoryRepository(BaseRepository[Category]):
    model = Category

    async def list_all(self) -> list[Category]:
        return await self._all(self._select().order_by(Category.name, Category.subtype))

    async def get_by_name_subtype(self, name: str, subtype: Optional[str]) -> Optional[Category]:
        stmt = self._select().where(Category.name == name)
        stmt = stmt.where(Category.subtype.is_(None) if subtype is None else Category.subtype == subtype)
        return await self._one(stmt)


class StatusCategoryRepository(BaseRepository[StatusCategory]):
    model = StatusCategory

    async def list_all(self) -> list[StatusCategory]:
        return await self._all(self._select().order_by(StatusCategory.name))

    async def get_by_code(self, code: str) -> Optional[StatusCategory]:
        return await self._one(self._select().where(StatusCategory.code == code))


class RejectReasonRepository(BaseRepository[RejectReason]):
    model = RejectReason

    async def list_all(self) -> list[RejectReason]:
        return await self._all(self._select().order_by(RejectReason.text))
