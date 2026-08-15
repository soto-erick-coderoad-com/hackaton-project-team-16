"""Interview Planning Agent - generates personalized interview questions."""

from __future__ import annotations

from typing import Any

from app.agents.interview_planning.prompts import INTERVIEW_PLAN_PROMPT
from app.agents.interview_planning.schemas import InterviewPlanOutput
from app.application.interfaces import LLMProvider, ObservabilityProvider
from app.core.logging import get_logger

logger = get_logger(__name__)


class InterviewPlanningAgent:
    """Generates a personalized interview plan based on candidate analysis.

    The agent takes into account:
    - Job requirements and seniority level
    - Candidate's existing skills and experience
    - Identified skill gaps and validation areas
    - Appropriate difficulty progression

    Output is a structured interview plan with 8-12 questions covering:
    1. Introduction / experience validation
    2. Technical fundamentals for matched skills
    3. Skill gap validation
    4. Problem-solving scenarios
    5. Architecture/design (for senior roles)
    6. Closing
    """

    def __init__(self, llm_provider: LLMProvider, observability: ObservabilityProvider):
        self._llm = llm_provider
        self._obs = observability

    async def generate_plan(
        self,
        candidate_profile: dict[str, Any],
        job_profile: dict[str, Any],
        skill_gap_data: dict[str, Any],
        num_questions: int = 10,
    ) -> dict[str, Any]:
        """Generate a personalized interview plan.

        Args:
            candidate_profile: Validated candidate profile.
            job_profile: Validated job requirements profile.
            skill_gap_data: Skill gap analysis results.
            num_questions: Number of questions to generate (default: 10).

        Returns:
            Validated interview plan with questions.
        """
        logger.info(
            "interview_plan_generation_started",
            candidate=candidate_profile.get("name", "Unknown"),
            job=job_profile.get("title", "Unknown"),
            gap_areas=len(skill_gap_data.get("priority_validation_areas", [])),
            num_questions=num_questions,
        )

        prompt = INTERVIEW_PLAN_PROMPT.format(
            candidate_profile=candidate_profile,
            job_profile=job_profile,
            skill_gap_data=skill_gap_data,
            num_questions=num_questions,
        )

        raw_output = await self._llm.generate_structured(
            prompt=prompt,
            response_schema=dict,
        )

        # Validate output against schema
        validated = InterviewPlanOutput.model_validate(raw_output)

        # Apply quality guardrails
        validated = self._apply_guardrails(validated, candidate_profile, job_profile)

        self._obs.log_generation(
            name="interview_planning",
            model="gemini",
            input_data={
                "candidate_name": candidate_profile.get("name"),
                "job_title": job_profile.get("title"),
                "priority_areas": skill_gap_data.get("priority_validation_areas", []),
            },
            output_data=validated.model_dump(),
            metadata={"agent": "InterviewPlanningAgent"},
        )

        logger.info(
            "interview_plan_generated",
            total_questions=validated.total_questions,
            estimated_duration=validated.estimated_duration_minutes,
            categories=[q.category for q in validated.questions],
        )

        return validated.model_dump()

    def _apply_guardrails(
        self,
        plan: InterviewPlanOutput,
        candidate_profile: dict[str, Any],
        job_profile: dict[str, Any],
    ) -> InterviewPlanOutput:
        """Apply quality guardrails to the generated plan.

        Ensures:
        - Question IDs are unique
        - Total question count matches actual questions
        - Duration is reasonable
        - No questions about protected characteristics
        """
        # Fix total_questions to match actual count
        plan.total_questions = len(plan.questions)

        # Ensure question IDs are unique
        seen_ids = set()
        for i, q in enumerate(plan.questions):
            if q.question_id in seen_ids:
                q.question_id = f"q{i + 1}"
            seen_ids.add(q.question_id)

        # Ensure reasonable duration
        if plan.estimated_duration_minutes < 15:
            plan.estimated_duration_minutes = 15
        elif plan.estimated_duration_minutes > 90:
            plan.estimated_duration_minutes = 90

        # Verify no questions about protected characteristics
        prohibited_terms = [
            " age ", "married", "children", "pregnant", "religion",
            "church", "mosque", "political", "disability", "sexual orientation",
            "gender identity", " race ", "ethnicity", "national origin",
        ]
        filtered_questions = []
        for q in plan.questions:
            question_lower = f" {q.question.lower()} "
            if not any(term in question_lower for term in prohibited_terms):
                filtered_questions.append(q)
            else:
                logger.warning(
                    "prohibited_question_filtered",
                    question_id=q.question_id,
                    reason="Contains potentially discriminatory content",
                )

        plan.questions = filtered_questions
        plan.total_questions = len(plan.questions)

        return plan
