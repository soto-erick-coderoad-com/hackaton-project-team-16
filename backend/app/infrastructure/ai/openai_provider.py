"""OpenAI LLM provider implementation."""

from __future__ import annotations

import json
from typing import Any

from app.application.interfaces import LLMProvider
from app.core.logging import get_logger

logger = get_logger(__name__)


class OpenAILLMProvider(LLMProvider):
    """OpenAI-based LLM provider using the official openai SDK."""

    def __init__(self, api_key: str, model: str = "gpt-4o"):
        try:
            import openai
            self._client = openai.AsyncOpenAI(api_key=api_key)
        except ImportError:
            raise ImportError("openai package not installed. Run: pip install openai")
        self._model = model

    async def generate_structured(
        self, prompt: str, response_schema: type, context: dict[str, Any] | None = None
    ) -> Any:
        """Generate structured JSON output from OpenAI."""
        system_prompt = (
            "You are an expert AI assistant for technical hiring. "
            "Always respond with valid JSON. Do not include any text outside the JSON object."
        )

        try:
            response = await self._client.chat.completions.create(
                model=self._model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt},
                ],
                response_format={"type": "json_object"},
                temperature=0.3,
                max_tokens=4096,
            )

            text = response.choices[0].message.content or ""
            result = json.loads(text.strip())

            logger.info(
                "openai_structured_generation",
                model=self._model,
                input_tokens=response.usage.prompt_tokens if response.usage else 0,
                output_tokens=response.usage.completion_tokens if response.usage else 0,
            )
            return result

        except json.JSONDecodeError as e:
            logger.error("openai_json_parse_error", error=str(e))
            raise ValueError(f"Failed to parse OpenAI response as JSON: {e}")
        except Exception as e:
            error_str = str(e)
            logger.error("openai_generation_error", error=error_str[:200])
            if "429" in error_str or "rate_limit" in error_str.lower():
                raise ValueError("OpenAI rate limit reached. Please wait and try again.")
            raise

    async def generate_text(self, prompt: str, context: dict[str, Any] | None = None) -> str:
        """Generate free-form text from OpenAI."""
        try:
            response = await self._client.chat.completions.create(
                model=self._model,
                messages=[
                    {"role": "system", "content": "You are an expert AI assistant for technical hiring."},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.7,
                max_tokens=2048,
            )
            return response.choices[0].message.content or ""
        except Exception as e:
            logger.error("openai_text_generation_error", error=str(e)[:200])
            raise
