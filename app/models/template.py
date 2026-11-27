from typing import Optional

from sqlalchemy import Boolean, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin


class Template(Base, TimestampMixin):
    __tablename__ = "templates"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), unique=True)
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"), index=True)
    instruction: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    category: Mapped["Category"] = relationship(lazy="joined")
    items: Mapped[list["TemplateDocumentType"]] = relationship(
        lazy="selectin", order_by="TemplateDocumentType.id", cascade="all, delete-orphan"
    )


class TemplateDocumentType(Base):
    __tablename__ = "template_document_types"
    __table_args__ = (UniqueConstraint("template_id", "document_type_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    template_id: Mapped[int] = mapped_column(ForeignKey("templates.id", ondelete="CASCADE"))
    document_type_id: Mapped[int] = mapped_column(ForeignKey("document_types.id"))
    is_required: Mapped[bool] = mapped_column(Boolean, default=True)

    document_type: Mapped["DocumentType"] = relationship(lazy="joined")
