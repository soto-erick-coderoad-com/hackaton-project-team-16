"""Voice session API routes."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.api.deps import get_voice_provider
from app.application.interfaces import VoiceProvider
from app.core.config import Settings, get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/voice", tags=["voice"])


class CreateVoiceSessionRequest(BaseModel):
    interview_id: str
    first_question: str | None = None
    candidate_name: str | None = None


class VoiceSessionResponse(BaseModel):
    session_id: str
    mode: str  # "voice" or "text"
    config: dict[str, Any] = {}


@router.post("/sessions", response_model=VoiceSessionResponse)
async def create_voice_session(
    request: CreateVoiceSessionRequest,
    voice: VoiceProvider = Depends(get_voice_provider),
    settings: Settings = Depends(get_settings),
) -> VoiceSessionResponse:
    """Create a voice session for the interview.

    If ElevenLabs is configured, creates a real voice session.
    Otherwise, returns a text-mode fallback configuration.
    """
    try:
        # Build agent configuration with interview context
        agent_config = {}
        if request.first_question:
            agent_config["agent_overrides"] = {
                "prompt": {
                    "prompt": (
                        f"You are conducting a technical interview. "
                        f"Start by asking: {request.first_question}"
                    )
                }
            }

        session_id = await voice.create_session(agent_config)
        session_config = await voice.get_session_config(session_id)

        mode = "voice" if settings.has_elevenlabs else "text"

        logger.info(
            "voice_session_created",
            interview_id=request.interview_id,
            mode=mode,
            session_id=session_id,
        )

        return VoiceSessionResponse(
            session_id=session_id,
            mode=mode,
            config=session_config,
        )

    except Exception as e:
        logger.error("voice_session_creation_failed", error=str(e))
        # Fall back to text mode
        return VoiceSessionResponse(
            session_id="text-fallback",
            mode="text",
            config={"message": "Voice mode unavailable. Using text-based interview."},
        )


@router.get("/sessions/{session_id}/transcript")
async def get_session_transcript(
    session_id: str,
    voice: VoiceProvider = Depends(get_voice_provider),
) -> dict[str, Any]:
    """Get the transcript from a voice session."""
    try:
        transcript = await voice.get_transcript(session_id)
        return {"transcript": transcript}
    except Exception as e:
        logger.warning("transcript_retrieval_failed", session_id=session_id, error=str(e))
        return {"transcript": []}


@router.post("/sessions/{session_id}/end")
async def end_voice_session(
    session_id: str,
    voice: VoiceProvider = Depends(get_voice_provider),
) -> dict[str, str]:
    """End a voice session."""
    await voice.end_session(session_id)
    return {"status": "ended"}


@router.get("/config")
async def get_voice_config(
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    """Get voice configuration for the frontend.

    Returns whether voice mode is available and the agent ID
    (safe to expose to frontend - it's needed for the widget).
    """
    return {
        "voice_enabled": settings.has_elevenlabs,
        "agent_id": settings.elevenlabs_agent_id if settings.has_elevenlabs else None,
        "mode": "voice" if settings.has_elevenlabs else "text",
    }
