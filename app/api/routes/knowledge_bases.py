from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, get_pipeline
from app.core.security import require_api_key, resolve_tenant_id
from app.models.schemas import KnowledgeBaseCreate, KnowledgeBaseOut
from app.rag.pipeline import RAGPipeline
from app.services.knowledge_base import KnowledgeBaseService

router = APIRouter(prefix="/knowledge-bases", tags=["knowledge-bases"])


@router.post("", response_model=KnowledgeBaseOut, status_code=201)
async def create_knowledge_base(
    payload: KnowledgeBaseCreate,
    session: AsyncSession = Depends(get_db),
    tenant_id: str = Depends(resolve_tenant_id),
    _: str = Depends(require_api_key),
    pipeline: RAGPipeline = Depends(get_pipeline),
) -> KnowledgeBaseOut:
    service = KnowledgeBaseService(session, pipeline.vector_store)
    return await service.create(tenant_id, payload)


@router.get("", response_model=list[KnowledgeBaseOut])
async def list_knowledge_bases(
    session: AsyncSession = Depends(get_db),
    tenant_id: str = Depends(resolve_tenant_id),
    _: str = Depends(require_api_key),
) -> list[KnowledgeBaseOut]:
    service = KnowledgeBaseService(session)
    return await service.list(tenant_id)


@router.get("/{knowledge_base_id}", response_model=KnowledgeBaseOut)
async def get_knowledge_base(
    knowledge_base_id: str,
    session: AsyncSession = Depends(get_db),
    tenant_id: str = Depends(resolve_tenant_id),
    _: str = Depends(require_api_key),
) -> KnowledgeBaseOut:
    service = KnowledgeBaseService(session)
    return await service.get_out(tenant_id, knowledge_base_id)


@router.delete("/{knowledge_base_id}", status_code=204)
async def delete_knowledge_base(
    knowledge_base_id: str,
    session: AsyncSession = Depends(get_db),
    tenant_id: str = Depends(resolve_tenant_id),
    _: str = Depends(require_api_key),
    pipeline: RAGPipeline = Depends(get_pipeline),
) -> None:
    service = KnowledgeBaseService(session, pipeline.vector_store)
    await service.delete(tenant_id, knowledge_base_id)
