from typing import Optional

from sqlalchemy import func, select

from app.enums import StudyStatus
from app.models import Group, Student
from app.repositories.base import BaseRepository


class GroupRepository(BaseRepository[Group]):
    model = Group

    async def get_by_name(self, name: str) -> Optional[Group]:
        return await self._one(self._select().where(Group.name == name))

    async def list_all(self) -> list[Group]:
        return await self._all(self._select().order_by(Group.name))

    async def studying_counts(self) -> dict[int, int]:
        result = await self.session.execute(
            select(Student.group_id, func.count())
            .where(Student.study_status == StudyStatus.STUDYING, Student.group_id.is_not(None))
            .group_by(Student.group_id)
        )
        return {group_id: count for group_id, count in result.all()}
