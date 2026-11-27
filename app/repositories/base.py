from __future__ import annotations

from typing import Any, Generic, Optional, Sequence, Type, TypeVar

from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import Select

from app.exceptions import DatabaseErrorException
from app.models.base import Base

ModelType = TypeVar("ModelType", bound=Base)


class BaseRepository(Generic[ModelType]):
    model: Type[ModelType]

    def __init__(self, session: AsyncSession):
        self.session = session

    def _select(self) -> Select:
        return select(self.model)

    async def _all(self, stmt: Select) -> list[ModelType]:
        try:
            result = await self.session.execute(stmt)
            return list(result.unique().scalars().all())
        except SQLAlchemyError as e:
            raise DatabaseErrorException(str(e))

    async def _one(self, stmt: Select) -> Optional[ModelType]:
        try:
            result = await self.session.execute(stmt)
            return result.unique().scalar_one_or_none()
        except SQLAlchemyError as e:
            raise DatabaseErrorException(str(e))

    async def get_one(self, entity_id: int) -> Optional[ModelType]:
        return await self._one(
            self._select()
            .where(self.model.id == entity_id)
            .execution_options(populate_existing=True)
        )

    async def get_multi(self, offset: int = 0, limit: int = 100) -> list[ModelType]:
        return await self._all(self._select().order_by(self.model.id).offset(offset).limit(limit))

    async def get_by(self, **filters: Any) -> list[ModelType]:
        return await self._all(self._select().filter_by(**filters).order_by(self.model.id))

    async def get_many(self, ids: Sequence[int]) -> list[ModelType]:
        if not ids:
            return []
        return await self._all(self._select().where(self.model.id.in_(ids)))

    async def count(self, **filters: Any) -> int:
        try:
            stmt = select(func.count()).select_from(self.model).filter_by(**filters)
            return int((await self.session.execute(stmt)).scalar_one() or 0)
        except SQLAlchemyError as e:
            raise DatabaseErrorException(str(e))

    async def add(self, entity: ModelType) -> ModelType:
        try:
            self.session.add(entity)
            await self.session.flush()
            return entity
        except SQLAlchemyError as e:
            raise DatabaseErrorException(str(e))

    async def add_many(self, entities: Sequence[ModelType]) -> None:
        try:
            self.session.add_all(entities)
            await self.session.flush()
        except SQLAlchemyError as e:
            raise DatabaseErrorException(str(e))

    async def flush(self) -> None:
        try:
            await self.session.flush()
        except SQLAlchemyError as e:
            raise DatabaseErrorException(str(e))

    async def refresh(self, entity: ModelType) -> ModelType:
        await self.session.refresh(entity)
        return entity

    async def delete(self, entity: ModelType) -> None:
        try:
            await self.session.delete(entity)
            await self.session.flush()
        except SQLAlchemyError as e:
            raise DatabaseErrorException(str(e))
