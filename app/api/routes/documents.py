from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, get_pipeline
from app.config import Settings, get_settings
from app.core.security import require_api_key, resolve_tenant_id
from app.models.schemas import DocumentOut
from app.rag.pipeline import RAGPipeline
from app.services.ingest import IngestService

router = APIRouter(prefix="/knowledge-bases/{knowledge_base_id}/documents", tags=["documents"])


@router.post("", response_model=DocumentOut, status_code=201)
async def upload_document(
    knowledge_base_id: str,
    file: UploadFile = File(...),
    session: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
    tenant_id: str = Depends(resolve_tenant_id),
    _: str = Depends(require_api_key),
    pipeline: RAGPipeline = Depends(get_pipeline),
) -> DocumentOut:
    service = IngestService(session, settings, pipeline.vector_store)
    return await service.ingest_upload(tenant_id, knowledge_base_id, file)


@router.get("", response_model=list[DocumentOut])
async def list_documents(
    knowledge_base_id: str,
    session: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
    tenant_id: str = Depends(resolve_tenant_id),
    _: str = Depends(require_api_key),
    pipeline: RAGPipeline = Depends(get_pipeline),
) -> list[DocumentOut]:
    service = IngestService(session, settings, pipeline.vector_store)
    return await service.list_documents(tenant_id, knowledge_base_id)


@router.delete("/{document_id}", status_code=204)
async def delete_document(
    knowledge_base_id: str,
    document_id: str,
    session: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
    tenant_id: str = Depends(resolve_tenant_id),
    _: str = Depends(require_api_key),
    pipeline: RAGPipeline = Depends(get_pipeline),
) -> None:
    service = IngestService(session, settings, pipeline.vector_store)
    await service.delete_document(tenant_id, knowledge_base_id, document_id)
