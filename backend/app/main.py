"""FastAPI application entry point."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes.health import router as health_router
from app.api.routes.interviews import router as interviews_router
from app.core.config import get_settings
from app.core.logging import get_logger, setup_logging

settings = get_settings()
setup_logging(settings.environment.value)
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle events."""
    logger.info(
        "application_starting",
        environment=settings.environment.value,
        gemini_configured=settings.has_gemini,
        elevenlabs_configured=settings.has_elevenlabs,
        langfuse_configured=settings.has_langfuse,
    )
    yield
    logger.info("application_shutting_down")


app = FastAPI(
    title="AI Technical Interview Agent",
    description="Agentic AI platform for technical interview automation",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request ID correlation
from app.core.middleware import RequestIdMiddleware
app.add_middleware(RequestIdMiddleware)


# Global error handler
@app.exception_handler(ValueError)
async def value_error_handler(request: Request, exc: ValueError):
    return JSONResponse(
        status_code=400,
        content={"error": {"code": "VALIDATION_ERROR", "message": str(exc)}},
    )


@app.exception_handler(Exception)
async def general_error_handler(request: Request, exc: Exception):
    logger.error("unhandled_error", error=str(exc), path=request.url.path)
    return JSONResponse(
        status_code=500,
        content={"error": {"code": "INTERNAL_ERROR", "message": "An unexpected error occurred."}},
    )


# Routes
app.include_router(health_router, prefix="/api/v1")
app.include_router(interviews_router, prefix="/api/v1")

from app.api.routes.auth import router as auth_router
app.include_router(auth_router, prefix="/api/v1")

from app.api.routes.admin import router as admin_router
app.include_router(admin_router, prefix="/api/v1")

from app.api.routes.candidate import router as candidate_router
app.include_router(candidate_router, prefix="/api/v1")

from app.api.routes.voice import router as voice_router
app.include_router(voice_router, prefix="/api/v1")

from app.api.routes.voice_ws import router as voice_ws_router
app.include_router(voice_ws_router, prefix="/api/v1")

from app.api.routes.applications import router as applications_router
app.include_router(applications_router, prefix="/api/v1")

from app.api.routes.question_bank import router as question_bank_router
app.include_router(question_bank_router, prefix="/api/v1")

from app.api.routes.taxonomy import router as taxonomy_router
app.include_router(taxonomy_router, prefix="/api/v1")

from app.api.routes.interview_config import router as interview_config_router
app.include_router(interview_config_router, prefix="/api/v1")

from app.api.routes.templates import router as templates_router
app.include_router(templates_router, prefix="/api/v1")
