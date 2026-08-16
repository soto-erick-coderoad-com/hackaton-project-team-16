"""Adaptive Interview Agent - evaluates answers and decides next steps."""

from __future__ import annotations

from typing import Any

from app.agents.interview.prompts import ADAPTIVE_DECISION_PROMPT
from app.agents.interview.schemas import AnswerEvaluationOutput, InterviewDecision
from app.application.interfaces import LLMProvider, ObservabilityProvider
from app.core.logging import get_logger
from app.domain.enums import InterviewAction

logger = get_logger(__name__)


class AdaptiveInterviewAgent:
    """Conducts an adaptive interview by evaluating answers and deciding next steps.

    This agent does NOT simply execute a static list of questions. It evaluates
    each answer and determines the appropriate next action:
    - ASK_FOLLOW_UP: Dig deeper on a strong or interesting answer
    - MOVE_TO_NEXT_TOPIC: Answer was adequate, move forward
    - INCREASE_DIFFICULTY: Excellent answer, challenge further
    - DECREASE_DIFFICULTY: Candidate struggled, simplify
    - CLARIFY: Answer was unclear, ask for clarification
    - END_INTERVIEW: All topics covered or time constraints

    The agent maintains interview state and adapts the flow dynamically.
    """

    def __init__(self, llm_provider: LLMProvider, observability: ObservabilityProvider):
        self._llm = llm_provider
        self._obs = observability

    async def evaluate_and_decide(
        self,
        current_question: dict[str, Any],
        answer_text: str,
        interview_state: dict[str, Any],
        job_profile: dict[str, Any],
        planned_questions: list[dict[str, Any]],
    ) -> InterviewDecision:
        """Evaluate the candidate's answer and decide what to do next.

        Args:
            current_question: The question that was just answered.
            answer_text: The candidate's answer text.
            interview_state: Current state of the interview.
            job_profile: Job requirements context.
            planned_questions: The full list of planned questions.

        Returns:
            An InterviewDecision with the next action to take.
        """
        current_idx = interview_state.get("current_question_index", 0)
        total = len(planned_questions)
        evaluated_skills = interview_state.get("evaluated_skills", [])
        current_difficulty = interview_state.get("current_difficulty", "medium")
        follow_up_count = interview_state.get("follow_up_count", 0)

        # Calculate remaining skills
        covered_skills = set(evaluated_skills)
        all_skills = {q.get("skill", "") for q in planned_questions}
        remaining_skills = list(all_skills - covered_skills)

        prompt = ADAPTIVE_DECISION_PROMPT.format(
            current_question=current_question,
            answer=answer_text,
            completed_count=current_idx + 1,
            total_questions=total,
            current_difficulty=current_difficulty,
            evaluated_skills=evaluated_skills,
            remaining_skills=remaining_skills,
            job_context=job_profile,
        )

        raw_output = await self._llm.generate_structured(
            prompt=prompt,
            response_schema=dict,
        )

        # Validate the evaluation output
        evaluation = AnswerEvaluationOutput.model_validate(raw_output)

        self._obs.log_generation(
            name="adaptive_interview_decision",
            model="gemini",
            input_data={
                "question_id": current_question.get("question_id"),
                "answer_length": len(answer_text),
                "current_index": current_idx,
            },
            output_data=evaluation.model_dump(),
            metadata={"agent": "AdaptiveInterviewAgent"},
        )

        # Make the decision
        decision = self._make_decision(
            evaluation=evaluation,
            current_idx=current_idx,
            total_questions=total,
            planned_questions=planned_questions,
            current_difficulty=current_difficulty,
            follow_up_count=follow_up_count,
        )

        logger.info(
            "adaptive_decision_made",
            question_id=current_question.get("question_id"),
            score=evaluation.score,
            action=decision.action,
            reasoning=decision.reasoning,
        )

        return decision

    def _make_decision(
        self,
        evaluation: AnswerEvaluationOutput,
        current_idx: int,
        total_questions: int,
        planned_questions: list[dict[str, Any]],
        current_difficulty: str,
        follow_up_count: int = 0,
    ) -> InterviewDecision:
        """Convert the LLM evaluation into a concrete interview decision.

        Applies logic to ensure the interview stays on track:
        - Maximum 1 follow-up per question (2 total exchanges), then move on
        - Ensure all priority skills get covered
        - Respect time constraints (don't go over planned questions)
        """
        action = evaluation.next_action
        next_idx = current_idx + 1

        # If we're at the last question, end the interview
        if next_idx >= total_questions and action != "ask_follow_up":
            return InterviewDecision(
                action="end_interview",
                reasoning="All planned questions have been covered.",
            )

        # HARD LIMIT: max 1 follow-up per question, then always move on
        if follow_up_count >= 1 and action == "ask_follow_up":
            action = "move_to_next_topic"

        # Handle follow-up (only if under the limit)
        if action == "ask_follow_up" and evaluation.follow_up_question:
            return InterviewDecision(
                action="ask_follow_up",
                custom_question=evaluation.follow_up_question,
                reasoning=evaluation.reasoning,
            )

        # Handle difficulty adjustments
        if action == "increase_difficulty":
            new_difficulty = self._increase_difficulty(current_difficulty)
            return InterviewDecision(
                action="increase_difficulty",
                next_question_index=next_idx,
                difficulty_adjustment=new_difficulty,
                reasoning=evaluation.reasoning,
            )

        if action == "decrease_difficulty":
            new_difficulty = self._decrease_difficulty(current_difficulty)
            return InterviewDecision(
                action="decrease_difficulty",
                next_question_index=next_idx,
                difficulty_adjustment=new_difficulty,
                reasoning=evaluation.reasoning,
            )

        if action == "clarify":
            clarification = f"Could you elaborate more on that? Specifically, {evaluation.reasoning}"
            return InterviewDecision(
                action="clarify",
                custom_question=clarification,
                reasoning=evaluation.reasoning,
            )

        # Default: move to next topic
        return InterviewDecision(
            action="move_to_next_topic",
            next_question_index=next_idx,
            reasoning=evaluation.reasoning or "Moving to next question.",
        )

    @staticmethod
    def _increase_difficulty(current: str) -> str:
        levels = ["easy", "medium", "hard", "expert"]
        idx = levels.index(current) if current in levels else 1
        return levels[min(idx + 1, len(levels) - 1)]

    @staticmethod
    def _decrease_difficulty(current: str) -> str:
        levels = ["easy", "medium", "hard", "expert"]
        idx = levels.index(current) if current in levels else 1
        return levels[max(idx - 1, 0)]
