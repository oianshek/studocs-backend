from typing import Optional, Sequence

from sqlalchemy import or_

from app.enums import AccountStatus, StudyStatus
from app.models import Student
from app.repositories.base import BaseRepository


class StudentRepository(BaseRepository[Student]):
    model = Student

    async def get_by_iin(self, iin: str) -> Optional[Student]:
        return await self._one(self._select().where(Student.iin == iin))

    async def get_by_iins(self, iins: Sequence[str]) -> list[Student]:
        if not iins:
            return []
        return await self._all(self._select().where(Student.iin.in_(iins)))

    async def list_filtered(
        self,
        group_id: Optional[int] = None,
        account_status: Optional[AccountStatus] = None,
        study_status: Optional[StudyStatus] = None,
        search: Optional[str] = None,
        offset: int = 0,
        limit: int = 500,
    ) -> list[Student]:
        stmt = self._select()
        if group_id is not None:
            stmt = stmt.where(Student.group_id == group_id)
        if account_status is not None:
            stmt = stmt.where(Student.account_status == account_status)
        if study_status is not None:
            stmt = stmt.where(Student.study_status == study_status)
        if search:
            like = f"%{search}%"
            stmt = stmt.where(or_(Student.full_name.ilike(like), Student.iin.like(like)))
        return await self._all(stmt.order_by(Student.full_name).offset(offset).limit(limit))

    async def list_by_groups(self, group_ids: Sequence[int]) -> list[Student]:
        if not group_ids:
            return []
        return await self._all(
            self._select().where(
                Student.group_id.in_(group_ids), Student.study_status == StudyStatus.STUDYING
            )
        )

    async def list_studying(self) -> list[Student]:
        return await self._all(self._select().where(Student.study_status == StudyStatus.STUDYING))
