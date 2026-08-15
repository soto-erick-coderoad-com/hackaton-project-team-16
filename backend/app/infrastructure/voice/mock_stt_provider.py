"""Mock Speech-to-Text provider for local development without Deepgram credentials."""

from __future__ import annotations

from typing import Any

from app.application.interfaces import SpeechToTextProvider
from app.core.logging import get_logger

logger = get_logger(__name__)


class MockSpeechToTextProvider(SpeechToTextProvider):
    """Mock STT provider that returns simulated transcriptions.

    Used during local development when Deepgram credentials are not available.
    The business logic remains identical — only the transcription is mocked.
    """

    async def transcribe(self, audio_data: bytes, mime_type: str = "audio/webm") -> str:
        """Return a simulated transcript based on audio length."""
        logger.info("mock_stt_transcribe", audio_size=len(audio_data), mime_type=mime_type)

        if not audio_data or len(audio_data) < 100:
            return ""

        # Simulate different response lengths based on audio size
        audio_kb = len(audio_data) / 1024

        if audio_kb < 10:
            return "Yes, I have experience with that technology."
        elif audio_kb < 50:
            return (
                "I have about three years of experience working with Playwright "
                "for end-to-end testing. I built a testing framework from scratch "
                "that included page objects, custom fixtures, and parallel execution."
            )
        else:
            return (
                "In my previous role, I designed and implemented a comprehensive "
                "automation framework using Playwright with TypeScript. The framework "
                "supported parallel execution across multiple browsers, included a "
                "custom reporting system, and integrated with our CI/CD pipeline "
                "through GitHub Actions. I also mentored two junior QA engineers "
                "on test design patterns and helped reduce our regression cycle "
                "from four hours to forty-five minutes."
            )

    async def create_streaming_session(self, config: dict[str, Any] | None = None) -> Any:
        """Return mock streaming session configuration."""
        logger.info("mock_stt_streaming_session_created")
        return {
            "url": "ws://localhost:8000/ws/mock-stt",
            "headers": {},
            "params": {"mock": "true"},
        }
