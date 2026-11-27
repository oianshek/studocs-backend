from datetime import datetime, timezone

from app.enums import ApplicationStatus, CollectionStatus
from app.models import Application, Collection
from app.schemas.application_schema import (
    ApplicationOut,
    CollectionBrief,
    DocumentOut,
    ItemOut,
)
from app.schemas.collection_schema import CollectionDocTypeOut, CollectionOut
from app.schemas.student_schema import StudentBrief

OPEN_APPLICATION_STATUSES = {
    ApplicationStatus.NOT_STARTED,
    ApplicationStatus.DRAFT,
    ApplicationStatus.REVISION,
}


def is_overdue(app: Application) -> bool:
    return (
        app.status in OPEN_APPLICATION_STATUSES
        and app.collection.deadline < datetime.now(timezone.utc)
    )


def application_out(app: Application) -> ApplicationOut:
    required = {dt.document_type_id: dt.is_required for dt in app.collection.document_types}
    return ApplicationOut(
        id=app.id,
        collection=CollectionBrief(
            id=app.collection.id,
            title=app.collection.title,
            deadline=app.collection.deadline,
            status=app.collection.status,
            instruction=app.collection.template.instruction,
        ),
        student=StudentBrief.model_validate(app.student),
        status=app.status,
        is_overdue=is_overdue(app),
        submitted_at=app.submitted_at,
        accepted_at=app.accepted_at,
        cancelled_at=app.cancelled_at,
        cancel_comment=app.cancel_comment,
        items=[
            ItemOut(
                id=item.id,
                document_type_id=item.document_type_id,
                document_type_name=item.document_type.name,
                is_required=required.get(item.document_type_id, True),
                allowed_formats=item.document_type.allowed_formats,
                max_size_mb=item.document_type.max_size_mb,
                fields_schema=item.document_type.fields_schema or {},
                validity_days=item.document_type.validity_days,
                document=DocumentOut.model_validate(item.document) if item.document else None,
            )
            for item in app.items
        ],
    )


def collection_out(
    collection: Collection,
    assigned_count: int,
    counts: dict[str, int],
    group_names: list[str],
    review_count: int,
) -> CollectionOut:
    return CollectionOut(
        id=collection.id,
        template_id=collection.template_id,
        template_name=collection.template.name,
        instruction=collection.template.instruction,
        group_names=group_names,
        review_count=review_count,
        title=collection.title,
        deadline=collection.deadline,
        status=collection.status,
        document_types=[
            CollectionDocTypeOut(
                document_type_id=dt.document_type_id,
                name=dt.document_type.name,
                is_required=dt.is_required,
            )
            for dt in collection.document_types
        ],
        assigned_count=assigned_count,
        counts=counts,
        created_at=collection.created_at,
    )
