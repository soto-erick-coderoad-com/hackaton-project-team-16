from __future__ import annotations
"""Application interfaces (ports) - dependency inversion abstractions."""

from abc import ABC, abstractmethod
from typing import Any
from uuid import UUID

from app.domain.entities.interview import (
    CandidateProfile,
    InterviewQuestion,
    InterviewReport,
    InterviewState,
    JobRequirementProfile,
    SkillGapAnalysis,
)


class LLMProvider(ABC):
    """Abstraction for language model interactions."""

    @abstractmethod
    async def generate_structured(
        self, prompt: str, response_schema: type, context: dict[str, Any] | None = None
    ) -> Any:
        """Generate structured output from a prompt."""
        ...

    @abstractmethod
    async def generate_text(self, prompt: str, context: dict[str, Any] | None = None) -> str:
        """Generate free-form text from a prompt."""
        ...


class VoiceProvider(ABC):
    """Abstraction for voice/speech interactions (legacy - full session)."""

    @abstractmethod
    async def create_session(self, config: dict[str, Any]) -> str:
        """Create a voice session. Returns session ID."""
        ...

    @abstractmethod
    async def get_session_config(self, session_id: str) -> dict[str, Any]:
        """Get configuration for client-side voice session."""
        ...

    @abstractmethod
    async def end_session(self, session_id: str) -> None:
        """End a voice session."""
        ...

    @abstractmethod
    async def get_transcript(self, session_id: str) -> list[dict[str, str]]:
        """Get transcript from a voice session."""
        ...


class SpeechToTextProvider(ABC):
    """Abstraction for speech-to-text (STT) services."""

    @abstractmethod
    async def transcribe(self, audio_data: bytes, mime_type: str = "audio/webm") -> str:
        """Transcribe audio data to text (batch/file mode)."""
        ...

    @abstractmethod
    async def create_streaming_session(self, config: dict[str, Any] | None = None) -> Any:
        """Create a streaming transcription session for real-time audio."""
        ...


class TextToSpeechProvider(ABC):
    """Abstraction for text-to-speech (TTS) services."""

    @abstractmethod
    async def synthesize(self, text: str, voice_id: str | None = None) -> bytes:
        """Convert text to audio bytes."""
        ...

    @abstractmethod
    async def get_available_voices(self) -> list[dict[str, str]]:
        """List available voice options."""
        ...


class VoiceSessionProvider(ABC):
    """Abstraction for managing a complete voice interview session."""

    @abstractmethod
    async def start_session(self, interview_id: UUID, config: dict[str, Any] | None = None) -> str:
        """Start a voice session for an interview. Returns session ID."""
        ...

    @abstractmethod
    async def end_session(self, session_id: str) -> None:
        """End an active voice session."""
        ...

    @abstractmethod
    async def get_session_state(self, session_id: str) -> dict[str, Any]:
        """Get the current state of a voice session."""
        ...


class JobDescriptionProvider(ABC):
    """Abstraction for fetching job descriptions from ATS platforms."""

    @abstractmethod
    async def fetch(self, url: str) -> dict[str, Any]:
        """Fetch and parse a job description from the given URL.

        Returns a normalized dict with:
        - title: str
        - raw_text: str
        - responsibilities: list[str]
        - required_skills: list[str]
        - preferred_skills: list[str]
        - experience_requirements: str
        - seniority: str
        - location: str
        """
        ...

    @abstractmethod
    def supports(self, url: str) -> bool:
        """Check if this provider supports the given URL."""
        ...


class EmbeddingProvider(ABC):
    """Abstraction for text embedding generation."""

    @abstractmethod
    async def embed(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for a list of texts."""
        ...


class VectorStore(ABC):
    """Abstraction for vector database operations."""

    @abstractmethod
    async def add_documents(
        self, collection: str, documents: list[str], metadatas: list[dict], ids: list[str]
    ) -> None:
        """Add documents to a collection."""
        ...

    @abstractmethod
    async def search(
        self, collection: str, query: str, n_results: int = 5
    ) -> list[dict[str, Any]]:
        """Search for similar documents."""
        ...

    @abstractmethod
    async def delete(self, collection: str, ids: list[str]) -> None:
        """Delete documents from a collection."""
        ...


class DocumentParser(ABC):
    """Abstraction for document parsing."""

    @abstractmethod
    async def parse(self, file_content: bytes, filename: str, content_type: str) -> str:
        """Parse a document and return normalized text."""
        ...

    @abstractmethod
    def supports(self, content_type: str) -> bool:
        """Check if this parser supports the given content type."""
        ...


class ObservabilityProvider(ABC):
    """Abstraction for observability/tracing."""

    @abstractmethod
    def trace(self, name: str, metadata: dict[str, Any] | None = None) -> Any:
        """Create a trace context."""
        ...

    @abstractmethod
    def span(self, name: str, trace_id: str | None = None, metadata: dict[str, Any] | None = None) -> Any:
        """Create a span within a trace."""
        ...

    @abstractmethod
    def log_generation(
        self,
        name: str,
        model: str,
        input_data: Any,
        output_data: Any,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        """Log a generation event."""
        ...


class InterviewRepository(ABC):
    """Abstraction for interview data persistence."""

    @abstractmethod
    async def create(self, data: dict[str, Any]) -> dict[str, Any]:
        ...

    @abstractmethod
    async def get_by_id(self, interview_id: UUID) -> dict[str, Any] | None:
        ...

    @abstractmethod
    async def update(self, interview_id: UUID, data: dict[str, Any]) -> dict[str, Any]:
        ...

    @abstractmethod
    async def list_all(self, limit: int = 50, offset: int = 0) -> list[dict[str, Any]]:
        ...

    @abstractmethod
    async def list_by_recruiter(self, recruiter_id: UUID, limit: int = 50, offset: int = 0) -> list[dict[str, Any]]:
        ...

    @abstractmethod
    async def list_by_candidate_user(self, user_id: UUID, limit: int = 50, offset: int = 0) -> list[dict[str, Any]]:
        ...

    @abstractmethod
    async def save_questions(self, interview_id: UUID, questions: list[dict]) -> None:
        ...

    @abstractmethod
    async def save_answer(self, interview_id: UUID, answer: dict) -> None:
        ...

    @abstractmethod
    async def save_evaluation(self, interview_id: UUID, evaluation: dict) -> None:
        ...

    @abstractmethod
    async def save_report(self, interview_id: UUID, report: dict) -> None:
        ...

    @abstractmethod
    async def get_report(self, interview_id: UUID) -> dict[str, Any] | None:
        ...
