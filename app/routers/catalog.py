from fastapi import APIRouter, Depends

from app.deps.auth import require_dean
from app.deps.services import get_catalog_service
from app.schemas.catalog_schema import (
    CategoryCreate,
    CategoryOut,
    DocumentTypeCreate,
    DocumentTypeOut,
    DocumentTypeUpdate,
    RejectReasonCreate,
    RejectReasonOut,
    StatusCategoryCreate,
    StatusCategoryOut,
    TemplateCreate,
    TemplateOut,
    TemplateUpdate,
)
from app.services.catalog_service import CatalogService

router = APIRouter(prefix="/catalog", tags=["catalog"], dependencies=[Depends(require_dean)])


@router.get("/categories", response_model=list[CategoryOut])
async def list_categories(s: CatalogService = Depends(get_catalog_service)):
    return await s.list_categories()


@router.post("/categories", response_model=CategoryOut, status_code=201)
async def create_category(body: CategoryCreate, s: CatalogService = Depends(get_catalog_service)):
    return await s.create_category(body)


@router.get("/status-categories", response_model=list[StatusCategoryOut])
async def list_status_categories(s: CatalogService = Depends(get_catalog_service)):
    return await s.list_status_categories()


@router.post("/status-categories", response_model=StatusCategoryOut, status_code=201)
async def create_status_category(
    body: StatusCategoryCreate, s: CatalogService = Depends(get_catalog_service)
):
    return await s.create_status_category(body)


@router.get("/reject-reasons", response_model=list[RejectReasonOut])
async def list_reject_reasons(s: CatalogService = Depends(get_catalog_service)):
    return await s.list_reject_reasons()


@router.post("/reject-reasons", response_model=RejectReasonOut, status_code=201)
async def create_reject_reason(body: RejectReasonCreate, s: CatalogService = Depends(get_catalog_service)):
    return await s.create_reject_reason(body)


@router.get("/document-types", response_model=list[DocumentTypeOut])
async def list_document_types(s: CatalogService = Depends(get_catalog_service)):
    return await s.list_document_types()


@router.post("/document-types", response_model=DocumentTypeOut, status_code=201)
async def create_document_type(body: DocumentTypeCreate, s: CatalogService = Depends(get_catalog_service)):
    return await s.create_document_type(body)


@router.patch("/document-types/{type_id}", response_model=DocumentTypeOut)
async def update_document_type(
    type_id: int, body: DocumentTypeUpdate, s: CatalogService = Depends(get_catalog_service)
):
    return await s.update_document_type(type_id, body)


@router.get("/templates", response_model=list[TemplateOut])
async def list_templates(s: CatalogService = Depends(get_catalog_service)):
    return await s.list_templates()


@router.get("/templates/{template_id}", response_model=TemplateOut)
async def get_template(template_id: int, s: CatalogService = Depends(get_catalog_service)):
    return await s.get_template(template_id)


@router.post("/templates", response_model=TemplateOut, status_code=201)
async def create_template(body: TemplateCreate, s: CatalogService = Depends(get_catalog_service)):
    return await s.create_template(body)


@router.patch("/templates/{template_id}", response_model=TemplateOut)
async def update_template(
    template_id: int, body: TemplateUpdate, s: CatalogService = Depends(get_catalog_service)
):
    return await s.update_template(template_id, body)
