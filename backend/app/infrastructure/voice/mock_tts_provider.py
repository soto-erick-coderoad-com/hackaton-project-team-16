"""Mock Text-to-Speech provider for local development without ElevenLabs credentials."""

from __future__ import annotations

import struct
from typing import Any

from app.application.interfaces import TextToSpeechProvider
from app.core.logging import get_logger

logger = get_logger(__name__)


class MockTextToSpeechProvider(TextToSpeechProvider):
    """Mock TTS provider that returns minimal valid audio.

    Used during local development when ElevenLabs credentials are not available.
    Returns a short silent WAV file to keep the pipeline functional.
    """

    async def synthesize(self, text: str, voice_id: str | None = None) -> bytes:
        """Return a minimal silent WAV audio file.

        The frontend should handle mock audio gracefully (e.g., display text instead).
        """
        logger.info("mock_tts_synthesize", text_length=len(text), voice_id=voice_id)

        if not text:
            return b""

        # Generate a minimal valid WAV with silence proportional to text length
        # ~150ms of silence per word
        words = len(text.split())
        duration_samples = max(8000, words * 1200)  # 8kHz, ~150ms per word
        return self._generate_silent_wav(duration_samples)

    async def get_available_voices(self) -> list[dict[str, str]]:
        """Return mock voice list."""
        return [
            {"id": "mock-interviewer", "name": "Mock Interviewer", "category": "mock", "description": "Development voice"},
            {"id": "mock-professional", "name": "Mock Professional", "category": "mock", "description": "Professional tone"},
        ]

    def _generate_silent_wav(self, num_samples: int) -> bytes:
        """Generate a minimal valid WAV file with silence."""
        sample_rate = 8000
        bits_per_sample = 16
        num_channels = 1
        byte_rate = sample_rate * num_channels * bits_per_sample // 8
        block_align = num_channels * bits_per_sample // 8
        data_size = num_samples * block_align
        file_size = 36 + data_size

        # WAV header
        header = struct.pack(
            "<4sI4s4sIHHIIHH4sI",
            b"RIFF",
            file_size,
            b"WAVE",
            b"fmt ",
            16,  # chunk size
            1,  # PCM format
            num_channels,
            sample_rate,
            byte_rate,
            block_align,
            bits_per_sample,
            b"data",
            data_size,
        )

        # Silent audio data (zeros)
        audio_data = b"\x00" * data_size

        return header + audio_data
