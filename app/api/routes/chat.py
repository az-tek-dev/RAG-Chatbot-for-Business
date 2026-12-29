import json

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, get_pipeline
from app.config import Settings, get_settings
from app.core.security import require_api_key, resolve_tenant_id
from app.models.schemas import ChatRequest, ChatResponse
from app.rag.pipeline import RAGPipeline
from app.services.chat import ChatService

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
async def chat(
    payload: ChatRequest,
    session: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
    tenant_id: str = Depends(resolve_tenant_id),
    _: str = Depends(require_api_key),
    pipeline: RAGPipeline = Depends(get_pipeline),
) -> ChatResponse:
    service = ChatService(session, settings, pipeline)
    return await service.answer(tenant_id, payload)


@router.post("/stream")
async def chat_stream(
    payload: ChatRequest,
    session: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
    tenant_id: str = Depends(resolve_tenant_id),
    _: str = Depends(require_api_key),
    pipeline: RAGPipeline = Depends(get_pipeline),
) -> StreamingResponse:
    service = ChatService(session, settings, pipeline)

    async def event_generator():
        async for item in service.stream(tenant_id, payload):
            yield f"event: {item['event']}\ndata: {json.dumps(item['data'])}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")
