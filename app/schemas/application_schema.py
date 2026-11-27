from datetime import date, datetime
from typing import Any, Optional

from pydantic import BaseModel

from app.enums import ApplicationStatus, CollectionStatus, DocumentStatus
from app.schemas.catalog_schema import RejectReasonOut
from app.schemas.common_schema import ORMModel
from app.schemas.student_schema import StudentBrief


class DocumentOut(ORMModel):
    id: int
    document_type_id: int
    original_name: str
    mime_type: str
    size_bytes: int
    fields: dict[str, Any]
    status: DocumentStatus
    reject_reason: Optional[RejectReasonOut] = None
    comment: Optional[str] = None
    version: int
    created_at: datetime
    reviewed_at: Optional[datetime] = None
    valid_until: Optional[date] = None


class MyDocumentOut(DocumentOut):
    document_type_name: str


class ItemOut(BaseModel):
    id: int
    document_type_id: int
    document_type_name: str
    is_required: bool
    allowed_formats: list[str]
    max_size_mb: int
    fields_schema: dict[str, Any]
    validity_days: Optional[int] = None
    document: Optional[DocumentOut] = None


class CollectionBrief(BaseModel):
    id: int
    title: str
    deadline: datetime
    status: CollectionStatus
    instruction: Optional[str] = None


class ApplicationOut(BaseModel):
    id: int
    collection: CollectionBrief
    student: StudentBrief
    status: ApplicationStatus
    is_overdue: bool
    submitted_at: Optional[datetime] = None
    accepted_at: Optional[datetime] = None
    cancelled_at: Optional[datetime] = None
    cancel_comment: Optional[str] = None
    items: list[ItemOut]


class AttachRequest(BaseModel):
    document_id: int


class RejectRequest(BaseModel):
    reason_id: int
    comment: Optional[str] = None
