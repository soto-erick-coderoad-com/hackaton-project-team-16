"""Common LLM request/response models - provider-independent."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional


class LLMTask(str, Enum):
    """Tasks that can be routed to specific providers."""
    QUESTION_GENERATION = "question_generation"
    QUESTION_QUALITY_EVALUATION = "question_quality_evaluation"
    TAXONOMY_NORMALIZATION = "taxonomy_normalization"
    INTERVIEW_PLANNING = "interview_planning"
    ADAPTIVE_FOLLOW_UP = "adaptive_follow_up"
    TECHNICAL_EVALUATION = "technical_evaluation"
    BEHAVIORAL_EVALUATION = "behavioral_evaluation"
    ENGLISH_EVALUATION = "english_evaluation"
    REPORT_GENERATION = "report_generation"
    CANDIDATE_ANALYSIS = "candidate_analysis"
    SKILL_GAP_ANALYSIS = "skill_gap_analysis"
    GENERAL = "general"


class LLMProviderName(str, Enum):
    """Supported LLM providers."""
    GEMINI = "gemini"
    OPENAI = "openai"
    ANTHROPIC = "anthropic"


@dataclass
class LLMRequest:
    """Provider-independent LLM request."""
    prompt: str
    system_prompt: Optional[str] = None
    task: LLMTask = LLMTask.GENERAL
    temperature: float = 0.3
    max_tokens: int = 4096
    response_format: str = "json"  # "json" | "text"
    context: Optional[dict[str, Any]] = None


@dataclass
class LLMUsage:
    """Token usage information."""
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0


@dataclass
class LLMResponse:
    """Provider-independent LLM response."""
    content: Any  # Parsed JSON or text
    provider: str = ""
    model: str = ""
    usage: LLMUsage = field(default_factory=LLMUsage)
    finish_reason: str = ""
    latency_ms: float = 0.0
    fallback_used: bool = False
    primary_provider: Optional[str] = None
    retry_count: int = 0


# Provider capability registry
PROVIDER_CAPABILITIES: dict[str, dict[str, bool]] = {
    "gemini": {
        "structured_output": True,
        "streaming": True,
        "vision": True,
    },
    "openai": {
        "structured_output": True,
        "streaming": True,
        "vision": True,
    },
    "anthropic": {
        "structured_output": True,
        "streaming": True,
        "vision": True,
    },
}
