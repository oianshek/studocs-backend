from typing import Any, Optional

from app.models import AuditLog
from app.repositories import AuditLogRepository


class AuditService:
    def __init__(self, repo: AuditLogRepository):
        self._repo = repo

    async def log(
        self,
        user_id: Optional[int],
        action: str,
        object_type: str,
        object_id: Optional[int] = None,
        details: Optional[dict[str, Any]] = None,
    ) -> None:
        await self._repo.add(
            AuditLog(
                user_id=user_id,
                action=action,
                object_type=object_type,
                object_id=object_id,
                details=details or {},
            )
        )
