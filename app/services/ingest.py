import uuid
from pathlib import Path

from fastapi import UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from app.core.exceptions import NotFoundError, ValidationError
from app.db.models import DocumentRecord, KnowledgeBase
from app.models.schemas import DocumentOut
from app.rag.chunking import split_documents
from app.rag.loaders import load_document
from app.rag.vectorstore import VectorStore
from app.services.knowledge_base import KnowledgeBaseService


class IngestService:
    def __init__(
        self,
        session: AsyncSession,
        settings: Settings,
        vector_store: VectorStore,
    ) -> None:
        self.session = session
        self.settings = settings
        self.vector_store = vector_store
        self.kb_service = KnowledgeBaseService(session, vector_store)

    async def ingest_upload(
        self,
        tenant_id: str,
        knowledge_base_id: str,
        upload: UploadFile,
    ) -> DocumentOut:
        await self.kb_service.get(tenant_id, knowledge_base_id)
        filename = Path(upload.filename or "upload.txt").name
        suffix = Path(filename).suffix.lower()
        if suffix not in self.settings.allowed_extension_set:
            raise ValidationError(f"File type {suffix or '(none)'} is not allowed")

        payload = await upload.read()
        if not payload:
            raise ValidationError("Uploaded file is empty")
        if len(payload) > self.settings.max_upload_bytes:
            raise ValidationError(f"File exceeds {self.settings.max_upload_mb} MB limit")

        document_id = str(uuid.uuid4())
        tenant_dir = Path(self.settings.upload_dir) / tenant_id / knowledge_base_id
        tenant_dir.mkdir(parents=True, exist_ok=True)
        stored_path = tenant_dir / f"{document_id}{suffix}"
        stored_path.write_bytes(payload)

        documents = load_document(stored_path, document_id, filename)
        chunks = split_documents(documents, self.settings)
        for chunk in chunks:
            chunk.metadata["tenant_id"] = tenant_id
            chunk.metadata["knowledge_base_id"] = knowledge_base_id

        chunk_count = self.vector_store.add_chunks(tenant_id, knowledge_base_id, chunks)
        record = DocumentRecord(
            id=document_id,
            tenant_id=tenant_id,
            knowledge_base_id=knowledge_base_id,
            filename=filename,
            content_type=upload.content_type or "application/octet-stream",
            size_bytes=len(payload),
            chunk_count=chunk_count,
            status="indexed",
            source_path=str(stored_path),
        )
        self.session.add(record)

        kb = await self.session.get(KnowledgeBase, knowledge_base_id)
        if kb is not None:
            from datetime import datetime, timezone

            kb.updated_at = datetime.now(timezone.utc)

        await self.session.commit()
        await self.session.refresh(record)
        return self._to_out(record)

    async def ingest_path(
        self,
        tenant_id: str,
        knowledge_base_id: str,
        path: Path,
        filename: str | None = None,
    ) -> DocumentOut:
        class _LocalUpload:
            def __init__(self, file_path: Path, name: str) -> None:
                self.filename = name
                self.content_type = "text/plain"
                self._path = file_path

            async def read(self) -> bytes:
                return self._path.read_bytes()

        return await self.ingest_upload(
            tenant_id,
            knowledge_base_id,
            _LocalUpload(path, filename or path.name),  # type: ignore[arg-type]
        )

    async def list_documents(self, tenant_id: str, knowledge_base_id: str) -> list[DocumentOut]:
        await self.kb_service.get(tenant_id, knowledge_base_id)
        result = await self.session.execute(
            select(DocumentRecord)
            .where(
                DocumentRecord.tenant_id == tenant_id,
                DocumentRecord.knowledge_base_id == knowledge_base_id,
            )
            .order_by(DocumentRecord.created_at.desc())
        )
        return [self._to_out(record) for record in result.scalars().all()]

    async def delete_document(
        self,
        tenant_id: str,
        knowledge_base_id: str,
        document_id: str,
    ) -> None:
        result = await self.session.execute(
            select(DocumentRecord).where(
                DocumentRecord.id == document_id,
                DocumentRecord.tenant_id == tenant_id,
                DocumentRecord.knowledge_base_id == knowledge_base_id,
            )
        )
        record = result.scalar_one_or_none()
        if record is None:
            raise NotFoundError("Document not found")
        try:
            self.vector_store.delete_document(tenant_id, knowledge_base_id, document_id)
        except Exception:
            pass
        source = Path(record.source_path)
        if source.exists():
            source.unlink()
        await self.session.delete(record)
        await self.session.commit()

    @staticmethod
    def _to_out(record: DocumentRecord) -> DocumentOut:
        return DocumentOut(
            id=record.id,
            knowledge_base_id=record.knowledge_base_id,
            filename=record.filename,
            content_type=record.content_type,
            size_bytes=record.size_bytes,
            chunk_count=record.chunk_count,
            status=record.status,
            created_at=record.created_at,
        )
