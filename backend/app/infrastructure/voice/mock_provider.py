"""Mock voice provider for development mode."""

import uuid
from typing import Any

from app.application.interfaces import VoiceProvider
from app.core.logging import get_logger

logger = get_logger(__name__)


class MockVoiceProvider(VoiceProvider):
    """Mock voice provider that simulates voice interactions."""

    def __init__(self):
        self._sessions: dict[str, dict] = {}

    async def create_session(self, config: dict[str, Any]) -> str:
        """Create a mock voice session."""
        session_id = str(uuid.uuid4())
        self._sessions[session_id] = {
            "config": config,
            "transcript": [],
            "status": "active",
        }
        logger.info("mock_voice_session_created", session_id=session_id)
        return session_id

    async def get_session_config(self, session_id: str) -> dict[str, Any]:
        """Return mock session configuration for text-based fallback."""
        return {
            "session_id": session_id,
            "mode": "text",
            "message": "Voice mode unavailable. Using text-based interview mode.",
        }

    async def end_session(self, session_id: str) -> None:
        """End a mock session."""
        if session_id in self._sessions:
            self._sessions[session_id]["status"] = "ended"
        logger.info("mock_voice_session_ended", session_id=session_id)

    async def get_transcript(self, session_id: str) -> list[dict[str, str]]:
        """Return mock transcript."""
        if session_id in self._sessions:
            return self._sessions[session_id].get("transcript", [])
        return []
