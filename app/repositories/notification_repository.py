from app.enums import NotificationStatus
from app.models import AuditLog, Notification
from app.repositories.base import BaseRepository


class NotificationRepository(BaseRepository[Notification]):
    model = Notification

    async def list_pending(self, limit: int = 50) -> list[Notification]:
        return await self._all(
            self._select()
            .where(Notification.status == NotificationStatus.PENDING)
            .order_by(Notification.id)
            .limit(limit)
            .with_for_update(skip_locked=True)
        )


class AuditLogRepository(BaseRepository[AuditLog]):
    model = AuditLog
