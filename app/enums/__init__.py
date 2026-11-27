from enum import StrEnum


class UserRole(StrEnum):
    DEAN = "dean"
    STUDENT = "student"


class AccountStatus(StrEnum):
    IMPORTED = "imported"
    INVITED = "invited"
    ACTIVE = "active"


class StudyStatus(StrEnum):
    STUDYING = "studying"
    ARCHIVED = "archived"


class DocumentStatus(StrEnum):
    UPLOADED = "uploaded"
    ACCEPTED = "accepted"
    REJECTED = "rejected"


class ApplicationStatus(StrEnum):
    NOT_STARTED = "not_started"
    DRAFT = "draft"
    SUBMITTED = "submitted"
    ACCEPTED = "accepted"
    REVISION = "revision"
    CANCELLED = "cancelled"


class CollectionStatus(StrEnum):
    DRAFT = "draft"
    OPEN = "open"
    CLOSED = "closed"


class StudentStatusState(StrEnum):
    CONFIRMED = "confirmed"
    EXPIRED = "expired"


class NotificationChannel(StrEnum):
    EMAIL = "email"
    WHATSAPP = "whatsapp"


class NotificationStatus(StrEnum):
    PENDING = "pending"
    SENT = "sent"
    FAILED = "failed"
