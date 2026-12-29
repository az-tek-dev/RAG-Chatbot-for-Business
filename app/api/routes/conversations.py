from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.core.security import require_api_key, resolve_tenant_id
from app.models.schemas import ConversationOut
from app.services.conversation import ConversationService

router = APIRouter(prefix="/conversations", tags=["conversations"])


@router.get("", response_model=list[ConversationOut])
async def list_conversations(
    knowledge_base_id: str | None = Query(default=None),
    session: AsyncSession = Depends(get_db),
    tenant_id: str = Depends(resolve_tenant_id),
    _: str = Depends(require_api_key),
) -> list[ConversationOut]:
    service = ConversationService(session)
    return await service.list(tenant_id, knowledge_base_id)


@router.get("/{conversation_id}", response_model=ConversationOut)
async def get_conversation(
    conversation_id: str,
    session: AsyncSession = Depends(get_db),
    tenant_id: str = Depends(resolve_tenant_id),
    _: str = Depends(require_api_key),
) -> ConversationOut:
    service = ConversationService(session)
    return await service.get_out(tenant_id, conversation_id)


@router.delete("/{conversation_id}", status_code=204)
async def delete_conversation(
    conversation_id: str,
    session: AsyncSession = Depends(get_db),
    tenant_id: str = Depends(resolve_tenant_id),
    _: str = Depends(require_api_key),
) -> None:
    service = ConversationService(session)
    await service.delete(tenant_id, conversation_id)
