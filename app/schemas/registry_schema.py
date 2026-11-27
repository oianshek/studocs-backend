from datetime import date
from typing import Optional

from pydantic import BaseModel

from app.enums import StudentStatusState
from app.schemas.catalog_schema import StatusCategoryOut
from app.schemas.common_schema import ORMModel
from app.schemas.student_schema import StudentBrief


class StudentStatusOut(ORMModel):
    id: int
    student: StudentBrief
    status_category: StatusCategoryOut
    document_id: int
    document_name: str
    valid_from: date
    valid_until: Optional[date] = None
    state: StudentStatusState


class RegistryTile(BaseModel):
    status_category: StatusCategoryOut
    confirmed_count: int
    expiring_count: int
