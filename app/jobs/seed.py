"""Idempotent seed: dean account, reference data, starter document types and templates.

Run manually: `make seed` (studocs-infra).
"""
import asyncio

from app.core.db import AsyncSessionFactory
from app.core.security import hash_password
from app.core.settings import settings
from app.enums import UserRole
from app.models import (
    Category,
    DocumentType,
    RejectReason,
    StatusCategory,
    Template,
    TemplateDocumentType,
    User,
)
from app.repositories import (
    CategoryRepository,
    DocumentTypeRepository,
    RejectReasonRepository,
    StatusCategoryRepository,
    TemplateRepository,
    UserRepository,
)

STATUS_CATEGORIES = {
    "disability": "Инвалидность",
    "disability_parents": "Инвалидность родителей",
    "orphan": "Сирота",
    "breadwinner_loss": "Потеря кормильца",
    "large_family": "Многодетная семья",
}

CATEGORIES = [
    ("Стипендия", "государственная"),
    ("Стипендия", "акиматовская"),
    ("Стипендия", "университетская"),
    ("Стипендия", "целевая"),
    ("Министерство образования", None),
    ("Министерство образования", "сироты"),
    ("Министерство образования", "потеря кормильца"),
    ("Министерство образования", "инвалидность студента"),
    ("Министерство образования", "инвалидность родителей"),
    ("Военкомат", None),
    ("Общежитие", None),
    ("Дорожка", None),
    ("Многодетные", None),
    ("Университет", None),
    ("Успеваемость", None),
]

# name -> (status category code, validity days)
DOCUMENT_TYPES = {
    "Удостоверение личности": (None, None),
    "Фото 3×4": (None, None),
    "Медицинская справка 086/у": (None, None),
    "Транскрипт": (None, None),
    "Справка с места жительства": (None, None),
    "Справка о составе семьи": (None, None),
    "Банковские реквизиты": (None, None),
    "Договор о целевой подготовке": (None, None),
    "Приписное свидетельство / военный билет": (None, None),
    "Справка об инвалидности (студент)": ("disability", 365),
    "Справка об инвалидности родителя": ("disability_parents", 365),
    "Документ о статусе сироты / опеке": ("orphan", None),
    "Справка о потере кормильца": ("breadwinner_loss", None),
    "Справка о многодетной семье": ("large_family", 365),
}

CERTIFICATE_FIELDS = {
    "fields": [
        {"key": "number", "label": "Номер справки", "required": True, "type": "text"},
        {"key": "issue_date", "label": "Дата выдачи", "required": True, "type": "date"},
    ]
}
WITH_CERTIFICATE_FIELDS = {
    "Медицинская справка 086/у",
    "Справка об инвалидности (студент)",
    "Справка об инвалидности родителя",
    "Справка о потере кормильца",
    "Справка о многодетной семье",
}
PHOTO_TYPE = "Фото 3×4"

REJECT_REASONS = [
    "Нечитаемый скан",
    "Истёк срок действия",
    "Не тот документ",
    "Неполный документ",
    "Данные не совпадают с профилем",
]

# template -> (category, subtype, [(document type, required)])
ID = "Удостоверение личности"
TEMPLATES = {
    "Госстипендия": ("Стипендия", "государственная", [(ID, True), ("Транскрипт", True), ("Банковские реквизиты", True)]),
    "Акиматовская стипендия": ("Стипендия", "акиматовская", [(ID, True), ("Справка с места жительства", True), ("Транскрипт", True), ("Банковские реквизиты", True)]),
    "Университетская стипендия": ("Стипендия", "университетская", [(ID, True), ("Транскрипт", True), ("Банковские реквизиты", True)]),
    "Целевая стипендия": ("Стипендия", "целевая", [(ID, True), ("Договор о целевой подготовке", True), ("Транскрипт", True)]),
    "Общежитие": ("Общежитие", None, [(ID, True), ("Фото 3×4", True), ("Медицинская справка 086/у", True), ("Справка о составе семьи", True)]),
    "Дорожка": ("Дорожка", None, [(ID, True), ("Справка с места жительства", True), ("Банковские реквизиты", True)]),
    "Минобр — соцкатегории": ("Министерство образования", None, [
        (ID, True),
        ("Справка об инвалидности (студент)", False),
        ("Справка об инвалидности родителя", False),
        ("Документ о статусе сироты / опеке", False),
        ("Справка о потере кормильца", False),
    ]),
    "Военкомат": ("Военкомат", None, [(ID, True), ("Приписное свидетельство / военный билет", True), ("Фото 3×4", True)]),
    "Многодетные": ("Многодетные", None, [(ID, True), ("Справка о многодетной семье", True)]),
    "Успеваемость": ("Успеваемость", None, [("Транскрипт", True)]),
}


async def seed() -> None:
    async with AsyncSessionFactory() as session:
        users = UserRepository(session)
        status_repo = StatusCategoryRepository(session)
        categories = CategoryRepository(session)
        types = DocumentTypeRepository(session)
        reasons = RejectReasonRepository(session)
        templates = TemplateRepository(session)

        if not settings.SEED_DEAN_PASSWORD:
            raise SystemExit("SEED_DEAN_PASSWORD is empty")
        if not await users.get_by_email(settings.SEED_DEAN_EMAIL):
            await users.add(
                User(
                    email=settings.SEED_DEAN_EMAIL,
                    password_hash=hash_password(settings.SEED_DEAN_PASSWORD),
                    role=UserRole.DEAN,
                )
            )

        status_ids: dict[str, int] = {}
        for code, name in STATUS_CATEGORIES.items():
            entity = await status_repo.get_by_code(code) or await status_repo.add(
                StatusCategory(code=code, name=name)
            )
            status_ids[code] = entity.id

        category_ids: dict[tuple[str, str | None], int] = {}
        for name, subtype in CATEGORIES:
            entity = await categories.get_by_name_subtype(name, subtype) or await categories.add(
                Category(name=name, subtype=subtype)
            )
            category_ids[(name, subtype)] = entity.id

        type_ids: dict[str, int] = {}
        for name, (code, validity) in DOCUMENT_TYPES.items():
            entity = await types.get_by_name(name) or await types.add(
                DocumentType(
                    name=name,
                    allowed_formats=["jpg", "png"] if name == PHOTO_TYPE else ["pdf", "jpg", "jpeg", "png"],
                    max_size_mb=5 if name == PHOTO_TYPE else 10,
                    fields_schema=CERTIFICATE_FIELDS if name in WITH_CERTIFICATE_FIELDS else {},
                    status_category_id=status_ids[code] if code else None,
                    validity_days=validity,
                )
            )
            type_ids[name] = entity.id

        existing = {r.text for r in await reasons.list_all()}
        for text in REJECT_REASONS:
            if text not in existing:
                await reasons.add(RejectReason(text=text))

        for name, (category, subtype, items) in TEMPLATES.items():
            if await templates.get_by_name(name):
                continue
            await templates.add(
                Template(
                    name=name,
                    category_id=category_ids[(category, subtype)],
                    items=[
                        TemplateDocumentType(document_type_id=type_ids[t], is_required=req)
                        for t, req in items
                    ],
                )
            )

        await session.commit()
    print("seed done")


if __name__ == "__main__":
    asyncio.run(seed())
