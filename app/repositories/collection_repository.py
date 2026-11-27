from typing import Optional

from sqlalchemy import select

from app.enums import CollectionStatus
from app.models import Collection, CollectionAssignment, Group, Student
from app.repositories.base import BaseRepository


class CollectionRepository(BaseRepository[Collection]):
    model = Collection

    async def list_filtered(self, status: Optional[CollectionStatus] = None) -> list[Collection]:
        stmt = self._select()
        if status is not None:
            stmt = stmt.where(Collection.status == status)
        return await self._all(stmt.order_by(Collection.id.desc()))

    async def assigned_student_ids(self, collection_id: int) -> list[int]:
        result = await self.session.execute(
            select(CollectionAssignment.student_id).where(
                CollectionAssignment.collection_id == collection_id
            )
        )
        return list(result.scalars().all())

    async def assigned_group_names(self, collection_id: int) -> list[str]:
        result = await self.session.execute(
            select(Group.name)
            .join(Student, Student.group_id == Group.id)
            .join(CollectionAssignment, CollectionAssignment.student_id == Student.id)
            .where(CollectionAssignment.collection_id == collection_id)
            .distinct()
            .order_by(Group.name)
        )
        return list(result.scalars().all())
