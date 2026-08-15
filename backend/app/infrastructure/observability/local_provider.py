from __future__ import annotations
"""Local observability provider - structured logging fallback."""

from typing import Any

from app.application.interfaces import ObservabilityProvider
from app.core.logging import get_logger

logger = get_logger(__name__)


class LocalObservabilityProvider(ObservabilityProvider):
    """Falls back to structured logging when Langfuse is not configured."""

    def trace(self, name: str, metadata: dict[str, Any] | None = None) -> Any:
        """Log trace locally."""
        logger.info("trace_started", trace_name=name, metadata=metadata)
        return {"name": name, "metadata": metadata}

    def span(self, name: str, trace_id: str | None = None, metadata: dict[str, Any] | None = None) -> Any:
        """Log span locally."""
        logger.info("span_started", span_name=name, trace_id=trace_id)
        return {"name": name, "trace_id": trace_id}

    def log_generation(
        self,
        name: str,
        model: str,
        input_data: Any,
        output_data: Any,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        """Log generation event locally."""
        logger.info(
            "ai_generation",
            generation_name=name,
            model=model,
            has_output=output_data is not None,
        )
