"""API dependency injection."""

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.interfaces import (
    DocumentParser,
    InterviewRepository,
    JobDescriptionProvider,
    LLMProvider,
    ObservabilityProvider,
    SpeechToTextProvider,
    TextToSpeechProvider,
    VectorStore,
    VoiceProvider,
)
from app.core.config import Settings, get_settings
from app.infrastructure.database.session import get_db
from app.infrastructure.repositories.interview_repository import SQLAlchemyInterviewRepository


async def get_interview_repository(
    session: AsyncSession = Depends(get_db),
) -> InterviewRepository:
    return SQLAlchemyInterviewRepository(session)


def get_llm_provider(settings: Settings = Depends(get_settings)) -> LLMProvider:
    """Get the LLM provider - uses LLMRouter when multiple providers are available."""
    from app.infrastructure.ai.llm_router import LLMRouter

    providers: dict[str, LLMProvider] = {}

    # Always include Gemini if available
    if settings.has_gemini:
        from app.infrastructure.ai.gemini_provider import GeminiLLMProvider
        providers["gemini"] = GeminiLLMProvider(settings)

    # Add OpenAI if configured
    if settings.has_openai:
        from app.infrastructure.ai.openai_provider import OpenAILLMProvider
        providers["openai"] = OpenAILLMProvider(
            api_key=settings.openai_api_key,
            model=settings.openai_model,
        )

    # Add Anthropic if configured
    if settings.has_anthropic:
        from app.infrastructure.ai.anthropic_provider import AnthropicLLMProvider
        providers["anthropic"] = AnthropicLLMProvider(
            api_key=settings.anthropic_api_key,
            model=settings.anthropic_model,
        )

    # If only one provider (or no extra providers), use it directly for simplicity
    if len(providers) <= 1:
        if providers:
            return next(iter(providers.values()))
        # Fallback to mock
        from app.infrastructure.ai.mock_provider import MockLLMProvider
        return MockLLMProvider()

    # Multiple providers available - use the router
    return LLMRouter(
        providers=providers,
        task_routing=settings.task_routing_config,
        default_provider=settings.default_llm_provider,
        fallback_provider=settings.llm_fallback_provider if settings.llm_fallback_enabled else None,
        fallback_enabled=settings.llm_fallback_enabled,
        max_retries=settings.llm_max_retries,
    )


def get_voice_provider(settings: Settings = Depends(get_settings)) -> VoiceProvider:
    if settings.has_elevenlabs:
        from app.infrastructure.voice.elevenlabs_provider import ElevenLabsVoiceProvider
        return ElevenLabsVoiceProvider(settings)
    else:
        from app.infrastructure.voice.mock_provider import MockVoiceProvider
        return MockVoiceProvider()


def get_stt_provider(settings: Settings = Depends(get_settings)) -> SpeechToTextProvider:
    if settings.stt_provider == "deepgram" and settings.has_deepgram:
        from app.infrastructure.voice.deepgram_provider import DeepgramSpeechToTextProvider
        return DeepgramSpeechToTextProvider(settings)
    else:
        from app.infrastructure.voice.mock_stt_provider import MockSpeechToTextProvider
        return MockSpeechToTextProvider()


def get_tts_provider(settings: Settings = Depends(get_settings)) -> TextToSpeechProvider:
    if settings.tts_provider == "elevenlabs" and settings.has_elevenlabs:
        from app.infrastructure.voice.elevenlabs_tts_provider import ElevenLabsTextToSpeechProvider
        return ElevenLabsTextToSpeechProvider(settings)
    else:
        from app.infrastructure.voice.mock_tts_provider import MockTextToSpeechProvider
        return MockTextToSpeechProvider()


def get_job_description_provider(settings: Settings = Depends(get_settings)) -> JobDescriptionProvider:
    if settings.greenhouse_base_url and settings.environment.value != "test":
        from app.infrastructure.jobs.greenhouse_provider import GreenhouseJobDescriptionProvider
        return GreenhouseJobDescriptionProvider(settings)
    else:
        from app.infrastructure.jobs.mock_provider import MockJobDescriptionProvider
        return MockJobDescriptionProvider()


def get_document_parser() -> DocumentParser:
    from app.infrastructure.document.pdf_parser import PDFDocumentParser
    return PDFDocumentParser()


def get_observability_provider(settings: Settings = Depends(get_settings)) -> ObservabilityProvider:
    if settings.has_langfuse:
        from app.infrastructure.observability.langfuse_provider import LangfuseObservabilityProvider
        return LangfuseObservabilityProvider(settings)
    else:
        from app.infrastructure.observability.local_provider import LocalObservabilityProvider
        return LocalObservabilityProvider()


def get_vector_store(settings: Settings = Depends(get_settings)) -> VectorStore:
    from app.infrastructure.vector_store.chroma_provider import ChromaVectorStore
    return ChromaVectorStore(settings)
