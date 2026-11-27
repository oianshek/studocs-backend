from typing import Optional

from app.exceptions import ConflictException, EntityNotFoundException
from app.models import (
    Category,
    DocumentType,
    RejectReason,
    StatusCategory,
    Template,
    TemplateDocumentType,
)
from app.repositories import (
    CategoryRepository,
    DocumentTypeRepository,
    RejectReasonRepository,
    StatusCategoryRepository,
    TemplateRepository,
)
from app.schemas.catalog_schema import (
    CategoryCreate,
    DocumentTypeCreate,
    DocumentTypeUpdate,
    RejectReasonCreate,
    StatusCategoryCreate,
    TemplateCreate,
    TemplateItemIn,
    TemplateUpdate,
)


class CatalogService:
    def __init__(
        self,
        categories: CategoryRepository,
        status_categories: StatusCategoryRepository,
        reject_reasons: RejectReasonRepository,
        document_types: DocumentTypeRepository,
        templates: TemplateRepository,
    ):
        self._categories = categories
        self._status_categories = status_categories
        self._reject_reasons = reject_reasons
        self._document_types = document_types
        self._templates = templates

    # --- categories ---
    async def list_categories(self) -> list[Category]:
        return await self._categories.list_all()

    async def create_category(self, data: CategoryCreate) -> Category:
        if await self._categories.get_by_name_subtype(data.name, data.subtype):
            raise ConflictException("Category already exists")
        return await self._categories.add(Category(**data.model_dump()))

    # --- status categories ---
    async def list_status_categories(self) -> list[StatusCategory]:
        return await self._status_categories.list_all()

    async def create_status_category(self, data: StatusCategoryCreate) -> StatusCategory:
        if await self._status_categories.get_by_code(data.code):
            raise ConflictException("Status category already exists")
        return await self._status_categories.add(StatusCategory(**data.model_dump()))

    # --- reject reasons ---
    async def list_reject_reasons(self) -> list[RejectReason]:
        return await self._reject_reasons.list_all()

    async def create_reject_reason(self, data: RejectReasonCreate) -> RejectReason:
        return await self._reject_reasons.add(RejectReason(text=data.text))

    # --- document types ---
    async def list_document_types(self) -> list[DocumentType]:
        return await self._document_types.list_all()

    async def _check_status_category(self, status_category_id: Optional[int]) -> None:
        if status_category_id is not None and not await self._status_categories.get_one(status_category_id):
            raise EntityNotFoundException("StatusCategory", "id", status_category_id)

    async def create_document_type(self, data: DocumentTypeCreate) -> DocumentType:
        if await self._document_types.get_by_name(data.name):
            raise ConflictException("Document type already exists")
        await self._check_status_category(data.status_category_id)
        entity = await self._document_types.add(DocumentType(**data.model_dump()))
        return await self._document_types.get_one(entity.id)

    async def update_document_type(self, type_id: int, data: DocumentTypeUpdate) -> DocumentType:
        entity = await self._document_types.get_one(type_id)
        if entity is None:
            raise EntityNotFoundException("DocumentType", "id", type_id)
        changes = data.model_dump(exclude_unset=True)
        await self._check_status_category(changes.get("status_category_id"))
        for key, value in changes.items():
            setattr(entity, key, value)
        await self._document_types.flush()
        return await self._document_types.get_one(type_id)

    # --- templates ---
    async def list_templates(self) -> list[Template]:
        return await self._templates.list_all()

    async def get_template(self, template_id: int) -> Template:
        template = await self._templates.get_one(template_id)
        if template is None:
            raise EntityNotFoundException("Template", "id", template_id)
        return template

    async def _build_items(self, items: list[TemplateItemIn]) -> list[TemplateDocumentType]:
        found = {dt.id for dt in await self._document_types.get_many([i.document_type_id for i in items])}
        for item in items:
            if item.document_type_id not in found:
                raise EntityNotFoundException("DocumentType", "id", item.document_type_id)
        return [
            TemplateDocumentType(document_type_id=i.document_type_id, is_required=i.is_required)
            for i in items
        ]

    async def create_template(self, data: TemplateCreate) -> Template:
        if await self._templates.get_by_name(data.name):
            raise ConflictException("Template already exists")
        if not await self._categories.get_one(data.category_id):
            raise EntityNotFoundException("Category", "id", data.category_id)
        template = Template(
            name=data.name,
            category_id=data.category_id,
            instruction=data.instruction,
            items=await self._build_items(data.items),
        )
        await self._templates.add(template)
        return await self._templates.get_one(template.id)

    async def update_template(self, template_id: int, data: TemplateUpdate) -> Template:
        template = await self.get_template(template_id)
        changes = data.model_dump(exclude_unset=True, exclude={"items"})
        if "category_id" in changes and not await self._categories.get_one(changes["category_id"]):
            raise EntityNotFoundException("Category", "id", changes["category_id"])
        for key, value in changes.items():
            setattr(template, key, value)
        if data.items is not None:
            template.items = await self._build_items(data.items)
        await self._templates.flush()
        return await self._templates.get_one(template_id)
