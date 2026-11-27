from typing import Optional

from app.enums import ApplicationStatus, CollectionStatus
from app.core.settings import settings
from app.exceptions import (
    BadRequestException,
    ConflictException,
    EntityNotFoundException,
)
from app.models import (
    Application,
    ApplicationItem,
    Collection,
    CollectionAssignment,
    CollectionDocumentType,
    Student,
)
from app.repositories import (
    ApplicationRepository,
    CollectionRepository,
    StudentRepository,
    TemplateRepository,
)
from app.schemas.collection_schema import AddStudentsRequest, CollectionCreate, CollectionOut
from app.services.audit_service import AuditService
from app.services.mappers import collection_out
from app.services.notification_service import NotificationService


class CollectionService:
    def __init__(
        self,
        collections: CollectionRepository,
        templates: TemplateRepository,
        students: StudentRepository,
        applications: ApplicationRepository,
        notifications: NotificationService,
        audit: AuditService,
    ):
        self._collections = collections
        self._templates = templates
        self._students = students
        self._apps = applications
        self._notifications = notifications
        self._audit = audit

    async def _out(self, collection: Collection) -> CollectionOut:
        assigned = await self._collections.assigned_student_ids(collection.id)
        counts = await self._apps.status_counts(collection.id)
        group_names = await self._collections.assigned_group_names(collection.id)
        review_count = await self._apps.review_count(collection.id)
        return collection_out(collection, len(assigned), counts, group_names, review_count)

    async def _get(self, collection_id: int) -> Collection:
        collection = await self._collections.get_one(collection_id)
        if collection is None:
            raise EntityNotFoundException("Collection", "id", collection_id)
        return collection

    async def get(self, collection_id: int) -> CollectionOut:
        return await self._out(await self._get(collection_id))

    async def list(self, status: Optional[CollectionStatus] = None) -> list[CollectionOut]:
        return [await self._out(c) for c in await self._collections.list_filtered(status)]

    async def create(self, req: CollectionCreate, actor_id: int) -> CollectionOut:
        template = await self._templates.get_one(req.template_id)
        if template is None:
            raise EntityNotFoundException("Template", "id", req.template_id)

        student_ids = set(req.student_ids)
        student_ids |= {s.id for s in await self._students.list_by_groups(req.group_ids)}
        if not student_ids:
            raise BadRequestException("No students assigned")
        found = {s.id for s in await self._students.get_many(sorted(student_ids))}
        if found != student_ids:
            raise EntityNotFoundException("Student", "id", sorted(student_ids - found))

        collection = await self._collections.add(
            Collection(
                template_id=template.id,
                title=req.title,
                deadline=req.deadline,
                status=CollectionStatus.DRAFT,
                created_by=actor_id,
                document_types=[
                    CollectionDocumentType(
                        document_type_id=i.document_type_id, is_required=i.is_required
                    )
                    for i in template.items
                ],
            )
        )
        await self._collections.add_many(
            [CollectionAssignment(collection_id=collection.id, student_id=sid) for sid in sorted(student_ids)]
        )
        await self._audit.log(actor_id, "collection.create", "collection", collection.id)
        if req.publish:
            return await self.open(collection.id, actor_id)
        return await self._out(await self._collections.get_one(collection.id))

    async def _issue_application(self, collection: Collection, student: Student) -> None:
        application = await self._apps.add(
            Application(
                collection_id=collection.id,
                student_id=student.id,
                status=ApplicationStatus.NOT_STARTED,
            )
        )
        await self._apps.add_many(
            [
                ApplicationItem(application_id=application.id, document_type_id=dt.document_type_id)
                for dt in collection.document_types
            ]
        )
        await self._notifications.enqueue(
            student,
            f"Открыт сбор документов «{collection.title}». "
            f"Срок: {collection.deadline:%d.%m.%Y %H:%M}. "
            f"Заполнить: {settings.FRONTEND_URL}/applications/{application.id}",
        )

    async def open(self, collection_id: int, actor_id: int) -> CollectionOut:
        collection = await self._get(collection_id)
        if collection.status != CollectionStatus.DRAFT:
            raise ConflictException("Only draft collections can be opened")
        collection.status = CollectionStatus.OPEN
        student_ids = await self._collections.assigned_student_ids(collection_id)
        students = await self._students.get_many(student_ids)
        for student in students:
            await self._issue_application(collection, student)
        await self._collections.flush()
        await self._audit.log(actor_id, "collection.open", "collection", collection.id)
        return await self._out(await self._collections.get_one(collection_id))

    async def close(self, collection_id: int, actor_id: int) -> CollectionOut:
        collection = await self._get(collection_id)
        if collection.status != CollectionStatus.OPEN:
            raise ConflictException("Only open collections can be closed")
        collection.status = CollectionStatus.CLOSED
        await self._collections.flush()
        await self._audit.log(actor_id, "collection.close", "collection", collection.id)
        return await self._out(await self._collections.get_one(collection_id))

    async def add_students(
        self, collection_id: int, req: AddStudentsRequest, actor_id: int
    ) -> CollectionOut:
        collection = await self._get(collection_id)
        if collection.status != CollectionStatus.OPEN:
            raise ConflictException("Students can be added only to an open collection")

        ids = set(req.student_ids)
        ids |= {s.id for s in await self._students.list_by_groups(req.group_ids)}
        if not ids:
            raise BadRequestException("No students specified")
        students = await self._students.get_many(sorted(ids))
        if {s.id for s in students} != ids:
            raise EntityNotFoundException("Student", "id", sorted(ids - {s.id for s in students}))

        already = set(await self._collections.assigned_student_ids(collection_id))
        new_students = [s for s in students if s.id not in already]
        await self._collections.add_many(
            [CollectionAssignment(collection_id=collection_id, student_id=s.id) for s in new_students]
        )
        for student in new_students:
            await self._issue_application(collection, student)
        await self._audit.log(
            actor_id, "collection.add_students", "collection", collection_id, {"added": len(new_students)}
        )
        return await self._out(await self._collections.get_one(collection_id))
