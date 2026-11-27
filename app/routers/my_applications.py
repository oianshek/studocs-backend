from typing import Optional

from fastapi import APIRouter, Depends, File, Form, UploadFile

from app.deps.auth import require_student
from app.deps.services import get_application_service, get_document_service
from app.models import User
from app.schemas.application_schema import ApplicationOut, AttachRequest, MyDocumentOut
from app.services.application_service import ApplicationService
from app.services.document_service import DocumentService
from app.services.mappers import application_out

router = APIRouter(prefix="/me", tags=["student"])


@router.get("/applications", response_model=list[ApplicationOut])
async def my_applications(
    user: User = Depends(require_student), service: ApplicationService = Depends(get_application_service)
):
    return [application_out(a) for a in await service.list_mine(user.student_id)]


@router.get("/applications/{application_id}", response_model=ApplicationOut)
async def my_application(
    application_id: int,
    user: User = Depends(require_student),
    service: ApplicationService = Depends(get_application_service),
):
    return application_out(await service.get_mine(application_id, user.student_id))


@router.post("/applications/{application_id}/items/{item_id}/upload", response_model=ApplicationOut)
async def upload_item(
    application_id: int,
    item_id: int,
    file: UploadFile = File(...),
    fields: Optional[str] = Form(default=None, description="JSON object with document fields"),
    user: User = Depends(require_student),
    service: ApplicationService = Depends(get_application_service),
):
    app = await service.upload(
        application_id, item_id, user.student_id, file.filename or "file", await file.read(), fields
    )
    return application_out(app)


@router.post("/applications/{application_id}/items/{item_id}/attach", response_model=ApplicationOut)
async def attach_item(
    application_id: int,
    item_id: int,
    body: AttachRequest,
    user: User = Depends(require_student),
    service: ApplicationService = Depends(get_application_service),
):
    return application_out(await service.attach(application_id, item_id, user.student_id, body.document_id))


@router.post("/applications/{application_id}/submit", response_model=ApplicationOut)
async def submit_application(
    application_id: int,
    user: User = Depends(require_student),
    service: ApplicationService = Depends(get_application_service),
):
    return application_out(await service.submit(application_id, user.student_id))


@router.post("/applications/{application_id}/restart", response_model=ApplicationOut)
async def restart_application(
    application_id: int,
    user: User = Depends(require_student),
    service: ApplicationService = Depends(get_application_service),
):
    return application_out(await service.restart(application_id, user.student_id))


@router.get("/documents", response_model=list[MyDocumentOut])
async def my_documents(
    user: User = Depends(require_student), service: DocumentService = Depends(get_document_service)
):
    return await service.list_mine(user.student_id)
