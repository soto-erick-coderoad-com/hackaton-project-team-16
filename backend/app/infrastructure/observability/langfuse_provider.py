"""Langfuse observability provider - production-grade tracing for AI operations."""

from __future__ import annotations

from typing import Any

from app.application.interfaces import ObservabilityProvider
from app.core.config import Settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class LangfuseObservabilityProvider(ObservabilityProvider):
    """Langfuse-based observability for AI operations.

    Provides hierarchical tracing for interview workflows:
    - Interview trace (top-level, one per interview)
      - Candidate Analysis span
      - Skill Gap Analysis span
      - Interview Planning span
      - Question Generation spans
      - Answer Evaluation spans
      - Report Generation span

    Captures: latency, token usage, model, input/output metadata.
    """

    def __init__(self, settings: Settings):
        try:
            from langfuse import Langfuse
            self._client = Langfuse(
                public_key=settings.langfuse_public_key,
                secret_key=settings.langfuse_secret_key,
                host=settings.langfuse_host,
            )
            self._available = True
            logger.info("langfuse_initialized", host=settings.langfuse_host)
        except Exception as e:
            logger.warning("langfuse_initialization_failed", error=str(e))
            self._available = False
            self._client = None

    def trace(self, name: str, metadata: dict[str, Any] | None = None) -> Any:
        """Create a Langfuse trace for an interview session."""
        if not self._available:
            return None
        try:
            trace = self._client.trace(
                name=name,
                metadata=metadata or {},
            )
            logger.info("langfuse_trace_created", trace_name=name)
            return trace
        except Exception as e:
            logger.warning("langfuse_trace_error", error=str(e))
            return None

    def span(self, name: str, trace_id: str | None = None, metadata: dict[str, Any] | None = None) -> Any:
        """Create a span within a trace."""
        if not self._available:
            return None
        try:
            return self._client.span(
                name=name,
                trace_id=trace_id,
                metadata=metadata or {},
            )
        except Exception as e:
            logger.warning("langfuse_span_error", error=str(e))
            return None

    def log_generation(
        self,
        name: str,
        model: str,
        input_data: Any,
        output_data: Any,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        """Log a generation event to Langfuse.

        Each agent call is logged as a generation with:
        - Agent name
        - Model used
        - Input data (non-sensitive)
        - Output structure
        - Custom metadata (agent name, interview stage)
        """
        if not self._available:
            return
        try:
            self._client.generation(
                name=name,
                model=model,
                input=input_data,
                output=output_data,
                metadata=metadata or {},
            )
        except Exception as e:
            logger.warning("langfuse_generation_error", error=str(e), generation_name=name)

    def flush(self) -> None:
        """Flush pending events to Langfuse."""
        if self._available and self._client:
            try:
                self._client.flush()
            except Exception:
                pass
