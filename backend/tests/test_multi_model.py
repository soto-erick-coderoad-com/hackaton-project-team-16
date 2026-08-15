"""Tests for multi-model AI provider architecture.

Covers:
- LLM Router task-based routing
- Fallback behavior
- Retry logic
- Provider adapters
- Configuration
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.infrastructure.ai.llm_router import LLMRouter
from app.infrastructure.ai.llm_models import (
    LLMTask,
    LLMProviderName,
    LLMUsage,
    LLMResponse,
    PROVIDER_CAPABILITIES,
)


# ===========================================================================
# LLM Router Tests
# ===========================================================================


class TestLLMRouter:
    """Tests for the LLM Router."""

    def _make_mock_provider(self, name: str, result: dict = None):
        """Create a mock LLMProvider."""
        provider = AsyncMock()
        provider.generate_structured = AsyncMock(return_value=result or {"answer": "test"})
        provider.generate_text = AsyncMock(return_value="test response")
        return provider

    @pytest.mark.asyncio
    async def test_default_provider_selection(self):
        """Router uses default provider when no task routing configured."""
        gemini = self._make_mock_provider("gemini")
        openai = self._make_mock_provider("openai")

        router = LLMRouter(
            providers={"gemini": gemini, "openai": openai},
            task_routing={},
            default_provider="gemini",
        )

        result = await router.generate_structured("test prompt", dict)
        assert result == {"answer": "test"}
        gemini.generate_structured.assert_called_once()
        openai.generate_structured.assert_not_called()

    @pytest.mark.asyncio
    async def test_task_specific_routing(self):
        """Router uses task-specific provider when configured."""
        gemini = self._make_mock_provider("gemini")
        anthropic = self._make_mock_provider("anthropic", {"question": "generated"})

        router = LLMRouter(
            providers={"gemini": gemini, "anthropic": anthropic},
            task_routing={"question_generation": "anthropic"},
            default_provider="gemini",
        )

        # Route to anthropic for question generation
        result = await router.for_task(LLMTask.QUESTION_GENERATION).generate_structured("gen question", dict)
        assert result == {"question": "generated"}
        anthropic.generate_structured.assert_called_once()
        gemini.generate_structured.assert_not_called()

    @pytest.mark.asyncio
    async def test_fallback_on_failure(self):
        """Router falls back to secondary provider on retryable failure."""
        gemini = self._make_mock_provider("gemini")
        gemini.generate_structured = AsyncMock(side_effect=ValueError("429 rate limit"))

        openai = self._make_mock_provider("openai", {"fallback": True})

        router = LLMRouter(
            providers={"gemini": gemini, "openai": openai},
            task_routing={},
            default_provider="gemini",
            fallback_provider="openai",
            fallback_enabled=True,
            max_retries=1,
        )

        result = await router.generate_structured("test", dict)
        assert result == {"fallback": True}
        openai.generate_structured.assert_called_once()

    @pytest.mark.asyncio
    async def test_no_fallback_on_non_retryable_error(self):
        """Router does NOT fallback on non-retryable (validation) errors."""
        gemini = self._make_mock_provider("gemini")
        gemini.generate_structured = AsyncMock(side_effect=ValueError("Invalid prompt format"))

        openai = self._make_mock_provider("openai")

        router = LLMRouter(
            providers={"gemini": gemini, "openai": openai},
            task_routing={},
            default_provider="gemini",
            fallback_provider="openai",
            fallback_enabled=True,
            max_retries=0,
        )

        with pytest.raises(ValueError, match="Invalid prompt"):
            await router.generate_structured("bad prompt", dict)

        # Fallback should NOT be called for validation errors
        openai.generate_structured.assert_not_called()

    @pytest.mark.asyncio
    async def test_retry_on_transient_error(self):
        """Router retries on transient errors before falling back."""
        call_count = 0

        async def flaky_generate(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise ValueError("503 service unavailable")
            return {"success": True}

        gemini = self._make_mock_provider("gemini")
        gemini.generate_structured = AsyncMock(side_effect=flaky_generate)

        router = LLMRouter(
            providers={"gemini": gemini},
            task_routing={},
            default_provider="gemini",
            max_retries=2,
        )

        result = await router.generate_structured("test", dict)
        assert result == {"success": True}
        assert call_count == 3  # 1 initial + 2 retries

    @pytest.mark.asyncio
    async def test_all_providers_fail(self):
        """Router raises error when all providers fail."""
        gemini = self._make_mock_provider("gemini")
        gemini.generate_structured = AsyncMock(side_effect=ValueError("429 rate limit"))

        openai = self._make_mock_provider("openai")
        openai.generate_structured = AsyncMock(side_effect=ValueError("429 rate limit"))

        router = LLMRouter(
            providers={"gemini": gemini, "openai": openai},
            task_routing={},
            default_provider="gemini",
            fallback_provider="openai",
            fallback_enabled=True,
            max_retries=0,
        )

        with pytest.raises(ValueError):
            await router.generate_structured("test", dict)

    @pytest.mark.asyncio
    async def test_generate_text_routing(self):
        """Router routes text generation through the same logic."""
        openai = self._make_mock_provider("openai")
        openai.generate_text = AsyncMock(return_value="hello from openai")

        router = LLMRouter(
            providers={"openai": openai},
            task_routing={},
            default_provider="openai",
        )

        result = await router.generate_text("say hi")
        assert result == "hello from openai"

    def test_active_providers(self):
        """Router reports configured providers."""
        router = LLMRouter(
            providers={"gemini": MagicMock(), "openai": MagicMock(), "anthropic": MagicMock()},
            task_routing={},
            default_provider="gemini",
        )
        assert set(router.active_providers) == {"gemini", "openai", "anthropic"}

    @pytest.mark.asyncio
    async def test_task_resets_after_call(self):
        """Task context resets after each call (no leaking between requests)."""
        gemini = self._make_mock_provider("gemini")
        anthropic = self._make_mock_provider("anthropic", {"from": "anthropic"})

        router = LLMRouter(
            providers={"gemini": gemini, "anthropic": anthropic},
            task_routing={"question_generation": "anthropic"},
            default_provider="gemini",
        )

        # First call with task
        await router.for_task(LLMTask.QUESTION_GENERATION).generate_structured("q", dict)
        anthropic.generate_structured.assert_called_once()

        # Second call without task should use default
        await router.generate_structured("default", dict)
        gemini.generate_structured.assert_called_once()


# ===========================================================================
# Provider Capability Tests
# ===========================================================================


class TestProviderCapabilities:
    """Tests for provider capability registry."""

    def test_all_providers_have_structured_output(self):
        for provider, caps in PROVIDER_CAPABILITIES.items():
            assert caps["structured_output"] is True, f"{provider} missing structured_output"

    def test_all_providers_have_streaming(self):
        for provider, caps in PROVIDER_CAPABILITIES.items():
            assert caps["streaming"] is True


# ===========================================================================
# Configuration Tests
# ===========================================================================


class TestMultiModelConfig:
    """Tests for multi-model configuration."""

    def test_settings_have_openai_fields(self):
        from app.core.config import Settings
        s = Settings(gemini_api_key="test")
        assert hasattr(s, "openai_api_key")
        assert hasattr(s, "openai_model")
        assert hasattr(s, "has_openai")

    def test_settings_have_anthropic_fields(self):
        from app.core.config import Settings
        s = Settings(gemini_api_key="test")
        assert hasattr(s, "anthropic_api_key")
        assert hasattr(s, "anthropic_model")
        assert hasattr(s, "has_anthropic")

    def test_settings_have_routing_fields(self):
        from app.core.config import Settings
        s = Settings(gemini_api_key="test")
        assert hasattr(s, "default_llm_provider")
        assert hasattr(s, "llm_fallback_enabled")
        assert hasattr(s, "llm_fallback_provider")
        assert hasattr(s, "llm_max_retries")
        assert hasattr(s, "llm_task_routing")

    def test_task_routing_parse(self):
        from app.core.config import Settings
        s = Settings(
            gemini_api_key="test",
            llm_task_routing='{"question_generation": "anthropic", "report_generation": "gemini"}',
        )
        routing = s.task_routing_config
        assert routing["question_generation"] == "anthropic"
        assert routing["report_generation"] == "gemini"

    def test_task_routing_empty(self):
        from app.core.config import Settings
        s = Settings(gemini_api_key="test", llm_task_routing="{}")
        assert s.task_routing_config == {}

    def test_has_openai_false_when_empty(self):
        from app.core.config import Settings
        s = Settings(gemini_api_key="test", openai_api_key="")
        assert s.has_openai is False

    def test_has_openai_true_when_set(self):
        from app.core.config import Settings
        s = Settings(gemini_api_key="test", openai_api_key="sk-test123")
        assert s.has_openai is True


# ===========================================================================
# Provider Import Tests
# ===========================================================================


class TestProviderImports:
    """Tests that provider adapters can be imported."""

    def test_import_openai_provider(self):
        from app.infrastructure.ai.openai_provider import OpenAILLMProvider
        assert OpenAILLMProvider is not None

    def test_import_anthropic_provider(self):
        from app.infrastructure.ai.anthropic_provider import AnthropicLLMProvider
        assert AnthropicLLMProvider is not None

    def test_import_gemini_provider(self):
        from app.infrastructure.ai.gemini_provider import GeminiLLMProvider
        assert GeminiLLMProvider is not None

    def test_import_llm_router(self):
        from app.infrastructure.ai.llm_router import LLMRouter
        assert LLMRouter is not None

    def test_import_llm_models(self):
        from app.infrastructure.ai.llm_models import LLMTask, LLMProviderName
        assert len(LLMTask) >= 10
        assert len(LLMProviderName) == 3


# ===========================================================================
# Integration: Router as LLMProvider
# ===========================================================================


class TestRouterAsLLMProvider:
    """Tests that the router satisfies the LLMProvider interface."""

    def test_router_is_llm_provider(self):
        from app.application.interfaces import LLMProvider
        router = LLMRouter(
            providers={"gemini": MagicMock()},
            task_routing={},
            default_provider="gemini",
        )
        assert isinstance(router, LLMProvider)
