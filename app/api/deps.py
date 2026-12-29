from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.core.exceptions import ValidationError
from app.core.security import require_api_key, resolve_tenant_id
from app.db.session import get_session
from app.rag.pipeline import RAGPipeline


def get_pipeline(request: Request) -> RAGPipeline:
    pipeline = getattr(request.app.state, "pipeline", None)
    if pipeline is None:
        raise ValidationError(
            "RAG pipeline is not initialized. Set provider credentials in .env and restart."
        )
    return pipeline


async def get_db(session: AsyncSession = Depends(get_session)) -> AsyncSession:
    return session


SettingsDep = Depends(get_settings)
SessionDep = Depends(get_db)
ApiKeyDep = Depends(require_api_key)
TenantDep = Depends(resolve_tenant_id)
PipelineDep = Depends(get_pipeline)
