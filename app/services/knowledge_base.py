import uuid
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import NotFoundError
from app.db.models import DocumentRecord, KnowledgeBase
from app.models.schemas import KnowledgeBaseCreate, KnowledgeBaseOut
from app.rag.vectorstore import VectorStore


class KnowledgeBaseService:
    def __init__(self, session: AsyncSession, vector_store: VectorStore | None = None) -> None:
        self.session = session
        self.vector_store = vector_store

    async def create(self, tenant_id: str, payload: KnowledgeBaseCreate) -> KnowledgeBaseOut:
        now = datetime.now(timezone.utc)
        record = KnowledgeBase(
            id=str(uuid.uuid4()),
            tenant_id=tenant_id,
            name=payload.name.strip(),
            description=payload.description.strip(),
            created_at=now,
            updated_at=now,
        )
        self.session.add(record)
        await self.session.commit()
        await self.session.refresh(record)
        return self._to_out(record, document_count=0)

    async def list(self, tenant_id: str) -> list[KnowledgeBaseOut]:
        result = await self.session.execute(
            select(KnowledgeBase)
            .where(KnowledgeBase.tenant_id == tenant_id)
            .order_by(KnowledgeBase.created_at.desc())
        )
        records = result.scalars().all()
        outputs: list[KnowledgeBaseOut] = []
        for record in records:
            count = await self._document_count(record.id)
            outputs.append(self._to_out(record, count))
        return outputs

    async def get(self, tenant_id: str, knowledge_base_id: str) -> KnowledgeBase:
        result = await self.session.execute(
            select(KnowledgeBase)
            .options(selectinload(KnowledgeBase.documents))
            .where(
                KnowledgeBase.id == knowledge_base_id,
                KnowledgeBase.tenant_id == tenant_id,
            )
        )
        record = result.scalar_one_or_none()
        if record is None:
            raise NotFoundError("Knowledge base not found")
        return record

    async def get_out(self, tenant_id: str, knowledge_base_id: str) -> KnowledgeBaseOut:
        record = await self.get(tenant_id, knowledge_base_id)
        return self._to_out(record, len(record.documents))

    async def delete(self, tenant_id: str, knowledge_base_id: str) -> None:
        record = await self.get(tenant_id, knowledge_base_id)
        if self.vector_store is not None:
            try:
                self.vector_store.delete_knowledge_base(tenant_id, knowledge_base_id)
            except Exception:
                pass
        await self.session.delete(record)
        await self.session.commit()

    async def _document_count(self, knowledge_base_id: str) -> int:
        result = await self.session.execute(
            select(func.count(DocumentRecord.id)).where(
                DocumentRecord.knowledge_base_id == knowledge_base_id
            )
        )
        return int(result.scalar_one())

    @staticmethod
    def _to_out(record: KnowledgeBase, document_count: int) -> KnowledgeBaseOut:
        return KnowledgeBaseOut(
            id=record.id,
            tenant_id=record.tenant_id,
            name=record.name,
            description=record.description,
            document_count=document_count,
            created_at=record.created_at,
            updated_at=record.updated_at,
        )
