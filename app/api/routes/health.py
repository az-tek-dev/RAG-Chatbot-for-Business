from fastapi import APIRouter, Request

from app import __version__
from app.config import get_settings
from app.models.schemas import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    settings = get_settings()
    return HealthResponse(
        status="ok",
        app=settings.app_name,
        version=__version__,
        environment=settings.app_env,
    )


@router.get("/ready")
async def ready(request: Request) -> dict:
    pipeline_ready = getattr(request.app.state, "pipeline", None) is not None
    return {
        "status": "ready" if pipeline_ready else "degraded",
        "pipeline": pipeline_ready,
    }
