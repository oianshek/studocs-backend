from fastapi import APIRouter, Depends, Response

from app.deps.auth import get_current_user, require_dean
from app.deps.services import get_document_service, get_review_service
from app.models import User
from app.schemas.application_schema import ApplicationOut, DocumentOut, RejectRequest
from app.services.document_service import DocumentService
from app.services.mappers import application_out
from app.services.review_service import ReviewService
from pydantic import BaseModel, ConfigDict, Field

router = APIRouter(tags=["review"])


class CancelRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    comment: str = Field(min_length=1, max_length=2000)


@router.get("/applications/{application_id}", response_model=ApplicationOut)
async def get_application(
    application_id: int,
    _: User = Depends(require_dean),
    service: ReviewService = Depends(get_review_service),
):
    return application_out(await service.get_application(application_id))


@router.post("/applications/{application_id}/cancel", response_model=ApplicationOut)
async def cancel_application(
    application_id: int,
    body: CancelRequest,
    user: User = Depends(require_dean),
    service: ReviewService = Depends(get_review_service),
):
    return application_out(await service.cancel_application(application_id, body.comment, user))


@router.post("/documents/{document_id}/accept", response_model=DocumentOut)
async def accept_document(
    document_id: int,
    user: User = Depends(require_dean),
    service: ReviewService = Depends(get_review_service),
):
    return await service.accept_document(document_id, user)


@router.post("/documents/{document_id}/reject", response_model=DocumentOut)
async def reject_document(
    document_id: int,
    body: RejectRequest,
    user: User = Depends(require_dean),
    service: ReviewService = Depends(get_review_service),
):
    return await service.reject_document(document_id, body.reason_id, body.comment, user)


@router.get("/documents/{document_id}/file")
async def download_document(
    document_id: int,
    user: User = Depends(get_current_user),
    service: DocumentService = Depends(get_document_service),
):
    doc, content = await service.download(document_id, user)
    return Response(
        content,
        media_type=doc.mime_type,
        headers={"Content-Disposition": f'inline; filename="document_{doc.id}"'},
    )
