from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, Enum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.enums import UserRole
from app.models.base import Base, TimestampMixin


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[UserRole] = mapped_column(Enum(UserRole, native_enum=False, length=20))
    student_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("students.id"), unique=True, nullable=True
    )
    consent_given_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    student: Mapped[Optional["Student"]] = relationship(lazy="joined")

    @property
    def full_name(self) -> Optional[str]:
        return self.student.full_name if self.student else None

    @property
    def group_name(self) -> Optional[str]:
        if self.student is None or self.student.group is None:
            return None
        return self.student.group.name
