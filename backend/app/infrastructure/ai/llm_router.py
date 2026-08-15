"""LLM Router - task-based model selection with fallback and retry.

Architecture:
    Agent -> LLMRouter -> Provider (Gemini | OpenAI | Anthropic)

The router:
1. Selects the provider based on task configuration
2. Handles retries with exponential backoff
3. Falls back to alternative providers on transient failures
4. Tracks provider/model/usage for observability
"""

from __future__ import annotations

import asyncio
import time
from typing import Any, Optional

from app.application.interfaces import LLMProvider
from app.core.logging import get_logger
from app.infrastructure.ai.llm_models import (
    LLMProviderName,
    LLMResponse,
    LLMTask,
    LLMUsage,
)

logger = get_logger(__name__)


class LLMRouter(LLMProvider):
    """Routes LLM requests to the appropriate provider based on task configuration.

    Implements the LLMProvider interface so it can be used as a drop-in replacement
    wherever LLMProvider is expected (all existing agents work unchanged).
    """

    def __init__(
        self,
        providers: dict[str, LLMProvider],
        task_routing: dict[str, str],
        default_provider: str = "gemini",
        fallback_provider: Optional[str] = None,
        fallback_enabled: bool = False,
        max_retries: int = 2,
    ):
        """Initialize the LLM Router.

        Args:
            providers: Map of provider name -> LLMProvider instance
            task_routing: Map of task name -> provider name
            default_provider: Default provider when no task-specific route exists
            fallback_provider: Provider to use when primary fails
            fallback_enabled: Whether to attempt fallback on failure
            max_retries: Maximum retry attempts per provider
        """
        self._providers = providers
        self._task_routing = task_routing
        self._default_provider = default_provider
        self._fallback_provider = fallback_provider
        self._fallback_enabled = fallback_enabled
        self._max_retries = max_retries
        self._current_task: Optional[str] = None

    def for_task(self, task: LLMTask) -> "LLMRouter":
        """Set the current task context for routing. Returns self for chaining."""
        self._current_task = task.value
        return self

    def _get_provider_for_task(self, task: Optional[str] = None) -> tuple[str, LLMProvider]:
        """Select the appropriate provider for the given task."""
        task_key = task or self._current_task or "general"

        # Check task-specific routing
        provider_name = self._task_routing.get(task_key, self._default_provider)

        # Verify provider exists
        if provider_name not in self._providers:
            provider_name = self._default_provider

        provider = self._providers.get(provider_name)
        if provider is None:
            # Fall back to any available provider
            provider_name = next(iter(self._providers))
            provider = self._providers[provider_name]

        return provider_name, provider

    async def generate_structured(
        self, prompt: str, response_schema: type, context: dict[str, Any] | None = None
    ) -> Any:
        """Generate structured output with routing, retry, and fallback."""
        task = self._current_task
        provider_name, provider = self._get_provider_for_task(task)

        start_time = time.time()
        last_error = None
        retry_count = 0

        # Try primary provider with retries
        for attempt in range(self._max_retries + 1):
            try:
                result = await provider.generate_structured(prompt, response_schema, context)

                latency_ms = (time.time() - start_time) * 1000
                logger.info(
                    "llm_router_success",
                    provider=provider_name,
                    task=task,
                    latency_ms=round(latency_ms, 1),
                    retry_count=retry_count,
                )
                self._current_task = None  # Reset after use
                return result

            except Exception as e:
                last_error = e
                retry_count += 1

                if not self._is_retryable_error(e):
                    break

                if attempt < self._max_retries:
                    wait = (2 ** attempt) * 0.5  # Exponential backoff: 0.5s, 1s, 2s
                    logger.warning(
                        "llm_router_retry",
                        provider=provider_name,
                        attempt=attempt + 1,
                        wait_seconds=wait,
                        error=str(e)[:100],
                    )
                    await asyncio.sleep(wait)

        # Try fallback provider
        if self._fallback_enabled and self._fallback_provider and self._is_retryable_error(last_error):
            fallback_name = self._fallback_provider
            fallback = self._providers.get(fallback_name)

            if fallback and fallback_name != provider_name:
                try:
                    logger.info(
                        "llm_router_fallback",
                        primary=provider_name,
                        fallback=fallback_name,
                        task=task,
                    )
                    result = await fallback.generate_structured(prompt, response_schema, context)

                    latency_ms = (time.time() - start_time) * 1000
                    logger.info(
                        "llm_router_fallback_success",
                        fallback=fallback_name,
                        task=task,
                        latency_ms=round(latency_ms, 1),
                    )
                    self._current_task = None
                    return result

                except Exception as fallback_error:
                    logger.error(
                        "llm_router_fallback_failed",
                        fallback=fallback_name,
                        error=str(fallback_error)[:100],
                    )

        # All attempts failed
        self._current_task = None
        logger.error(
            "llm_router_all_failed",
            primary=provider_name,
            task=task,
            retry_count=retry_count,
            error=str(last_error)[:200],
        )
        raise last_error or ValueError("All LLM providers failed")

    async def generate_text(self, prompt: str, context: dict[str, Any] | None = None) -> str:
        """Generate text with routing, retry, and fallback."""
        task = self._current_task
        provider_name, provider = self._get_provider_for_task(task)

        start_time = time.time()
        last_error = None

        # Try primary provider with retries
        for attempt in range(self._max_retries + 1):
            try:
                result = await provider.generate_text(prompt, context)
                latency_ms = (time.time() - start_time) * 1000
                logger.info(
                    "llm_router_text_success",
                    provider=provider_name,
                    task=task,
                    latency_ms=round(latency_ms, 1),
                )
                self._current_task = None
                return result

            except Exception as e:
                last_error = e
                if not self._is_retryable_error(e):
                    break
                if attempt < self._max_retries:
                    await asyncio.sleep((2 ** attempt) * 0.5)

        # Try fallback
        if self._fallback_enabled and self._fallback_provider:
            fallback = self._providers.get(self._fallback_provider)
            if fallback and self._fallback_provider != provider_name:
                try:
                    result = await fallback.generate_text(prompt, context)
                    self._current_task = None
                    return result
                except Exception:
                    pass

        self._current_task = None
        raise last_error or ValueError("All LLM providers failed")

    def _is_retryable_error(self, error: Exception) -> bool:
        """Determine if an error is retryable (transient provider issue)."""
        error_str = str(error).lower()
        retryable_indicators = [
            "rate limit", "429", "resource_exhausted",
            "timeout", "503", "service unavailable",
            "500", "internal server error",
            "overloaded", "capacity",
        ]
        return any(indicator in error_str for indicator in retryable_indicators)

    @property
    def active_providers(self) -> list[str]:
        """Return list of configured provider names."""
        return list(self._providers.keys())
