from typing import Optional

from sqlalchemy import Enum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.enums import AccountStatus, StudyStatus
from app.models.base import Base, TimestampMixin


class Student(Base, TimestampMixin):
    __tablename__ = "students"

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(255))
    iin: Mapped[str] = mapped_column(String(12), unique=True, index=True)
    group_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("groups.id"), nullable=True, index=True
    )
    email: Mapped[str] = mapped_column(String(255), index=True)
    phone: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    account_status: Mapped[AccountStatus] = mapped_column(
        Enum(AccountStatus, native_enum=False, length=20),
        default=AccountStatus.IMPORTED,
    )
    study_status: Mapped[StudyStatus] = mapped_column(
        Enum(StudyStatus, native_enum=False, length=20),
        default=StudyStatus.STUDYING,
        index=True,
    )

    group: Mapped[Optional["Group"]] = relationship(lazy="joined")
