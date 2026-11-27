"""Demo data: silly students, accounts, collections and applications in every status.

Needs the base seed first (`make seed`). Run manually: `make seed-demo` (studocs-infra).
Does not send any email or notification.
"""
import asyncio
import struct
import zlib
from datetime import date, datetime, timedelta, timezone
from typing import Optional

from app.core.db import AsyncSessionFactory
from app.core.security import hash_password
from app.core.settings import settings
from app.enums import (
    AccountStatus,
    ApplicationStatus,
    CollectionStatus,
    DocumentStatus,
    StudentStatusState,
    UserRole,
)
from app.external import LocalStorage
from app.models import (
    Application,
    ApplicationItem,
    Collection,
    CollectionAssignment,
    CollectionDocumentType,
    Document,
    Group,
    Student,
    StudentStatus,
    User,
)
from app.repositories import (
    DocumentTypeRepository,
    GroupRepository,
    RejectReasonRepository,
    StatusCategoryRepository,
    StudentRepository,
    TemplateRepository,
    UserRepository,
)

GROUPS = [("ИС-21", 2, "Информационные технологии"), ("ИС-22", 2, "Информационные технологии"), ("ЭК-11", 1, "Экономика")]

# full name, email, phone, group, account status
STUDENTS = [
    ("Пупкин Василий Игоревич", "pupkin", "ИС-21", AccountStatus.ACTIVE),
    ("Колбаскин Арман Нурланович", "kolbaskin", "ИС-21", AccountStatus.ACTIVE),
    ("Борщев Тимур Асланович", "borshev", "ИС-21", AccountStatus.ACTIVE),
    ("Кактусова Алина Викторовна", "kaktusova", "ИС-21", AccountStatus.ACTIVE),
    ("Чебуреков Ерасыл Бахытович", "cheburekov", "ИС-21", AccountStatus.ACTIVE),
    ("Манты Мадина Кайратовна", "manty", "ИС-21", AccountStatus.INVITED),
    ("Тестов Тест Тестович", "testov", "ИС-22", AccountStatus.ACTIVE),
    ("Супов Данияр Ерланович", "supov", "ИС-22", AccountStatus.ACTIVE),
    ("Пирожков Пётр Петрович", "pirozhkov", "ИС-22", AccountStatus.ACTIVE),
    ("Самсаева Дана Сериковна", "samsaeva", "ИС-22", AccountStatus.ACTIVE),
    ("Бешбармаков Алихан Маратович", "beshbarmakov", "ИС-22", AccountStatus.IMPORTED),
    ("Плов Нурсултан Ерланович", "plov", "ЭК-11", AccountStatus.ACTIVE),
    ("Жай-Май Айгуль Маратовна", "zhaimai", "ЭК-11", AccountStatus.ACTIVE),
    ("Айранов Бауыржан Кайратович", "airanov", "ЭК-11", AccountStatus.INVITED),
    ("Лепёшкина Динара Руслановна", "lepeshkina", "ЭК-11", AccountStatus.IMPORTED),
    ("Баурсаков Ержан Нурланович", "baursakov", "ЭК-11", AccountStatus.IMPORTED),
]

PDF_TYPES = {"Фото 3×4": "png"}

# captions inside the demo PDFs (the built-in PDF font has no Cyrillic)
PDF_LABELS = {
    "Удостоверение личности": "Identity card",
    "Транскрипт": "Transcript",
    "Медицинская справка 086/у": "Medical certificate 086",
    "Справка о составе семьи": "Family composition certificate",
    "Документ о статусе сироты / опеке": "Orphan status document",
    "Справка о потере кормильца": "Loss of breadwinner certificate",
    "Справка о многодетной семье": "Large family certificate",
    "Справка об инвалидности (студент)": "Disability certificate",
    "Справка об инвалидности родителя": "Parent disability certificate",
}


