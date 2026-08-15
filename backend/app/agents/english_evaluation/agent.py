"""English Communication Evaluation Agent.

Evaluates the candidate's English communication ability based on their
full interview transcript. This is separate from technical evaluation.

IMPORTANT: This agent evaluates COMMUNICATION EFFECTIVENESS, not
linguistic perfection. It does NOT penalize for:
- Accent or pronunciation
- Native speaker status
- Regional pronunciation
- Cultural speech patterns
- Minor grammatical imperfections that don't impede understanding
"""

from __future__ import annotations

from typing import Any

from app.agents.english_evaluation.prompts import ENGLISH_EVALUATION_PROMPT
from app.agents.english_evaluation.schemas import EnglishEvaluationResult
from app.application.interfaces import LLMProvider, ObservabilityProvider
from app.core.logging import get_logger

logger = get_logger(__name__)


class EnglishCommunicationEvaluator:
    """Evaluates English communication ability from interview transcript.

    Dimensions:
    - Clarity: Can they express ideas clearly?
    - Technical Vocabulary: Appropriate use of technical terms?
    - Comprehension: Do they understand questions?
    - Fluency: Natural flow of communication?
    - Grammar: Grammar affecting understanding?

    Weighted scoring:
    - Clarity: 25%
    - Technical Vocabulary: 25%
    - Comprehension: 25%
    - Fluency: 15%
    - Grammar: 10%
    """

    def __init__(self, llm_provider: LLMProvider, observability: ObservabilityProvider):
        self._llm = llm_provider
        self._obs = observability

    async def evaluate(
        self,
        transcript: list[dict[str, str]],
        job_profile: dict[str, Any],
    ) -> EnglishEvaluationResult:
        """Evaluate English communication from the full interview transcript.

        Args:
            transcript: List of {"role": "interviewer"|"candidate", "text": "..."}
            job_profile: Job requirements for context.

        Returns:
            Structured English evaluation with scores and evidence.
        """
        logger.info(
            "english_evaluation_started",
            transcript_entries=len(transcript),
        )

        # Format transcript for the prompt
        formatted_transcript = self._format_transcript(transcript)

        if not formatted_transcript.strip():
            logger.warning("english_evaluation_empty_transcript")
            return self._empty_result()

        prompt = ENGLISH_EVALUATION_PROMPT.format(
            transcript=formatted_transcript,
            job_profile=job_profile,
        )

        raw_output = await self._llm.generate_structured(
            prompt=prompt,
            response_schema=dict,
        )

        # Validate and parse
        result = EnglishEvaluationResult.model_validate(raw_output)

        # Apply guardrails
        result = self._apply_guardrails(result)

        self._obs.log_generation(
            name="english_communication_evaluation",
            model="gemini",
            input_data={
                "transcript_entries": len(transcript),
                "candidate_responses": sum(1 for t in transcript if t.get("role") == "candidate"),
            },
            output_data=result.model_dump(),
            metadata={"agent": "EnglishCommunicationEvaluator"},
        )

        logger.info(
            "english_evaluation_complete",
            overall_score=result.overall_score,
            clarity=result.clarity.score,
            tech_vocab=result.technical_vocabulary.score,
            comprehension=result.comprehension.score,
        )

        return result

    def _format_transcript(self, transcript: list[dict[str, str]]) -> str:
        """Format transcript entries into readable text."""
        lines = []
        for entry in transcript:
            role = entry.get("role", "unknown")
            text = entry.get("text", "")
            label = "Interviewer" if role == "interviewer" else "Candidate"
            lines.append(f"{label}: {text}")
        return "\n\n".join(lines)

    def _apply_guardrails(self, result: EnglishEvaluationResult) -> EnglishEvaluationResult:
        """Ensure scores are bounded and fair."""
        # Clamp all dimension scores to 0-100
        for dim in [result.clarity, result.technical_vocabulary, result.comprehension, result.fluency, result.grammar]:
            dim.score = max(0, min(100, dim.score))

        # Recalculate weighted overall score
        result.overall_score = (
            result.clarity.score * 0.25
            + result.technical_vocabulary.score * 0.25
            + result.comprehension.score * 0.25
            + result.fluency.score * 0.15
            + result.grammar.score * 0.10
        )
        result.overall_score = max(0, min(100, result.overall_score))

        return result

    def _empty_result(self) -> EnglishEvaluationResult:
        """Return a neutral result when no transcript is available."""
        from app.agents.english_evaluation.schemas import DimensionScore

        empty_dim = DimensionScore(score=0, evidence=[], reasoning="No transcript available")
        return EnglishEvaluationResult(
            overall_score=0,
            clarity=empty_dim,
            technical_vocabulary=empty_dim,
            comprehension=empty_dim,
            fluency=empty_dim,
            grammar=empty_dim,
            summary="No transcript available for evaluation.",
            strengths=[],
            areas_for_improvement=[],
        )
