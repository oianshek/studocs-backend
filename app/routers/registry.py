from typing import Optional

from fastapi import APIRouter, Depends, Response

from app.deps.auth import require_dean
from app.deps.services import get_registry_service
from app.enums import StudentStatusState
from app.models import User
from app.schemas.registry_schema import RegistryTile, StudentStatusOut
from app.services.registry_service import RegistryService
from app.utils.excel import XLSX_MIME, attachment_headers

router = APIRouter(prefix="/registry", tags=["registry"], dependencies=[Depends(require_dean)])


class _Filters:
    def __init__(
        self,
        status_category_id: Optional[int] = None,
        state: Optional[StudentStatusState] = None,
        faculty: Optional[str] = None,
        course: Optional[int] = None,
        group_id: Optional[int] = None,
        expiring_within_days: Optional[int] = None,
    ):
        self.values = dict(
            status_category_id=status_category_id,
            state=state,
            faculty=faculty,
            course=course,
            group_id=group_id,
            expiring_within_days=expiring_within_days,
        )


@router.get("/tiles", response_model=list[RegistryTile])
async def tiles(service: RegistryService = Depends(get_registry_service)):
    return await service.tiles()


@router.get("", response_model=list[StudentStatusOut])
async def list_registry(
    filters: _Filters = Depends(), service: RegistryService = Depends(get_registry_service)
):
    return await service.list(**filters.values)


@router.get("/export.xlsx")
async def export_registry(
    filters: _Filters = Depends(),
    user: User = Depends(require_dean),
    service: RegistryService = Depends(get_registry_service),
):
    content, filename = await service.export_xlsx(user.id, **filters.values)
    return Response(content, media_type=XLSX_MIME, headers=attachment_headers(filename))
