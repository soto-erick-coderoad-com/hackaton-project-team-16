"""Deepgram Speech-to-Text provider implementation."""

from __future__ import annotations

from typing import Any

import httpx

from app.application.interfaces import SpeechToTextProvider
from app.core.config import Settings
from app.core.logging import get_logger

logger = get_logger(__name__)

DEEPGRAM_API_URL = "https://api.deepgram.com/v1/listen"


class DeepgramSpeechToTextProvider(SpeechToTextProvider):
    """Deepgram implementation for speech-to-text transcription.

    Supports both batch (file upload) and streaming modes.
    Deepgram handles HEARING — converting candidate audio to text.
    """

    def __init__(self, settings: Settings):
        self._api_key = settings.deepgram_api_key
        self._timeout = 30.0

    async def transcribe(self, audio_data: bytes, mime_type: str = "audio/webm") -> str:
        """Transcribe audio data to text using Deepgram's batch API.

        Args:
            audio_data: Raw audio bytes.
            mime_type: Audio MIME type (e.g., audio/webm, audio/wav).

        Returns:
            Transcribed text string.
        """
        if not audio_data:
            return ""

        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.post(
                    DEEPGRAM_API_URL,
                    headers={
                        "Authorization": f"Token {self._api_key}",
                        "Content-Type": mime_type,
                    },
                    params={
                        "model": "nova-2",
                        "language": "en",
                        "smart_format": "true",
                        "punctuate": "true",
                        "diarize": "false",
                        "utterances": "false",
                        "detect_language": "false",
                    },
                    content=audio_data,
                )
                response.raise_for_status()
                data = response.json()

            # Extract transcript from response
            transcript = self._extract_transcript(data)
            logger.info(
                "deepgram_transcription_complete",
                audio_size=len(audio_data),
                transcript_length=len(transcript),
            )
            return transcript

        except httpx.HTTPStatusError as e:
            logger.error(
                "deepgram_api_error",
                status_code=e.response.status_code,
                detail=e.response.text[:200],
            )
            raise ValueError(f"Deepgram transcription failed: HTTP {e.response.status_code}")
        except httpx.TimeoutException:
            logger.error("deepgram_timeout")
            raise ValueError("Deepgram transcription timed out")
        except Exception as e:
            logger.error("deepgram_error", error=str(e))
            raise ValueError(f"Deepgram transcription error: {str(e)}")

    async def create_streaming_session(self, config: dict[str, Any] | None = None) -> Any:
        """Create a streaming transcription session configuration.

        Returns connection parameters for WebSocket-based streaming.
        The actual WebSocket connection is managed at the API layer.
        """
        params = {
            "model": "nova-2",
            "language": "en",
            "smart_format": "true",
            "punctuate": "true",
            "interim_results": "true",
            "vad_events": "true",
            "endpointing": "300",
        }

        if config:
            params.update(config)

        return {
            "url": "wss://api.deepgram.com/v1/listen",
            "headers": {"Authorization": f"Token {self._api_key}"},
            "params": params,
        }

    def _extract_transcript(self, response_data: dict) -> str:
        """Extract the final transcript from Deepgram's response structure."""
        try:
            results = response_data.get("results", {})
            channels = results.get("channels", [])
            if not channels:
                return ""

            alternatives = channels[0].get("alternatives", [])
            if not alternatives:
                return ""

            transcript = alternatives[0].get("transcript", "")
            return transcript.strip()
        except (KeyError, IndexError):
            return ""
