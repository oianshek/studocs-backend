from typing import Any, Optional

from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin
from app.models.status_category import StatusCategory


class DocumentType(Base, TimestampMixin):
    __tablename__ = "document_types"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), unique=True)
    allowed_formats: Mapped[list[str]] = mapped_column(
        JSONB, default=lambda: ["pdf", "jpg", "jpeg", "png"]
    )
    max_size_mb: Mapped[int] = mapped_column(Integer, default=10)
    fields_schema: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    validity_days: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    status_category_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("status_categories.id"), nullable=True
    )

    status_category: Mapped[Optional["StatusCategory"]] = relationship(lazy="joined")
