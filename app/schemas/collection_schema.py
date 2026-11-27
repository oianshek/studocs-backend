from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from app.enums import CollectionStatus
from app.schemas.common_schema import ORMModel


class CollectionCreate(BaseModel):
    template_id: int
    title: str
    deadline: datetime
    student_ids: list[int] = []
    group_ids: list[int] = []
    publish: bool = True


class AddStudentsRequest(BaseModel):
    student_ids: list[int] = []
    group_ids: list[int] = []


class CollectionDocTypeOut(BaseModel):
    document_type_id: int
    name: str
    is_required: bool


class CollectionOut(BaseModel):
    id: int
    template_id: int
    template_name: str
    instruction: Optional[str] = None
    group_names: list[str]
    review_count: int
    title: str
    deadline: datetime
    status: CollectionStatus
    document_types: list[CollectionDocTypeOut]
    assigned_count: int
    counts: dict[str, int]
    created_at: datetime
