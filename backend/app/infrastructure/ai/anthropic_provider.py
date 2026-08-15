"""Anthropic LLM provider implementation."""

from __future__ import annotations

import json
from typing import Any

from app.application.interfaces import LLMProvider
from app.core.logging import get_logger

logger = get_logger(__name__)


class AnthropicLLMProvider(LLMProvider):
    """Anthropic-based LLM provider using the official anthropic SDK."""

    def __init__(self, api_key: str, model: str = "claude-sonnet-4-20250514"):
        try:
            import anthropic
            self._client = anthropic.AsyncAnthropic(api_key=api_key)
        except ImportError:
            raise ImportError("anthropic package not installed. Run: pip install anthropic")
        self._model = model

    async def generate_structured(
        self, prompt: str, response_schema: type, context: dict[str, Any] | None = None
    ) -> Any:
        """Generate structured JSON output from Anthropic."""
        system_prompt = (
            "You are an expert AI assistant for technical hiring. "
            "Always respond with valid JSON only. Do not include any text, "
            "explanation, or markdown outside the JSON object."
        )

        try:
            response = await self._client.messages.create(
                model=self._model,
                max_tokens=4096,
                system=system_prompt,
                messages=[
                    {"role": "user", "content": prompt},
                ],
                temperature=0.3,
            )

            # Extract text from content blocks
            text = ""
            for block in response.content:
                if hasattr(block, "text"):
                    text += block.text

            text = text.strip()
            # Handle potential markdown wrapping
            if text.startswith("```json"):
                text = text[7:]
            if text.startswith("```"):
                text = text[3:]
            if text.endswith("```"):
                text = text[:-3]
            text = text.strip()

            result = json.loads(text)

            logger.info(
                "anthropic_structured_generation",
                model=self._model,
                input_tokens=response.usage.input_tokens,
                output_tokens=response.usage.output_tokens,
            )
            return result

        except json.JSONDecodeError as e:
            logger.error("anthropic_json_parse_error", error=str(e))
            raise ValueError(f"Failed to parse Anthropic response as JSON: {e}")
        except Exception as e:
            error_str = str(e)
            logger.error("anthropic_generation_error", error=error_str[:200])
            if "429" in error_str or "rate_limit" in error_str.lower():
                raise ValueError("Anthropic rate limit reached. Please wait and try again.")
            if "overloaded" in error_str.lower():
                raise ValueError("Anthropic service overloaded. Please retry.")
            raise

    async def generate_text(self, prompt: str, context: dict[str, Any] | None = None) -> str:
        """Generate free-form text from Anthropic."""
        try:
            response = await self._client.messages.create(
                model=self._model,
                max_tokens=2048,
                messages=[
                    {"role": "user", "content": prompt},
                ],
                temperature=0.7,
            )
            text = ""
            for block in response.content:
                if hasattr(block, "text"):
                    text += block.text
            return text.strip()
        except Exception as e:
            logger.error("anthropic_text_generation_error", error=str(e)[:200])
            raise
