import json
from datetime import date, datetime, timezone
from typing import Any, Optional

from app.enums import ApplicationStatus, CollectionStatus, DocumentStatus
from app.exceptions import (
    BadRequestException,
    ConflictException,
    EntityNotFoundException,
    ValidationException,
)
from app.models import Application, ApplicationItem
from app.repositories import ApplicationRepository, DocumentRepository
from app.services.audit_service import AuditService
from app.services.document_service import DocumentService
from app.services.mappers import OPEN_APPLICATION_STATUSES


def all_required_accepted(app: Application) -> bool:
    required = {dt.document_type_id for dt in app.collection.document_types if dt.is_required}
    accepted = {
        i.document_type_id
        for i in app.items
        if i.document is not None and i.document.status == DocumentStatus.ACCEPTED
    }
    return required <= accepted


class ApplicationService:
    """Student-side operations on own applications."""

    def __init__(
        self,
        applications: ApplicationRepository,
        documents: DocumentRepository,
        document_service: DocumentService,
        audit: AuditService,
    ):
        self._apps = applications
        self._documents = documents
        self._doc_service = document_service
        self._audit = audit

    async def list_mine(self, student_id: int) -> list[Application]:
        apps = await self._apps.list_by_student(student_id)
        return [a for a in apps if a.collection.status != CollectionStatus.DRAFT]

    async def get_mine(self, application_id: int, student_id: int) -> Application:
        app = await self._apps.get_one(application_id)
        if app is None or app.student_id != student_id:
            raise EntityNotFoundException("Application", "id", application_id)
        return app

    @staticmethod
    def _ensure_editable(app: Application) -> None:
        if app.collection.status != CollectionStatus.OPEN:
            raise ConflictException("Collection is not open")
        if app.status not in OPEN_APPLICATION_STATUSES:
            raise ConflictException(f"Application cannot be edited in status {app.status.value}")

    @staticmethod
    def _get_item(app: Application, item_id: int) -> ApplicationItem:
        for item in app.items:
            if item.id == item_id:
                if item.document is not None and item.document.status == DocumentStatus.ACCEPTED:
                    raise ConflictException("Document is already accepted")
                return item
        raise EntityNotFoundException("ApplicationItem", "id", item_id)

    async def _touch(self, app: Application) -> None:
        if app.status == ApplicationStatus.NOT_STARTED:
            app.status = ApplicationStatus.DRAFT
        await self._apps.flush()

    async def upload(
        self,
        application_id: int,
        item_id: int,
        student_id: int,
        filename: str,
        content: bytes,
        fields_json: Optional[str],
    ) -> Application:
        app = await self.get_mine(application_id, student_id)
        self._ensure_editable(app)
        item = self._get_item(app, item_id)
        try:
            fields: dict[str, Any] = json.loads(fields_json) if fields_json else {}
            if not isinstance(fields, dict):
                raise ValueError
        except ValueError:
            raise ValidationException("fields must be a JSON object")

        doc = await self._doc_service.upload(student_id, item.document_type_id, filename, content, fields)
        item.document_id = doc.id
        await self._touch(app)
        await self._audit.log(None, "application.upload", "application", app.id, {"document_id": doc.id})
        return await self._apps.get_one(app.id)

    async def attach(self, application_id: int, item_id: int, student_id: int, document_id: int) -> Application:
        app = await self.get_mine(application_id, student_id)
        self._ensure_editable(app)
        item = self._get_item(app, item_id)
        doc = await self._documents.get_one(document_id)
        if (
            doc is None
            or doc.student_id != student_id
            or doc.document_type_id != item.document_type_id
            or doc.status != DocumentStatus.ACCEPTED
        ):
            raise BadRequestException("Only your own accepted document of the same type can be attached")
        if doc.valid_until is not None and doc.valid_until < date.today():
            raise BadRequestException("Document validity period has expired")
        item.document_id = doc.id
        await self._touch(app)
        return await self._apps.get_one(app.id)

    async def submit(self, application_id: int, student_id: int) -> Application:
        app = await self.get_mine(application_id, student_id)
        self._ensure_editable(app)
        required = {dt.document_type_id for dt in app.collection.document_types if dt.is_required}
        by_type = {i.document_type_id: i for i in app.items}
        for type_id in required:
            doc = by_type[type_id].document
            if doc is None:
                raise ValidationException(f"Required document missing: {by_type[type_id].document_type.name}")
            if doc.status == DocumentStatus.REJECTED:
                raise ValidationException(f"Document is rejected, upload a new one: {by_type[type_id].document_type.name}")
        app.submitted_at = datetime.now(timezone.utc)
        if all_required_accepted(app):
            app.status = ApplicationStatus.ACCEPTED
            app.accepted_at = app.submitted_at
        else:
            app.status = ApplicationStatus.SUBMITTED
        await self._apps.flush()
        await self._audit.log(None, "application.submit", "application", app.id)
        return await self._apps.get_one(app.id)

    async def restart(self, application_id: int, student_id: int) -> Application:
        """Student re-submits from scratch after the dean cancelled the application."""
        app = await self.get_mine(application_id, student_id)
        if app.status != ApplicationStatus.CANCELLED:
            raise ConflictException("Only cancelled applications can be restarted")
        if app.collection.status != CollectionStatus.OPEN:
            raise ConflictException("Collection is not open")
        for item in app.items:
            item.document_id = None
        app.status = ApplicationStatus.NOT_STARTED
        app.submitted_at = None
        app.accepted_at = None
        app.cancelled_at = None
        app.cancel_comment = None
        await self._apps.flush()
        return await self._apps.get_one(app.id)
