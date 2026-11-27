import logging
import re
from datetime import datetime, timezone

from app.enums import NotificationChannel, NotificationStatus
from app.external import Notifier
from app.models import Notification, Student
from app.repositories import NotificationRepository, StudentRepository

logger = logging.getLogger("app.notifications")

_INVITE_TOKEN = re.compile(r"token=[A-Za-z0-9_-]+")


class NotificationService:
    def __init__(
        self,
        repo: NotificationRepository,
        student_repo: StudentRepository,
        email_notifier: Notifier,
        whatsapp_notifier: Notifier,
    ):
        self._repo = repo
        self._student_repo = student_repo
        self._notifiers = {
            NotificationChannel.EMAIL: email_notifier,
            NotificationChannel.WHATSAPP: whatsapp_notifier,
        }

    async def enqueue(self, student: Student, text: str) -> None:
        """Queue the message for every channel the student has; the worker sends it."""
        channels = [NotificationChannel.EMAIL]
        if student.phone:
            channels.append(NotificationChannel.WHATSAPP)
        await self._repo.add_many(
            [Notification(student_id=student.id, channel=ch, text=text) for ch in channels]
        )

    async def dispatch_pending(self, limit: int = 50) -> int:
        sent = 0
        for item in await self._repo.list_pending(limit):
            student = await self._student_repo.get_one(item.student_id)
            to = None
            if student is not None:
                to = student.email if item.channel == NotificationChannel.EMAIL else student.phone
            try:
                if not to:
                    raise ValueError("no recipient address")
                await self._notifiers[item.channel].send(to, item.text)
                item.status = NotificationStatus.SENT
                item.text = _INVITE_TOKEN.sub("token=***", item.text)
                item.sent_at = datetime.now(timezone.utc)
                sent += 1
            except Exception as e:  # noqa: BLE001 - one bad message must not stop the batch
                logger.warning("notification %s failed: %s", item.id, e)
                item.status = NotificationStatus.FAILED
                item.error = str(e)[:1000]
        await self._repo.flush()
        return sent
