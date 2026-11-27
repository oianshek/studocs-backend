from app.repositories.application_repository import ApplicationRepository
from app.repositories.base import BaseRepository
from app.repositories.collection_repository import CollectionRepository
from app.repositories.document_repository import DocumentRepository
from app.repositories.document_type_repository import DocumentTypeRepository
from app.repositories.group_repository import GroupRepository
from app.repositories.invite_repository import InviteRepository
from app.repositories.notification_repository import AuditLogRepository, NotificationRepository
from app.repositories.simple_repositories import (
    CategoryRepository,
    RejectReasonRepository,
    StatusCategoryRepository,
)
from app.repositories.student_repository import StudentRepository
from app.repositories.student_status_repository import StudentStatusRepository
from app.repositories.template_repository import TemplateRepository
from app.repositories.user_repository import UserRepository

__all__ = [
    "ApplicationRepository",
    "AuditLogRepository",
    "BaseRepository",
    "CategoryRepository",
    "CollectionRepository",
    "DocumentRepository",
    "DocumentTypeRepository",
    "GroupRepository",
    "InviteRepository",
    "NotificationRepository",
    "RejectReasonRepository",
    "StatusCategoryRepository",
    "StudentRepository",
    "StudentStatusRepository",
    "TemplateRepository",
    "UserRepository",
]
