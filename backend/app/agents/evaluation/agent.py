"""Evaluation Agent - evaluates candidate answers with multi-dimensional scoring."""

from __future__ import annotations

from typing import Any

from app.agents.evaluation.prompts import ANSWER_EVALUATION_PROMPT
from app.agents.evaluation.schemas import AnswerEvaluationResult, DimensionEvaluation
from app.application.interfaces import LLMProvider, ObservabilityProvider
from app.core.logging import get_logger

logger = get_logger(__name__)


class EvaluationAgent:
    """Evaluates each candidate answer across multiple dimensions.

    Evaluation dimensions:
    1. Technical Accuracy - Is the answer technically correct?
    2. Depth of Knowledge - Does the answer show deep understanding?
    3. Problem Solving - Does it demonstrate problem-solving ability?
    4. Communication - Is it clear and well-structured?
    5. Relevance - Is it relevant to the question and role?
    6. Experience Validation - Does it validate real experience?

    Important: Evaluations are based ONLY on job-relevant evidence.
    No scoring based on protected characteristics.
    """

    def __init__(self, llm_provider: LLMProvider, observability: ObservabilityProvider):
        self._llm = llm_provider
        self._obs = observability

    async def evaluate_answer(
        self,
        question: dict[str, Any],
        answer_text: str,
        job_profile: dict[str, Any],
    ) -> AnswerEvaluationResult:
        """Evaluate a candidate answer against all dimensions.

        Args:
            question: The question that was asked.
            answer_text: The candidate's answer.
            job_profile: Job requirements for context.

        Returns:
            Multi-dimensional evaluation with scores and evidence.
        """
        logger.info(
            "answer_evaluation_started",
            question_id=question.get("question_id", "unknown"),
            answer_length=len(answer_text),
        )

        prompt = ANSWER_EVALUATION_PROMPT.format(
            question=question,
            answer=answer_text,
            job_profile=job_profile,
        )

        raw_output = await self._llm.generate_structured(
            prompt=prompt,
            response_schema=dict,
        )

        # Validate
        result = AnswerEvaluationResult.model_validate(raw_output)

        # Apply guardrails
        result = self._apply_guardrails(result)

        self._obs.log_generation(
            name="answer_evaluation",
            model="gemini",
            input_data={
                "question_id": question.get("question_id"),
                "answer_length": len(answer_text),
            },
            output_data=result.model_dump(),
            metadata={"agent": "EvaluationAgent"},
        )

        logger.info(
            "answer_evaluation_complete",
            question_id=question.get("question_id"),
            dimensions_evaluated=len(result.evaluations),
            avg_score=sum(e.score for e in result.evaluations) / max(len(result.evaluations), 1),
        )

        return result

    def _apply_guardrails(self, result: AnswerEvaluationResult) -> AnswerEvaluationResult:
        """Ensure evaluation scores are fair and bounded."""
        for evaluation in result.evaluations:
            # Clamp scores to 0-100
            evaluation.score = max(0, min(100, evaluation.score))
            # Clamp confidence to 0-1
            evaluation.confidence = max(0.0, min(1.0, evaluation.confidence))

        return result