def make_pdf(label: str) -> bytes:
    """Tiny single-page PDF; `label` must be ASCII (standard Helvetica font)."""
    text = label.replace("\\", "").replace("(", "[").replace(")", "]")
    stream = (
        "0.6 G 40 40 515 762 re S "
        "BT /F1 28 Tf 1 0 0 1 70 740 Tm (DEMO SCAN) Tj ET "
        f"BT /F1 16 Tf 1 0 0 1 70 700 Tm ({text}) Tj ET "
        "0.8 G 70 660 m 525 660 l S 70 640 m 525 640 l S 70 620 m 400 620 l S"
    ).encode()
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R "
        b"/Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n".encode() + body + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode()
    for off in offsets:
        out += f"{off:010d} 00000 n \n".encode()
    out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return bytes(out)


def make_png(width: int = 300, height: int = 400, rgb: tuple[int, int, int] = (150, 160, 200)) -> bytes:
    def chunk(kind: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(kind + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", crc)

    row = b"\x00" + bytes(rgb) * width
    raw = row * height
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw))
        + chunk(b"IEND", b"")
    )


class Demo:
    def __init__(self, session):
        self.session = session
        self.storage = LocalStorage(settings.STORAGE_DIR)
        self.types = DocumentTypeRepository(session)
        self.type_ids: dict[str, int] = {}
        self.reason_id: Optional[int] = None
        self.dean_id: Optional[int] = None
        self.counter = 0

    async def document(
        self,
        student: Student,
        type_name: str,
        status: DocumentStatus,
        *,
        comment: Optional[str] = None,
        fields: Optional[dict] = None,
        reviewed_days_ago: int = 1,
    ) -> Document:
        self.counter += 1
        is_png = PDF_TYPES.get(type_name) == "png"
        content = make_png(rgb=(120 + self.counter * 7 % 100, 150, 200)) if is_png else make_pdf(f"{PDF_LABELS.get(type_name, 'Document')} #{self.counter}")
        ext = ".png" if is_png else ".pdf"
        key = await self.storage.save(content, ext)
        reviewed = status != DocumentStatus.UPLOADED
        doc = Document(
            student_id=student.id,
            document_type_id=self.type_ids[type_name],
            storage_key=key,
            original_name=f"scan_{self.counter}{ext}",
            mime_type="image/png" if is_png else "application/pdf",
            size_bytes=len(content),
            fields=fields or {},
            status=status,
            reject_reason_id=self.reason_id if status == DocumentStatus.REJECTED else None,
            comment=comment,
            version=1,
            reviewed_by=self.dean_id if reviewed else None,
            reviewed_at=datetime.now(timezone.utc) - timedelta(days=reviewed_days_ago) if reviewed else None,
        )
        self.session.add(doc)
        await self.session.flush()
        return doc

    async def collection(
        self, template_name: str, title: str, deadline_days: int, status: CollectionStatus, students: list[Student]
    ) -> tuple[Collection, dict[str, Optional[bool]]]:
        template = await TemplateRepository(self.session).get_by_name(template_name)
        collection = Collection(
            template_id=template.id,
            title=title,
            deadline=datetime.now(timezone.utc).replace(hour=18, minute=0, second=0, microsecond=0)
            + timedelta(days=deadline_days),
            status=status,
            created_by=self.dean_id,
            document_types=[
                CollectionDocumentType(document_type_id=i.document_type_id, is_required=i.is_required)
                for i in template.items
            ],
        )
        self.session.add(collection)
        await self.session.flush()
        for s in students:
            self.session.add(CollectionAssignment(collection_id=collection.id, student_id=s.id))
        await self.session.flush()
        return collection, {}

    async def application(
        self,
        collection: Collection,
        student: Student,
        status: ApplicationStatus,
        docs: dict[str, Document],
    ) -> Application:
        app = Application(
            collection_id=collection.id,
            student_id=student.id,
            status=status,
            submitted_at=None
            if status in (ApplicationStatus.NOT_STARTED, ApplicationStatus.DRAFT)
            else datetime.now(timezone.utc) - timedelta(days=2),
            accepted_at=datetime.now(timezone.utc) - timedelta(days=1)
            if status == ApplicationStatus.ACCEPTED
            else None,
            cancelled_at=datetime.now(timezone.utc) - timedelta(days=1)
            if status == ApplicationStatus.CANCELLED
            else None,
            cancel_comment="Справка о составе семьи оформлена на другого человека. Подайте заявку заново."
            if status == ApplicationStatus.CANCELLED
            else None,
        )
        self.session.add(app)
        await self.session.flush()
        for dt in collection.document_types:
            name = next(n for n, i in self.type_ids.items() if i == dt.document_type_id)
            doc = docs.get(name)
            self.session.add(
                ApplicationItem(
                    application_id=app.id,
                    document_type_id=dt.document_type_id,
                    document_id=doc.id if doc else None,
                )
            )
        await self.session.flush()
        return app

    async def registry(
        self, student: Student, category_code: str, type_name: str, *, days_left: Optional[int], expired: bool = False
    ) -> None:
        category = await StatusCategoryRepository(self.session).get_by_code(category_code)
        doc = await self.document(student, type_name, DocumentStatus.ACCEPTED, fields={"number": "ДЕМО-1", "issue_date": "2026-01-15"}, reviewed_days_ago=30)
        today = date.today()
        self.session.add(
            StudentStatus(
                student_id=student.id,
                status_category_id=category.id,
                document_id=doc.id,
                valid_from=today - timedelta(days=300),
                valid_until=None if days_left is None else today + timedelta(days=days_left),
                state=StudentStatusState.EXPIRED if expired else StudentStatusState.CONFIRMED,
            )
        )


