from datetime import datetime, timedelta, timezone
from typing import Optional

from app.core.security import generate_token, hash_token
from app.core.settings import settings
from app.enums import AccountStatus, StudyStatus
from app.exceptions import BadRequestException
from app.models import Invite, Student
from app.repositories import InviteRepository, StudentRepository
from app.schemas.student_schema import InviteRequest, InviteResult
from app.services.audit_service import AuditService
from app.services.notification_service import NotificationService


class InviteService:
    def __init__(
        self,
        student_repo: StudentRepository,
        invite_repo: InviteRepository,
        notifications: NotificationService,
        audit: AuditService,
    ):
        self._students = student_repo
        self._invites = invite_repo
        self._notifications = notifications
        self._audit = audit

    async def _select(self, req: InviteRequest) -> list[Student]:
        if req.student_ids:
            students = await self._students.get_many(req.student_ids)
        elif req.group_id is not None:
            students = await self._students.list_filtered(group_id=req.group_id, study_status=StudyStatus.STUDYING)
        elif req.all_inactive:
            students = await self._students.list_filtered(study_status=StudyStatus.STUDYING, limit=100000)
        else:
            raise BadRequestException("Specify student_ids, group_id or all_inactive")
        return [s for s in students if s.account_status != AccountStatus.ACTIVE]

    async def invite(self, req: InviteRequest, actor_id: int) -> InviteResult:
        students = await self._select(req)
        expires = datetime.now(timezone.utc) + timedelta(hours=settings.INVITE_TTL_HOURS)
        for student in students:
            await self._invites.invalidate_for_student(student.id)
            token = generate_token()
            await self._invites.add(
                Invite(student_id=student.id, token_hash=hash_token(token), expires_at=expires)
            )
            student.account_status = AccountStatus.INVITED
            link = f"{settings.FRONTEND_URL}/invite?token={token}"
            await self._notifications.enqueue(
                student,
                f"Здравствуйте, {student.full_name}! Вас пригласили в систему сбора документов. "
                f"Задайте пароль по ссылке (действует {settings.INVITE_TTL_HOURS} ч): {link}",
            )
        await self._audit.log(actor_id, "invite.send", "student", None, {"count": len(students)})
        return InviteResult(invited=len(students))
