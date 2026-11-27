from typing import Optional

from sqlalchemy import func

from app.models import User
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    model = User

    async def get_by_email(self, email: str) -> Optional[User]:
        return await self._one(self._select().where(func.lower(User.email) == email.lower()))

    async def get_by_student_id(self, student_id: int) -> Optional[User]:
        return await self._one(self._select().where(User.student_id == student_id))
