from typing import Optional

from pydantic import BaseModel

from app.enums import AccountStatus, StudyStatus
from app.schemas.common_schema import ORMModel


class GroupCreate(BaseModel):
    name: str
    course: int
    faculty: str


class GroupOut(ORMModel):
    id: int
    name: str
    course: int
    faculty: str


class GroupListOut(GroupOut):
    students_count: int = 0


class StudentOut(ORMModel):
    id: int
    full_name: str
    iin: str
    email: str
    phone: Optional[str] = None
    group: Optional[GroupOut] = None
    account_status: AccountStatus
    study_status: StudyStatus


class StudentBrief(ORMModel):
    id: int
    full_name: str
    iin: str
    group: Optional[GroupOut] = None


class ImportRowOut(BaseModel):
    row: int
    full_name: str
    iin: str
    group: str
    course: Optional[int] = None
    faculty: Optional[str] = None
    email: str
    phone: str
    errors: list[str]


class ImportPreview(BaseModel):
    rows: list[ImportRowOut]
    valid_count: int
    error_count: int


class ImportResult(BaseModel):
    created: int
    updated: int
    archived: int


class InviteRequest(BaseModel):
    student_ids: Optional[list[int]] = None
    group_id: Optional[int] = None
    all_inactive: bool = False


class InviteResult(BaseModel):
    invited: int