async def seed_demo() -> None:
    if not settings.SEED_STUDENT_PASSWORD:
        raise SystemExit("SEED_STUDENT_PASSWORD is empty")

    async with AsyncSessionFactory() as session:
        students_repo = StudentRepository(session)
        users = UserRepository(session)
        groups_repo = GroupRepository(session)

        dean = await users.get_by_email(settings.SEED_DEAN_EMAIL)
        if dean is None:
            raise SystemExit("Run the base seed first: make seed")
        if await students_repo.get_by_iin("050100000001"):
            raise SystemExit("Demo data already seeded")

        demo = Demo(session)
        demo.dean_id = dean.id
        for t in await demo.types.list_all():
            demo.type_ids[t.name] = t.id
        reasons = await RejectReasonRepository(session).list_all()
        demo.reason_id = reasons[0].id if reasons else None

        groups: dict[str, Group] = {}
        for name, course, faculty in GROUPS:
            groups[name] = await groups_repo.get_by_name(name) or await groups_repo.add(
                Group(name=name, course=course, faculty=faculty)
            )

        by_group: dict[str, list[Student]] = {g: [] for g in groups}
        password_hash = hash_password(settings.SEED_STUDENT_PASSWORD)
        for i, (full_name, slug, group, account) in enumerate(STUDENTS, start=1):
            student = Student(
                full_name=full_name,
                iin=f"0501{i:08d}",
                group_id=groups[group].id,
                email=f"{slug}@stud.example.kz",
                phone=f"+7 700 000 00 {i:02d}",
                account_status=account,
            )
            session.add(student)
            await session.flush()
            if account == AccountStatus.ACTIVE:
                session.add(
                    User(
                        email=student.email,
                        password_hash=password_hash,
                        role=UserRole.STUDENT,
                        student_id=student.id,
                        consent_given_at=datetime.now(timezone.utc),
                    )
                )
            by_group[group].append(student)
        await session.flush()

        A, D, S, R, C, N = (
            DocumentStatus.ACCEPTED,
            DocumentStatus.REJECTED,
            DocumentStatus.UPLOADED,
            ApplicationStatus.REVISION,
            ApplicationStatus.CANCELLED,
            ApplicationStatus.NOT_STARTED,
        )
        ID, PHOTO, MED, FAM = "Удостоверение личности", "Фото 3×4", "Медицинская справка 086/у", "Справка о составе семьи"
        med_fields = {"number": "1452", "issue_date": "2026-09-20"}

        # --- Общежитие: ИС-21 + ИС-22, every application status ---
        dorm_students = by_group["ИС-21"] + by_group["ИС-22"]
        dorm, _ = await demo.collection("Общежитие", "Общежитие", 7, CollectionStatus.OPEN, dorm_students)
        scenarios = [
            (N, {}),
            (ApplicationStatus.DRAFT, {ID: (S, None)}),
            (ApplicationStatus.SUBMITTED, {ID: (S, None), PHOTO: (S, None), MED: (S, med_fields), FAM: (S, None)}),
            (ApplicationStatus.SUBMITTED, {ID: (A, None), PHOTO: (S, None), MED: (S, med_fields), FAM: (A, None)}),
            (R, {ID: (A, None), PHOTO: (D, "Лицо обрезано, загрузите фото целиком"), MED: (A, med_fields), FAM: (A, None)}),
            (ApplicationStatus.ACCEPTED, {ID: (A, None), PHOTO: (A, None), MED: (A, med_fields), FAM: (A, None)}),
            (C, {ID: (A, None), FAM: (S, None)}),
        ]
        for idx, student in enumerate(dorm_students):
            status, spec = scenarios[idx] if idx < len(scenarios) else (N, {})
            docs = {}
            for type_name, (doc_status, extra) in spec.items():
                if isinstance(extra, dict):
                    docs[type_name] = await demo.document(student, type_name, doc_status, fields=extra)
                else:
                    docs[type_name] = await demo.document(student, type_name, doc_status, comment=extra)
            await demo.application(dorm, student, status, docs)

        # --- Минобр: статусные документы на проверке ---
        minobr_students = by_group["ИС-21"] + by_group["ЭК-11"]
        minobr, _ = await demo.collection("Минобр — соцкатегории", "Минобр — соцкатегории", 14, CollectionStatus.OPEN, minobr_students)
        cert = {"number": "МСЭ-0187", "issue_date": "2026-09-01"}
        loss = "Справка о потере кормильца"
        many = "Справка о многодетной семье"
        minobr_specs = [
            (ApplicationStatus.SUBMITTED, {ID: (S, None), loss: (S, cert)}),
            (ApplicationStatus.SUBMITTED, {ID: (S, None), many: (S, cert)}),
            (ApplicationStatus.ACCEPTED, {ID: (A, None)}),
            (N, {}),
            (ApplicationStatus.DRAFT, {ID: (S, None)}),
        ]
        for idx, student in enumerate(minobr_students):
            status, spec = minobr_specs[idx] if idx < len(minobr_specs) else (N, {})
            docs = {
                type_name: await demo.document(student, type_name, doc_status, fields=extra if isinstance(extra, dict) else None)
                for type_name, (doc_status, extra) in spec.items()
            }
            await demo.application(minobr, student, status, docs)

        # --- Закрытый сбор прошлого семестра ---
        old, _ = await demo.collection("Успеваемость", "Успеваемость, весна 2026", -200, CollectionStatus.CLOSED, by_group["ИС-22"])
        for student in by_group["ИС-22"]:
            doc = await demo.document(student, "Транскрипт", A, reviewed_days_ago=210)
            await demo.application(old, student, ApplicationStatus.ACCEPTED, {"Транскрипт": doc})

        # --- Черновик сбора ---
        await demo.collection("Многодетные", "Многодетные, осень 2026", 30, CollectionStatus.DRAFT, by_group["ЭК-11"])

        # --- Реестр ---
        ik, ek = by_group["ИС-21"], by_group["ЭК-11"]
        await demo.registry(ik[0], "orphan", "Документ о статусе сироты / опеке", days_left=1000)
        await demo.registry(ik[1], "breadwinner_loss", loss, days_left=12)
        await demo.registry(ek[0], "large_family", many, days_left=20)
        await demo.registry(ik[2], "disability", "Справка об инвалидности (студент)", days_left=-30, expired=True)
        await demo.registry(ek[1], "disability_parents", "Справка об инвалидности родителя", days_left=300)

        await session.commit()
    print("demo seed done")


if __name__ == "__main__":
    asyncio.run(seed_demo())
