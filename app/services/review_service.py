from datetime import date, datetime, timezone
from typing import Optional

from app.enums import ApplicationStatus, DocumentStatus, StudentStatusState
from app.exceptions import ConflictException, EntityNotFoundException
from app.models import Application, Document, StudentStatus, User
from app.repositories import (
    ApplicationRepository,
    DocumentRepository,
    RejectReasonRepository,
    StudentStatusRepository,
)
from app.services.application_service import all_required_accepted
from app.services.audit_service import AuditService
from app.services.notification_service import NotificationService


class ReviewService:
    """Dean-side review of documents and applications."""

    def __init__(
        self,
        applications: ApplicationRepository,
        documents: DocumentRepository,
        reject_reasons: RejectReasonRepository,
        student_statuses: StudentStatusRepository,
        notifications: NotificationService,
        audit: AuditService,
    ):
        self._apps = applications
        self._documents = documents
        self._reasons = reject_reasons
        self._statuses = student_statuses
        self._notifications = notifications
        self._audit = audit

    async def list_for_collection(
        self, collection_id: int, status: Optional[ApplicationStatus] = None
    ) -> list[Application]:
        return await self._apps.list_by_collection(collection_id, status)

    async def get_application(self, application_id: int) -> Application:
        app = await self._apps.get_one(application_id)
        if app is None:
            raise EntityNotFoundException("Application", "id", application_id)
        return app

    async def _pending_document(self, document_id: int) -> tuple[Document, list[Application]]:
        doc = await self._documents.get_one(document_id)
        if doc is None:
            raise EntityNotFoundException("Document", "id", document_id)
        if doc.status != DocumentStatus.UPLOADED:
            raise ConflictException(f"Document already {doc.status.value}")
        # An application can already be accepted (all required docs done) while an optional
        # document is still waiting, so ACCEPTED applications stay reviewable too.
        reviewable = [
            a for a in await self._apps.find_by_document(document_id)
            if a.status in (ApplicationStatus.SUBMITTED, ApplicationStatus.ACCEPTED)
        ]
        if not reviewable:
            raise ConflictException("Document is not in a submitted application")
        return doc, reviewable

    async def _register_status(self, doc: Document) -> None:
        category_id = doc.document_type.status_category_id
        if category_id is None:
            return
        today = date.today()
        valid_until = doc.valid_until
        entry = await self._statuses.find_for_student_category(doc.student_id, category_id)
        if entry is None:
            await self._statuses.add(
                StudentStatus(
                    student_id=doc.student_id,
                    status_category_id=category_id,
                    document_id=doc.id,
                    valid_from=today,
                    valid_until=valid_until,
                    state=StudentStatusState.CONFIRMED,
                )
            )
        else:
            entry.document_id = doc.id
            entry.valid_from = today
            entry.valid_until = valid_until
            entry.state = StudentStatusState.CONFIRMED

    async def accept_document(self, document_id: int, actor: User) -> Document:
        doc, submitted = await self._pending_document(document_id)
        doc.status = DocumentStatus.ACCEPTED
        doc.reject_reason_id = None
        doc.comment = None
        doc.reviewed_by = actor.id
        doc.reviewed_at = datetime.now(timezone.utc)
        await self._documents.flush()
        await self._register_status(doc)
        await self._audit.log(actor.id, "document.accept", "document", doc.id)

        for app in submitted:
            app = await self._apps.get_one(app.id)
            if app.status == ApplicationStatus.SUBMITTED and all_required_accepted(app):
                app.status = ApplicationStatus.ACCEPTED
                app.accepted_at = datetime.now(timezone.utc)
                await self._notifications.enqueue(
                    app.student, f"Заявка «{app.collection.title}» принята."
                )
        await self._apps.flush()
        return await self._documents.get_one(doc.id)

    async def reject_document(
        self, document_id: int, reason_id: int, comment: Optional[str], actor: User
    ) -> Document:
        doc, submitted = await self._pending_document(document_id)
        reason = await self._reasons.get_one(reason_id)
        if reason is None:
            raise EntityNotFoundException("RejectReason", "id", reason_id)
        doc.status = DocumentStatus.REJECTED
        doc.reject_reason_id = reason.id
        doc.comment = comment
        doc.reviewed_by = actor.id
        doc.reviewed_at = datetime.now(timezone.utc)
        await self._documents.flush()
        await self._audit.log(actor.id, "document.reject", "document", doc.id, {"reason": reason.text})

        for app in submitted:
            if app.status != ApplicationStatus.SUBMITTED:
                continue  # rejecting an optional document must not reopen an accepted application
            app.status = ApplicationStatus.REVISION
            text = (
                f"Документ «{doc.document_type.name}» по заявке «{app.collection.title}» отклонён: "
                f"{reason.text}."
            )
            if comment:
                text += f" Комментарий: {comment}."
            await self._notifications.enqueue(app.student, text + " Загрузите новый документ.")
        await self._apps.flush()
        return await self._documents.get_one(doc.id)

    async def cancel_application(self, application_id: int, comment: str, actor: User) -> Application:
        app = await self.get_application(application_id)
        if app.status == ApplicationStatus.CANCELLED:
            raise ConflictException("Application already cancelled")
        app.status = ApplicationStatus.CANCELLED
        app.cancelled_at = datetime.now(timezone.utc)
        app.cancel_comment = comment
        app.accepted_at = None
        await self._apps.flush()
        await self._audit.log(actor.id, "application.cancel", "application", app.id)
        text = f"Заявка «{app.collection.title}» отменена деканатом: подана неправильно. Подайте её заново."
        text += f" Комментарий: {comment}"
        await self._notifications.enqueue(app.student, text)
        return await self._apps.get_one(app.id)
