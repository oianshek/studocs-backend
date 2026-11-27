from datetime import date, timedelta
from typing import Optional

from sqlalchemy import func, select

from app.enums import StudentStatusState
from app.models import Group, Student, StudentStatus
from app.repositories.base import BaseRepository


class StudentStatusRepository(BaseRepository[StudentStatus]):
    model = StudentStatus

    async def list_filtered(
        self,
        status_category_id: Optional[int] = None,
        state: Optional[StudentStatusState] = None,
        faculty: Optional[str] = None,
        course: Optional[int] = None,
        group_id: Optional[int] = None,
        expiring_within_days: Optional[int] = None,
    ) -> list[StudentStatus]:
        stmt = (
            self._select()
            .join(Student, Student.id == StudentStatus.student_id)
            .join(Group, Group.id == Student.group_id, isouter=True)
        )
        if status_category_id is not None:
            stmt = stmt.where(StudentStatus.status_category_id == status_category_id)
        if state is not None:
            stmt = stmt.where(StudentStatus.state == state)
        if faculty:
            stmt = stmt.where(Group.faculty == faculty)
        if course is not None:
            stmt = stmt.where(Group.course == course)
        if group_id is not None:
            stmt = stmt.where(Student.group_id == group_id)
        if expiring_within_days is not None:
            limit = date.today() + timedelta(days=expiring_within_days)
            stmt = stmt.where(
                StudentStatus.valid_until.is_not(None),
                StudentStatus.valid_until <= limit,
                StudentStatus.state == StudentStatusState.CONFIRMED,
            )
        return await self._all(stmt.order_by(Student.full_name))

    async def find_for_student_category(
        self, student_id: int, status_category_id: int
    ) -> Optional[StudentStatus]:
        return await self._one(
            self._select().where(
                StudentStatus.student_id == student_id,
                StudentStatus.status_category_id == status_category_id,
            )
        )

    async def list_due_for_expiry(self) -> list[StudentStatus]:
        return await self._all(
            self._select().where(
                StudentStatus.state == StudentStatusState.CONFIRMED,
                StudentStatus.valid_until.is_not(None),
                StudentStatus.valid_until < date.today(),
            )
        )

    async def expiring_counts_by_category(self, within_days: int) -> dict[int, int]:
        today = date.today()
        result = await self.session.execute(
            select(StudentStatus.status_category_id, func.count())
            .where(
                StudentStatus.state == StudentStatusState.CONFIRMED,
                StudentStatus.valid_until.is_not(None),
                StudentStatus.valid_until >= today,
                StudentStatus.valid_until <= today + timedelta(days=within_days),
            )
            .group_by(StudentStatus.status_category_id)
        )
        return {cid: cnt for cid, cnt in result.all()}

    async def counts_by_category(self) -> dict[int, int]:
        result = await self.session.execute(
            select(StudentStatus.status_category_id, func.count())
            .where(StudentStatus.state == StudentStatusState.CONFIRMED)
            .group_by(StudentStatus.status_category_id)
        )
        return {cid: cnt for cid, cnt in result.all()}
