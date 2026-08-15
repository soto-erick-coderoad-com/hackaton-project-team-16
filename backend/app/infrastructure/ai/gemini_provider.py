from __future__ import annotations
"""Google Gemini LLM provider implementation."""

import json
from typing import Any

from google import genai
from google.genai import types

from app.application.interfaces import LLMProvider
from app.core.config import Settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class GeminiLLMProvider(LLMProvider):
    """Gemini-based LLM provider using Google GenAI SDK."""

    def __init__(self, settings: Settings):
        self._client = genai.Client(api_key=settings.gemini_api_key)
        self._model = settings.gemini_model

    async def generate_structured(
        self, prompt: str, response_schema: type, context: dict[str, Any] | None = None
    ) -> Any:
        """Generate structured JSON output from Gemini."""
        system_instruction = (
            "You are an expert AI assistant for technical hiring. "
            "Always respond with valid JSON. Do not include any text outside the JSON object."
        )

        try:
            response = self._client.models.generate_content(
                model=self._model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    response_mime_type="application/json",
                    temperature=0.3,
                ),
            )

            text = response.text.strip()
            # Parse JSON response
            result = json.loads(text)
            logger.info("gemini_structured_generation", model=self._model, output_keys=list(result.keys()) if isinstance(result, dict) else "list")
            return result

        except json.JSONDecodeError as e:
            logger.error("gemini_json_parse_error", error=str(e), raw_response=response.text[:200])
            raise ValueError(f"Failed to parse Gemini response as JSON: {e}")
        except Exception as e:
            logger.error("gemini_generation_error", error=str(e))
            if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                raise ValueError(
                    "AI rate limit reached. Please wait a moment and try again. "
                    "The free Gemini tier has limited requests per minute."
                )
            raise

    async def generate_text(self, prompt: str, context: dict[str, Any] | None = None) -> str:
        """Generate free-form text from Gemini."""
        try:
            response = self._client.models.generate_content(
                model=self._model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.7,
                ),
            )
            return response.text.strip()
        except Exception as e:
            logger.error("gemini_text_generation_error", error=str(e))
            raise
