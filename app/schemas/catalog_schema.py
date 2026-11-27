from typing import Any, Optional

from pydantic import BaseModel, Field

from app.schemas.common_schema import ORMModel


class CategoryCreate(BaseModel):
    name: str
    subtype: Optional[str] = None


class CategoryOut(ORMModel):
    id: int
    name: str
    subtype: Optional[str] = None


class StatusCategoryCreate(BaseModel):
    code: str
    name: str


class StatusCategoryOut(ORMModel):
    id: int
    code: str
    name: str


class RejectReasonCreate(BaseModel):
    text: str


class RejectReasonOut(ORMModel):
    id: int
    text: str


class DocumentTypeCreate(BaseModel):
    name: str
    allowed_formats: list[str] = Field(default_factory=lambda: ["pdf", "jpg", "jpeg", "png"])
    max_size_mb: int = 10
    fields_schema: dict[str, Any] = Field(default_factory=dict)
    validity_days: Optional[int] = None
    status_category_id: Optional[int] = None


class DocumentTypeUpdate(BaseModel):
    name: Optional[str] = None
    allowed_formats: Optional[list[str]] = None
    max_size_mb: Optional[int] = None
    fields_schema: Optional[dict[str, Any]] = None
    validity_days: Optional[int] = None
    status_category_id: Optional[int] = None


class DocumentTypeOut(ORMModel):
    id: int
    name: str
    allowed_formats: list[str]
    max_size_mb: int
    fields_schema: dict[str, Any]
    validity_days: Optional[int] = None
    status_category: Optional[StatusCategoryOut] = None


class TemplateItemIn(BaseModel):
    document_type_id: int
    is_required: bool = True


class TemplateCreate(BaseModel):
    name: str
    category_id: int
    instruction: Optional[str] = None
    items: list[TemplateItemIn]


class TemplateUpdate(BaseModel):
    name: Optional[str] = None
    category_id: Optional[int] = None
    instruction: Optional[str] = None
    items: Optional[list[TemplateItemIn]] = None


class TemplateItemOut(ORMModel):
    document_type: DocumentTypeOut
    is_required: bool


class TemplateOut(ORMModel):
    id: int
    name: str
    category: CategoryOut
    instruction: Optional[str] = None
    items: list[TemplateItemOut]
