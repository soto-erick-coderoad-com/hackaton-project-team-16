"""Voice session provider - orchestrates STT + Interview Agent + TTS for a complete voice interview."""

from __future__ import annotations

import uuid
from typing import Any
from uuid import UUID

from app.application.interfaces import (
    SpeechToTextProvider,
    TextToSpeechProvider,
    VoiceSessionProvider,
)
from app.core.logging import get_logger

logger = get_logger(__name__)


class DirectVoiceSessionProvider(VoiceSessionProvider):
    """Direct voice session management without external orchestration (Flowise/n8n).

    This provider directly coordinates:
    - Deepgram (STT) for hearing the candidate
    - Interview Agent (Gemini + ADK) for thinking
    - ElevenLabs (TTS) for speaking back

    Architecture:
        Candidate mic → Deepgram STT → Transcript → Interview Agent → Response text → ElevenLabs TTS → Audio → Candidate
    """

    def __init__(self, stt: SpeechToTextProvider, tts: TextToSpeechProvider):
        self._stt = stt
        self._tts = tts
        self._sessions: dict[str, dict[str, Any]] = {}

    async def start_session(self, interview_id: UUID, config: dict[str, Any] | None = None) -> str:
        """Start a new voice interview session."""
        session_id = str(uuid.uuid4())

        self._sessions[session_id] = {
            "interview_id": str(interview_id),
            "status": "active",
            "transcript": [],
            "question_count": 0,
            "config": config or {},
        }

        logger.info(
            "voice_session_started",
            session_id=session_id,
            interview_id=str(interview_id),
        )
        return session_id

    async def end_session(self, session_id: str) -> None:
        """End an active voice session."""
        if session_id in self._sessions:
            self._sessions[session_id]["status"] = "ended"
            logger.info("voice_session_ended", session_id=session_id)

    async def get_session_state(self, session_id: str) -> dict[str, Any]:
        """Get the current state of a voice session."""
        session = self._sessions.get(session_id)
        if session is None:
            return {"status": "not_found"}
        return {
            "session_id": session_id,
            "status": session["status"],
            "interview_id": session["interview_id"],
            "question_count": session["question_count"],
            "transcript_length": len(session["transcript"]),
        }

    async def process_audio(self, session_id: str, audio_data: bytes, mime_type: str = "audio/webm") -> dict[str, Any]:
        """Process incoming audio from the candidate.

        Pipeline:
            1. Deepgram transcribes audio → text
            2. Return the transcript for the interview agent to process

        Returns:
            dict with transcript text and metadata
        """
        session = self._sessions.get(session_id)
        if session is None:
            raise ValueError("Voice session not found")

        # Step 1: Deepgram STT
        transcript = await self._stt.transcribe(audio_data, mime_type)

        if transcript:
            session["transcript"].append({
                "role": "candidate",
                "text": transcript,
            })

        return {
            "transcript": transcript,
            "is_final": True,
        }

    async def synthesize_response(self, session_id: str, text: str, voice_id: str | None = None) -> bytes:
        """Convert interview agent's response to speech.

        Pipeline:
            Interview Agent text → ElevenLabs TTS → Audio bytes

        Returns:
            Audio bytes to send to the candidate.
        """
        session = self._sessions.get(session_id)
        if session is None:
            raise ValueError("Voice session not found")

        # ElevenLabs TTS
        audio = await self._tts.synthesize(text, voice_id)

        session["transcript"].append({
            "role": "interviewer",
            "text": text,
        })
        session["question_count"] += 1

        return audio

    async def get_streaming_config(self, session_id: str) -> dict[str, Any]:
        """Get configuration for real-time WebSocket streaming.

        Returns Deepgram WebSocket connection parameters for the frontend
        to stream audio directly.
        """
        session = self._sessions.get(session_id)
        if session is None:
            raise ValueError("Voice session not found")

        stt_config = await self._stt.create_streaming_session()
        return {
            "session_id": session_id,
            "stt": stt_config,
            "status": "ready",
        }
