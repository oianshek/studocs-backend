from typing import Optional

from fastapi import APIRouter, Depends, Response

from app.deps.auth import require_dean
from app.deps.services import get_collection_service, get_export_service, get_review_service
from app.enums import ApplicationStatus, CollectionStatus
from app.models import User
from app.schemas.application_schema import ApplicationOut
from app.schemas.collection_schema import AddStudentsRequest, CollectionCreate, CollectionOut
from app.services.collection_service import CollectionService
from app.services.export_service import ExportService
from app.services.mappers import application_out
from app.services.review_service import ReviewService
from app.utils.excel import XLSX_MIME, attachment_headers

router = APIRouter(prefix="/collections", tags=["collections"], dependencies=[Depends(require_dean)])


@router.post("", response_model=CollectionOut, status_code=201)
async def create_collection(
    body: CollectionCreate,
    user: User = Depends(require_dean),
    service: CollectionService = Depends(get_collection_service),
):
    return await service.create(body, user.id)


@router.get("", response_model=list[CollectionOut])
async def list_collections(
    status: Optional[CollectionStatus] = None,
    service: CollectionService = Depends(get_collection_service),
):
    return await service.list(status)


@router.get("/{collection_id}", response_model=CollectionOut)
async def get_collection(collection_id: int, service: CollectionService = Depends(get_collection_service)):
    return await service.get(collection_id)


@router.post("/{collection_id}/open", response_model=CollectionOut)
async def open_collection(
    collection_id: int,
    user: User = Depends(require_dean),
    service: CollectionService = Depends(get_collection_service),
):
    return await service.open(collection_id, user.id)


@router.post("/{collection_id}/close", response_model=CollectionOut)
async def close_collection(
    collection_id: int,
    user: User = Depends(require_dean),
    service: CollectionService = Depends(get_collection_service),
):
    return await service.close(collection_id, user.id)


@router.post("/{collection_id}/students", response_model=CollectionOut)
async def add_students(
    collection_id: int,
    body: AddStudentsRequest,
    user: User = Depends(require_dean),
    service: CollectionService = Depends(get_collection_service),
):
    return await service.add_students(collection_id, body, user.id)


@router.get("/{collection_id}/applications", response_model=list[ApplicationOut])
async def collection_applications(
    collection_id: int,
    status: Optional[ApplicationStatus] = None,
    service: ReviewService = Depends(get_review_service),
):
    return [application_out(a) for a in await service.list_for_collection(collection_id, status)]


@router.get("/{collection_id}/export.xlsx")
async def export_xlsx(
    collection_id: int,
    user: User = Depends(require_dean),
    service: ExportService = Depends(get_export_service),
):
    content, filename = await service.collection_xlsx(collection_id, user.id)
    return Response(content, media_type=XLSX_MIME, headers=attachment_headers(filename))


@router.get("/{collection_id}/export.zip")
async def export_zip(
    collection_id: int,
    user: User = Depends(require_dean),
    service: ExportService = Depends(get_export_service),
):
    content, filename = await service.collection_zip(collection_id, user.id)
    return Response(content, media_type="application/zip", headers=attachment_headers(filename))
