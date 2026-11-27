from datetime import datetime, timezone

from app.core.security import create_access_token, hash_password, hash_token, verify_password
from app.enums import AccountStatus, UserRole
from app.exceptions import (
    BadRequestException,
    ConflictException,
    EntityNotFoundException,
    InvalidCredentialsException,
    ValidationException,
)
from app.models import User
from app.repositories import InviteRepository, StudentRepository, UserRepository
from app.schemas.auth_schema import AcceptInviteRequest, InviteInfo
from app.services.audit_service import AuditService


class AuthService:
    def __init__(
        self,
        user_repo: UserRepository,
        student_repo: StudentRepository,
        invite_repo: InviteRepository,
        audit: AuditService,
    ):
        self._users = user_repo
        self._students = student_repo
        self._invites = invite_repo
        self._audit = audit

    async def login(self, email: str, password: str) -> tuple[User, str]:
        user = await self._users.get_by_email(email.strip())
        if user is None or not verify_password(password, user.password_hash):
            raise InvalidCredentialsException()
        await self._audit.log(user.id, "auth.login", "user", user.id)
        return user, create_access_token(user.id, user.role.value)

    async def _valid_invite(self, token: str):
        invite = await self._invites.get_by_token_hash(hash_token(token))
        if invite is None:
            raise EntityNotFoundException("Invite")
        if invite.used_at is not None or invite.expires_at < datetime.now(timezone.utc):
            raise BadRequestException("Invite link is expired or already used")
        return invite

    async def invite_info(self, token: str) -> InviteInfo:
        invite = await self._valid_invite(token)
        student = await self._students.get_one(invite.student_id)
        return InviteInfo(email=student.email, full_name=student.full_name)

    async def accept_invite(self, req: AcceptInviteRequest) -> tuple[User, str]:
        if not req.consent:
            raise ValidationException("Consent to personal data processing is required")
        invite = await self._valid_invite(req.token)
        student = await self._students.get_one(invite.student_id)
        if await self._users.get_by_student_id(student.id) or await self._users.get_by_email(student.email):
            raise ConflictException("Account already exists")

        now = datetime.now(timezone.utc)
        user = await self._users.add(
            User(
                email=student.email,
                password_hash=hash_password(req.password),
                role=UserRole.STUDENT,
                student_id=student.id,
                consent_given_at=now,
            )
        )
        student.account_status = AccountStatus.ACTIVE
        invite.used_at = now
        await self._users.flush()
        await self._audit.log(user.id, "auth.accept_invite", "user", user.id)
        user = await self._users.get_one(user.id)  # reload with the student relationship
        return user, create_access_token(user.id, user.role.value)

    async def give_consent(self, user: User) -> User:
        if user.consent_given_at is None:
            user.consent_given_at = datetime.now(timezone.utc)
            await self._users.flush()
            await self._audit.log(user.id, "auth.consent", "user", user.id)
        return user
