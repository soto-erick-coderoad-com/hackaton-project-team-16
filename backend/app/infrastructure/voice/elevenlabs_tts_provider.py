"""ElevenLabs Text-to-Speech provider implementation.

This is the TTS-only provider (separate from the legacy session-based provider).
ElevenLabs handles SPEAKING — converting AI-generated text to natural audio.
"""

from __future__ import annotations

from typing import Any

import httpx

from app.application.interfaces import TextToSpeechProvider
from app.core.config import Settings
from app.core.logging import get_logger

logger = get_logger(__name__)

ELEVENLABS_TTS_URL = "https://api.elevenlabs.io/v1/text-to-speech"
ELEVENLABS_VOICES_URL = "https://api.elevenlabs.io/v1/voices"

# Default professional interviewer voice
DEFAULT_VOICE_ID = "onwK4e9ZLuTAKqWW03F9"  # Daniel - Steady Broadcaster (premade, works on free tier)


class ElevenLabsTextToSpeechProvider(TextToSpeechProvider):
    """ElevenLabs implementation for text-to-speech synthesis.

    Converts interview questions and AI responses into natural speech audio
    that the candidate hears during the voice interview.
    Supports male/female voice gender preference via configurable voice IDs.
    """

    def __init__(self, settings: Settings):
        self._api_key = settings.elevenlabs_api_key
        self._timeout = 30.0
        self._default_voice_id = DEFAULT_VOICE_ID
        self._voice_female_id = settings.voice_female_id
        self._voice_male_id = settings.voice_male_id

    def get_voice_id_for_gender(self, gender: str) -> str:
        """Map voice gender preference to ElevenLabs voice ID."""
        if gender and gender.lower() == "male":
            return self._voice_male_id
        elif gender and gender.lower() == "female":
            return self._voice_female_id
        return self._default_voice_id

    async def synthesize(self, text: str, voice_id: str | None = None) -> bytes:
        """Convert text to speech audio bytes.

        Args:
            text: The text to convert to speech.
            voice_id: Optional ElevenLabs voice ID. Uses default if not specified.

        Returns:
            Audio bytes (mp3 format).
        """
        if not text:
            return b""

        selected_voice = voice_id or self._default_voice_id
        url = f"{ELEVENLABS_TTS_URL}/{selected_voice}"

        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.post(
                    url,
                    headers={
                        "xi-api-key": self._api_key,
                        "Content-Type": "application/json",
                        "Accept": "audio/mpeg",
                    },
                    json={
                        "text": text,
                        "model_id": "eleven_multilingual_v2",
                        "voice_settings": {
                            "stability": 0.6,
                            "similarity_boost": 0.75,
                            "style": 0.2,
                            "use_speaker_boost": True,
                        },
                    },
                )
                response.raise_for_status()

            audio_bytes = response.content
            logger.info(
                "elevenlabs_tts_complete",
                text_length=len(text),
                audio_size=len(audio_bytes),
                voice_id=selected_voice,
            )
            return audio_bytes

        except httpx.HTTPStatusError as e:
            logger.error(
                "elevenlabs_tts_error",
                status_code=e.response.status_code,
                detail=e.response.text[:200],
            )
            raise ValueError(f"ElevenLabs TTS failed: HTTP {e.response.status_code}")
        except httpx.TimeoutException:
            logger.error("elevenlabs_tts_timeout")
            raise ValueError("ElevenLabs TTS timed out")
        except Exception as e:
            logger.error("elevenlabs_tts_error", error=str(e))
            raise ValueError(f"ElevenLabs TTS error: {str(e)}")

    async def get_available_voices(self) -> list[dict[str, str]]:
        """List available ElevenLabs voices."""
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.get(
                    ELEVENLABS_VOICES_URL,
                    headers={"xi-api-key": self._api_key},
                )
                response.raise_for_status()
                data = response.json()

            voices = []
            for voice in data.get("voices", []):
                voices.append({
                    "id": voice.get("voice_id", ""),
                    "name": voice.get("name", ""),
                    "category": voice.get("category", ""),
                    "description": voice.get("labels", {}).get("description", ""),
                })
            return voices

        except Exception as e:
            logger.warning("elevenlabs_voices_error", error=str(e))
            return [
                {"id": DEFAULT_VOICE_ID, "name": "Rachel", "category": "premade", "description": "Professional"}
            ]
