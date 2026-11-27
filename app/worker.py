"""Background worker: sends queued notifications, expires student statuses.

Mail leaves from this process, so after changing SMTP_* restart the `worker`
container too (see MAIL_SETUP.md).
"""
import asyncio
import logging
import time

from app.core.db import AsyncSessionFactory
from app.external import EmailNotifier, WhatsAppNotifier
from app.repositories import (
    NotificationRepository,
    StatusCategoryRepository,
    StudentRepository,
    StudentStatusRepository,
    AuditLogRepository,
)
from app.services.audit_service import AuditService
from app.services.notification_service import NotificationService
from app.services.registry_service import RegistryService

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("worker")

POLL_SECONDS = 5
EXPIRY_EVERY_SECONDS = 3600


async def tick(expire: bool) -> None:
    async with AsyncSessionFactory() as session:
        notifications = NotificationService(
            NotificationRepository(session),
            StudentRepository(session),
            EmailNotifier(),
            WhatsAppNotifier(),
        )
        if expire:
            registry = RegistryService(
                StudentStatusRepository(session),
                StatusCategoryRepository(session),
                notifications,
                AuditService(AuditLogRepository(session)),
            )
            expired = await registry.expire_due()
            if expired:
                logger.info("expired %d statuses", expired)
        sent = await notifications.dispatch_pending()
        await session.commit()
        if sent:
            logger.info("sent %d notifications", sent)


async def main() -> None:
    last_expiry = 0.0
    while True:
        try:
            expire = time.monotonic() - last_expiry >= EXPIRY_EVERY_SECONDS
            await tick(expire)
            if expire:
                last_expiry = time.monotonic()
        except Exception:  # noqa: BLE001
            logger.exception("worker tick failed")
        await asyncio.sleep(POLL_SECONDS)


if __name__ == "__main__":
    asyncio.run(main())
