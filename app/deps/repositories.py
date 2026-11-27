from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_async_session
from app.repositories import (
    ApplicationRepository,
    AuditLogRepository,
    CategoryRepository,
    CollectionRepository,
    DocumentRepository,
    DocumentTypeRepository,
    GroupRepository,
    InviteRepository,
    NotificationRepository,
    RejectReasonRepository,
    StatusCategoryRepository,
    StudentRepository,
    StudentStatusRepository,
    TemplateRepository,
    UserRepository,
)


def get_user_repository(session: AsyncSession = Depends(get_async_session)) -> UserRepository:
    return UserRepository(session)


def get_student_repository(session: AsyncSession = Depends(get_async_session)) -> StudentRepository:
    return StudentRepository(session)


def get_group_repository(session: AsyncSession = Depends(get_async_session)) -> GroupRepository:
    return GroupRepository(session)


def get_invite_repository(session: AsyncSession = Depends(get_async_session)) -> InviteRepository:
    return InviteRepository(session)


def get_category_repository(session: AsyncSession = Depends(get_async_session)) -> CategoryRepository:
    return CategoryRepository(session)


def get_status_category_repository(
    session: AsyncSession = Depends(get_async_session),
) -> StatusCategoryRepository:
    return StatusCategoryRepository(session)


def get_reject_reason_repository(
    session: AsyncSession = Depends(get_async_session),
) -> RejectReasonRepository:
    return RejectReasonRepository(session)


def get_document_type_repository(
    session: AsyncSession = Depends(get_async_session),
) -> DocumentTypeRepository:
    return DocumentTypeRepository(session)


def get_template_repository(session: AsyncSession = Depends(get_async_session)) -> TemplateRepository:
    return TemplateRepository(session)


def get_collection_repository(
    session: AsyncSession = Depends(get_async_session),
) -> CollectionRepository:
    return CollectionRepository(session)


def get_application_repository(
    session: AsyncSession = Depends(get_async_session),
) -> ApplicationRepository:
    return ApplicationRepository(session)


def get_document_repository(session: AsyncSession = Depends(get_async_session)) -> DocumentRepository:
    return DocumentRepository(session)


def get_student_status_repository(
    session: AsyncSession = Depends(get_async_session),
) -> StudentStatusRepository:
    return StudentStatusRepository(session)


def get_notification_repository(
    session: AsyncSession = Depends(get_async_session),
) -> NotificationRepository:
    return NotificationRepository(session)


def get_audit_log_repository(session: AsyncSession = Depends(get_async_session)) -> AuditLogRepository:
    return AuditLogRepository(session)
