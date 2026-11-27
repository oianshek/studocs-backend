from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.enums import CollectionStatus
from app.models.base import Base, TimestampMixin


class Collection(Base, TimestampMixin):
    __tablename__ = "collections"

    id: Mapped[int] = mapped_column(primary_key=True)
    template_id: Mapped[int] = mapped_column(ForeignKey("templates.id"), index=True)
    title: Mapped[str] = mapped_column(String(255))
    deadline: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[CollectionStatus] = mapped_column(
        Enum(CollectionStatus, native_enum=False, length=20),
        default=CollectionStatus.DRAFT,
        index=True,
    )
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"))

    template: Mapped["Template"] = relationship(lazy="joined")
    document_types: Mapped[list["CollectionDocumentType"]] = relationship(
        lazy="selectin", order_by="CollectionDocumentType.id"
    )


class CollectionDocumentType(Base):
    """Snapshot of the template's document list taken when the collection is created."""

    __tablename__ = "collection_document_types"
    __table_args__ = (UniqueConstraint("collection_id", "document_type_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    collection_id: Mapped[int] = mapped_column(
        ForeignKey("collections.id", ondelete="CASCADE")
    )
    document_type_id: Mapped[int] = mapped_column(ForeignKey("document_types.id"))
    is_required: Mapped[bool] = mapped_column(Boolean, default=True)

    document_type: Mapped["DocumentType"] = relationship(lazy="joined")


class CollectionAssignment(Base):
    __tablename__ = "collection_assignments"
    __table_args__ = (UniqueConstraint("collection_id", "student_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    collection_id: Mapped[int] = mapped_column(
        ForeignKey("collections.id", ondelete="CASCADE")
    )
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"), index=True)
