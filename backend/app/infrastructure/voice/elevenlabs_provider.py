"""ElevenLabs voice provider implementation."""

from typing import Any

from app.application.interfaces import VoiceProvider
from app.core.config import Settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class ElevenLabsVoiceProvider(VoiceProvider):
    """ElevenLabs Conversational AI voice provider."""

    def __init__(self, settings: Settings):
        self._api_key = settings.elevenlabs_api_key
        self._agent_id = settings.elevenlabs_agent_id

    async def create_session(self, config: dict[str, Any]) -> str:
        """Create an ElevenLabs conversation session."""
        import httpx

        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://api.elevenlabs.io/v1/convai/conversations",
                headers={
                    "xi-api-key": self._api_key,
                    "Content-Type": "application/json",
                },
                json={
                    "agent_id": self._agent_id,
                    "agent_overrides": config.get("agent_overrides", {}),
                },
            )
            response.raise_for_status()
            data = response.json()
            logger.info("elevenlabs_session_created", session_id=data.get("conversation_id"))
            return data.get("conversation_id", "")

    async def get_session_config(self, session_id: str) -> dict[str, Any]:
        """Get client configuration for the voice session."""
        return {
            "agent_id": self._agent_id,
            "conversation_id": session_id,
            "api_key": self._api_key,  # For signed URL generation
        }

    async def end_session(self, session_id: str) -> None:
        """End an ElevenLabs conversation session."""
        logger.info("elevenlabs_session_ended", session_id=session_id)

    async def get_transcript(self, session_id: str) -> list[dict[str, str]]:
        """Get the transcript from an ElevenLabs conversation."""
        import httpx

        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"https://api.elevenlabs.io/v1/convai/conversations/{session_id}",
                headers={"xi-api-key": self._api_key},
            )
            response.raise_for_status()
            data = response.json()
            transcript = data.get("transcript", [])
            return [
                {"role": entry.get("role", ""), "text": entry.get("message", "")}
                for entry in transcript
            ]
