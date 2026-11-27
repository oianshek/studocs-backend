from typing import Optional

from fastapi import APIRouter, Depends, File, Response, UploadFile

from app.deps.auth import require_dean
from app.deps.services import get_invite_service, get_student_service
from app.enums import AccountStatus, StudyStatus
from app.models import User
from app.schemas.student_schema import (
    GroupCreate,
    GroupListOut,
    GroupOut,
    ImportPreview,
    ImportResult,
    InviteRequest,
    InviteResult,
    StudentOut,
)
from app.services.invite_service import InviteService
from app.services.student_service import StudentService
from app.utils.excel import XLSX_MIME, attachment_headers

router = APIRouter(tags=["students"], dependencies=[Depends(require_dean)])


@router.get("/groups", response_model=list[GroupListOut])
async def list_groups(service: StudentService = Depends(get_student_service)):
    return await service.list_groups()


@router.post("/groups", response_model=GroupOut, status_code=201)
async def create_group(body: GroupCreate, service: StudentService = Depends(get_student_service)):
    return await service.create_group(body)


@router.get("/students", response_model=list[StudentOut])
async def list_students(
    group_id: Optional[int] = None,
    account_status: Optional[AccountStatus] = None,
    study_status: Optional[StudyStatus] = None,
    search: Optional[str] = None,
    offset: int = 0,
    limit: int = 500,
    service: StudentService = Depends(get_student_service),
):
    return await service.list_students(
        group_id=group_id,
        account_status=account_status,
        study_status=study_status,
        search=search,
        offset=offset,
        limit=limit,
    )


# Declared before "/students/{student_id}" so the path is not parsed as an id.
@router.get("/students/export.xlsx")
async def export_students(
    group_id: Optional[int] = None,
    account_status: Optional[AccountStatus] = None,
    study_status: Optional[StudyStatus] = None,
    search: Optional[str] = None,
    user: User = Depends(require_dean),
    service: StudentService = Depends(get_student_service),
):
    content, filename = await service.export_xlsx(
        user.id,
        group_id=group_id,
        account_status=account_status,
        study_status=study_status,
        search=search,
    )
    return Response(content, media_type=XLSX_MIME, headers=attachment_headers(filename))


@router.get("/students/{student_id}", response_model=StudentOut)
async def get_student(student_id: int, service: StudentService = Depends(get_student_service)):
    return await service.get_student(student_id)


@router.post("/students/import/preview", response_model=ImportPreview)
async def import_preview(
    file: UploadFile = File(...), service: StudentService = Depends(get_student_service)
):
    return await service.import_preview(await file.read())


@router.post("/students/import", response_model=ImportResult)
async def import_students(
    file: UploadFile = File(...), service: StudentService = Depends(get_student_service)
):
    return await service.import_commit(await file.read())


@router.post("/students/invite", response_model=InviteResult)
async def invite_students(
    body: InviteRequest,
    user: User = Depends(require_dean),
    service: InviteService = Depends(get_invite_service),
):
    return await service.invite(body, user.id)
