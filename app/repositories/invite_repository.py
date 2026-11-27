from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import update

from app.models import Invite
from app.repositories.base import BaseRepository


class InviteRepository(BaseRepository[Invite]):
    model = Invite

    async def get_by_token_hash(self, token_hash: str) -> Optional[Invite]:
        return await self._one(self._select().where(Invite.token_hash == token_hash))

    async def invalidate_for_student(self, student_id: int) -> None:
        await self.session.execute(
            update(Invite)
            .where(Invite.student_id == student_id, Invite.used_at.is_(None))
            .values(used_at=datetime.now(timezone.utc))
        )
