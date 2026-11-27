import os
from typing import Any, Optional

from app.enums import UserRole
from app.exceptions import (
    BadRequestException,
    EntityNotFoundException,
    ForbiddenException,
    ValidationException,
)
from app.external import Storage
from app.models import Document, DocumentType, User
from app.repositories import DocumentRepository, DocumentTypeRepository
from app.services.audit_service import AuditService

_SIGNATURES: dict[str, tuple[bytes, ...]] = {
    "pdf": (b"%PDF",),
    "jpg": (b"\xff\xd8\xff",),
    "jpeg": (b"\xff\xd8\xff",),
    "png": (b"\x89PNG\r\n\x1a\n",),
}
_MIME = {"pdf": "application/pdf", "jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png"}


class DocumentService:
    def __init__(
        self,
        documents: DocumentRepository,
        document_types: DocumentTypeRepository,
        storage: Storage,
        audit: AuditService,
    ):
        self._documents = documents
        self._types = document_types
        self._storage = storage
        self._audit = audit

    @staticmethod
    def _validate_file(doc_type: DocumentType, filename: str, content: bytes) -> str:
        ext = os.path.splitext(filename)[1].lower().lstrip(".")
        allowed = {f.lower().lstrip(".") for f in doc_type.allowed_formats}
        if ext not in allowed or ext not in _SIGNATURES:
            raise ValidationException(f"Format .{ext} is not allowed. Allowed: {', '.join(sorted(allowed))}")
        if not content:
            raise ValidationException("File is empty")
        if len(content) > doc_type.max_size_mb * 1024 * 1024:
            raise ValidationException(f"File is larger than {doc_type.max_size_mb} MB")
        if not any(content.startswith(sig) for sig in _SIGNATURES[ext]):
            raise ValidationException("File content does not match its extension")
        return ext

    @staticmethod
    def _validate_fields(doc_type: DocumentType, fields: dict[str, Any]) -> None:
        """fields_schema: {"fields": [{"key": "...", "label": "...", "required": true}]}"""
        for spec in (doc_type.fields_schema or {}).get("fields", []):
            if spec.get("required") and not str(fields.get(spec["key"], "")).strip():
                raise ValidationException(f"Field is required: {spec.get('label') or spec['key']}")

    async def upload(
        self,
        student_id: int,
        document_type_id: int,
        filename: str,
        content: bytes,
        fields: Optional[dict[str, Any]] = None,
    ) -> Document:
        doc_type = await self._types.get_one(document_type_id)
        if doc_type is None:
            raise EntityNotFoundException("DocumentType", "id", document_type_id)
        fields = fields or {}
        ext = self._validate_file(doc_type, filename, content)
        self._validate_fields(doc_type, fields)

        key = await self._storage.save(content, f".{ext}")
        version = await self._documents.count_by_student_and_type(student_id, document_type_id) + 1
        doc = await self._documents.add(
            Document(
                student_id=student_id,
                document_type_id=document_type_id,
                storage_key=key,
                original_name=os.path.basename(filename)[:255],
                mime_type=_MIME[ext],
                size_bytes=len(content),
                fields=fields,
                version=version,
            )
        )
        return await self._documents.get_one(doc.id)

    async def list_mine(self, student_id: int) -> list[Document]:
        return await self._documents.list_by_student(student_id)

    async def get_for_user(self, document_id: int, user: User) -> Document:
        doc = await self._documents.get_one(document_id)
        if doc is None:
            raise EntityNotFoundException("Document", "id", document_id)
        if user.role != UserRole.DEAN and doc.student_id != user.student_id:
            raise ForbiddenException("Not your document")
        return doc

    async def download(self, document_id: int, user: User) -> tuple[Document, bytes]:
        doc = await self.get_for_user(document_id, user)
        try:
            content = await self._storage.read(doc.storage_key)
        except FileNotFoundError:
            raise EntityNotFoundException("File", "document_id", document_id)
        await self._audit.log(user.id, "document.download", "document", doc.id)
        return doc, content
