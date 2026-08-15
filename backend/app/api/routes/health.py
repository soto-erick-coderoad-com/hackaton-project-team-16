"""Health check endpoint."""

from fastapi import APIRouter, Depends

from app.core.config import Settings, get_settings
from app.schemas.interview import HealthResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health_check(settings: Settings = Depends(get_settings)) -> HealthResponse:
    """Check application health status."""
    services = {
        "gemini": "configured" if settings.has_gemini else "mock_mode",
        "elevenlabs": "configured" if settings.has_elevenlabs else "mock_mode",
        "langfuse": "configured" if settings.has_langfuse else "local_logging",
    }
    return HealthResponse(
        status="ok",
        environment=settings.environment.value,
        services=services,
    )
