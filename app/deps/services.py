from fastapi import Depends

from app.deps.external import get_email_notifier, get_storage, get_whatsapp_notifier
from app.deps.repositories import (
    get_application_repository,
    get_audit_log_repository,
    get_category_repository,
    get_collection_repository,
    get_document_repository,
    get_document_type_repository,
    get_group_repository,
    get_invite_repository,
    get_notification_repository,
    get_reject_reason_repository,
    get_status_category_repository,
    get_student_repository,
    get_student_status_repository,
    get_template_repository,
    get_user_repository,
)
from app.external import Notifier, Storage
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
from app.services.application_service import ApplicationService
from app.services.audit_service import AuditService
from app.services.auth_service import AuthService
from app.services.catalog_service import CatalogService
from app.services.collection_service import CollectionService
from app.services.document_service import DocumentService
from app.services.export_service import ExportService
from app.services.invite_service import InviteService
from app.services.notification_service import NotificationService
from app.services.registry_service import RegistryService
from app.services.review_service import ReviewService
from app.services.student_service import StudentService


def get_audit_service(repo: AuditLogRepository = Depends(get_audit_log_repository)) -> AuditService:
    return AuditService(repo)


def get_notification_service(
    repo: NotificationRepository = Depends(get_notification_repository),
    students: StudentRepository = Depends(get_student_repository),
    email: Notifier = Depends(get_email_notifier),
    whatsapp: Notifier = Depends(get_whatsapp_notifier),
) -> NotificationService:
    return NotificationService(repo, students, email, whatsapp)


def get_auth_service(
    users: UserRepository = Depends(get_user_repository),
    students: StudentRepository = Depends(get_student_repository),
    invites: InviteRepository = Depends(get_invite_repository),
    audit: AuditService = Depends(get_audit_service),
) -> AuthService:
    return AuthService(users, students, invites, audit)


def get_student_service(
    students: StudentRepository = Depends(get_student_repository),
    groups: GroupRepository = Depends(get_group_repository),
    audit: AuditService = Depends(get_audit_service),
) -> StudentService:
    return StudentService(students, groups, audit)


def get_invite_service(
    students: StudentRepository = Depends(get_student_repository),
    invites: InviteRepository = Depends(get_invite_repository),
    notifications: NotificationService = Depends(get_notification_service),
    audit: AuditService = Depends(get_audit_service),
) -> InviteService:
    return InviteService(students, invites, notifications, audit)


def get_catalog_service(
    categories: CategoryRepository = Depends(get_category_repository),
    status_categories: StatusCategoryRepository = Depends(get_status_category_repository),
    reject_reasons: RejectReasonRepository = Depends(get_reject_reason_repository),
    document_types: DocumentTypeRepository = Depends(get_document_type_repository),
    templates: TemplateRepository = Depends(get_template_repository),
) -> CatalogService:
    return CatalogService(categories, status_categories, reject_reasons, document_types, templates)


def get_document_service(
    documents: DocumentRepository = Depends(get_document_repository),
    document_types: DocumentTypeRepository = Depends(get_document_type_repository),
    storage: Storage = Depends(get_storage),
    audit: AuditService = Depends(get_audit_service),
) -> DocumentService:
    return DocumentService(documents, document_types, storage, audit)


def get_application_service(
    applications: ApplicationRepository = Depends(get_application_repository),
    documents: DocumentRepository = Depends(get_document_repository),
    document_service: DocumentService = Depends(get_document_service),
    audit: AuditService = Depends(get_audit_service),
) -> ApplicationService:
    return ApplicationService(applications, documents, document_service, audit)


def get_review_service(
    applications: ApplicationRepository = Depends(get_application_repository),
    documents: DocumentRepository = Depends(get_document_repository),
    reject_reasons: RejectReasonRepository = Depends(get_reject_reason_repository),
    statuses: StudentStatusRepository = Depends(get_student_status_repository),
    notifications: NotificationService = Depends(get_notification_service),
    audit: AuditService = Depends(get_audit_service),
) -> ReviewService:
    return ReviewService(applications, documents, reject_reasons, statuses, notifications, audit)


def get_collection_service(
    collections: CollectionRepository = Depends(get_collection_repository),
    templates: TemplateRepository = Depends(get_template_repository),
    students: StudentRepository = Depends(get_student_repository),
    applications: ApplicationRepository = Depends(get_application_repository),
    notifications: NotificationService = Depends(get_notification_service),
    audit: AuditService = Depends(get_audit_service),
) -> CollectionService:
    return CollectionService(collections, templates, students, applications, notifications, audit)


def get_registry_service(
    statuses: StudentStatusRepository = Depends(get_student_status_repository),
    status_categories: StatusCategoryRepository = Depends(get_status_category_repository),
    notifications: NotificationService = Depends(get_notification_service),
    audit: AuditService = Depends(get_audit_service),
) -> RegistryService:
    return RegistryService(statuses, status_categories, notifications, audit)


def get_export_service(
    collections: CollectionRepository = Depends(get_collection_repository),
    applications: ApplicationRepository = Depends(get_application_repository),
    storage: Storage = Depends(get_storage),
    audit: AuditService = Depends(get_audit_service),
) -> ExportService:
    return ExportService(collections, applications, storage, audit)
