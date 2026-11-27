from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.enums import UserRole
from app.schemas.common_schema import ORMModel


class LoginRequest(BaseModel):
    email: str
    password: str


class CurrentUser(ORMModel):
    id: int
    email: str
    role: UserRole
    student_id: Optional[int] = None
    full_name: Optional[str] = None
    group_name: Optional[str] = None
    consent_given_at: Optional[datetime] = None


class InviteInfo(BaseModel):
    email: str
    full_name: str


class AcceptInviteRequest(BaseModel):
    token: str
    password: str = Field(min_length=8)
    consent: bool
