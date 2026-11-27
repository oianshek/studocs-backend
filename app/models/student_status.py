from datetime import date
from typing import Optional

from sqlalchemy import Date, Enum, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.enums import StudentStatusState
from app.models.base import Base, TimestampMixin


class StudentStatus(Base, TimestampMixin):
    """Registry entry created from an accepted status-bearing document."""

    __tablename__ = "student_statuses"

    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"), index=True)
    status_category_id: Mapped[int] = mapped_column(
        ForeignKey("status_categories.id"), index=True
    )
    document_id: Mapped[int] = mapped_column(ForeignKey("documents.id"))
    valid_from: Mapped[date] = mapped_column(Date)
    valid_until: Mapped[Optional[date]] = mapped_column(Date, nullable=True, index=True)
    state: Mapped[StudentStatusState] = mapped_column(
        Enum(StudentStatusState, native_enum=False, length=20),
        default=StudentStatusState.CONFIRMED,
        index=True,
    )

    student: Mapped["Student"] = relationship(lazy="joined")
    status_category: Mapped["StatusCategory"] = relationship(lazy="joined")
    document: Mapped["Document"] = relationship(lazy="joined")

    @property
    def document_name(self) -> str:
        return self.document.original_name
