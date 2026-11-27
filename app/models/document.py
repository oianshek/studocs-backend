from datetime import date, datetime
from typing import Any, Optional

from sqlalchemy import BigInteger, DateTime, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.enums import DocumentStatus
from app.models.base import Base, TimestampMixin
from app.utils.validity import valid_until


class Document(Base, TimestampMixin):
    """Student-owned file; reusable across applications."""

    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"), index=True)
    document_type_id: Mapped[int] = mapped_column(ForeignKey("document_types.id"), index=True)
    storage_key: Mapped[str] = mapped_column(String(500))
    original_name: Mapped[str] = mapped_column(String(255))
    mime_type: Mapped[str] = mapped_column(String(100))
    size_bytes: Mapped[int] = mapped_column(BigInteger)
    fields: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    status: Mapped[DocumentStatus] = mapped_column(
        Enum(DocumentStatus, native_enum=False, length=20),
        default=DocumentStatus.UPLOADED,
        index=True,
    )
    reject_reason_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("reject_reasons.id"), nullable=True
    )
    comment: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    version: Mapped[int] = mapped_column(Integer, default=1)
    reviewed_by: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    document_type: Mapped["DocumentType"] = relationship(lazy="joined")
    reject_reason: Mapped[Optional["RejectReason"]] = relationship(lazy="joined")

    @property
    def document_type_name(self) -> str:
        return self.document_type.name

    @property
    def valid_until(self) -> Optional[date]:
        if self.status != DocumentStatus.ACCEPTED:
            return None
        return valid_until(
            self.document_type.validity_days,
            self.document_type.fields_schema,
            self.fields,
            self.reviewed_at,
        )
