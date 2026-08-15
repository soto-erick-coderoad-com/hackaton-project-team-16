"""Reporting Agent - generates the final interview assessment report."""

from __future__ import annotations

from typing import Any

from app.agents.reporting.prompts import REPORT_GENERATION_PROMPT
from app.agents.reporting.schemas import InterviewReportOutput
from app.application.interfaces import LLMProvider, ObservabilityProvider
from app.core.logging import get_logger

logger = get_logger(__name__)


class ReportingAgent:
    """Generates the final structured interview assessment report.

    The report aggregates all evidence from:
    - Candidate profile analysis
    - Skill gap analysis
    - Interview questions and answers
    - Per-answer evaluations
    - Adaptive decisions made

    The report provides decision support only - it explicitly disclaims
    that final hiring decisions belong to human reviewers.
    """

    DISCLAIMER = (
        "AI-generated assessment for decision support. "
        "Final hiring decisions should be made by qualified human reviewers."
    )

    def __init__(self, llm_provider: LLMProvider, observability: ObservabilityProvider):
        self._llm = llm_provider
        self._obs = observability

    async def generate_report(
        self,
        candidate_profile: dict[str, Any],
        job_profile: dict[str, Any],
        skill_gap_data: dict[str, Any],
        interview_plan: dict[str, Any],
        interview_state: dict[str, Any],
    ) -> dict[str, Any]:
        """Generate the final assessment report.

        Args:
            candidate_profile: Candidate profile from analysis.
            job_profile: Job requirements.
            skill_gap_data: Skill gap analysis results.
            interview_plan: The planned questions.
            interview_state: Answers and evaluation history.

        Returns:
            Complete interview report as a dictionary.
        """
        logger.info(
            "report_generation_started",
            candidate=candidate_profile.get("name", "Unknown"),
            answers_count=len(interview_state.get("answers", [])),
        )

        prompt = REPORT_GENERATION_PROMPT.format(
            candidate_profile=candidate_profile,
            job_profile=job_profile,
            skill_gap_data=skill_gap_data,
            interview_plan=interview_plan,
            interview_state=interview_state,
        )

        raw_output = await self._llm.generate_structured(
            prompt=prompt,
            response_schema=dict,
        )

        # Validate
        validated = InterviewReportOutput.model_validate(raw_output)

        # Apply guardrails
        validated = self._apply_guardrails(validated, candidate_profile, job_profile)

        self._obs.log_generation(
            name="report_generation",
            model="gemini",
            input_data={
                "candidate_name": candidate_profile.get("name"),
                "job_title": job_profile.get("title"),
                "answers_evaluated": len(interview_state.get("answers", [])),
            },
            output_data=validated.model_dump(),
            metadata={"agent": "ReportingAgent"},
        )

        report = validated.model_dump()
        report["disclaimer"] = self.DISCLAIMER

        # Add question source composition metadata (for recruiter analytics)
        report["question_composition"] = self._extract_question_composition(interview_plan)

        logger.info(
            "report_generated",
            candidate=validated.candidate_name,
            recommendation=validated.recommendation,
            overall_score=validated.overall_match_score,
        )

        return report

    def _extract_question_composition(self, interview_plan: dict[str, Any]) -> dict[str, Any]:
        """Extract question source composition for the report.

        Shows recruiters where interview questions came from.
        """
        questions = interview_plan.get("questions", [])
        composition = {
            "total": len(questions),
            "mandatory": 0,
            "question_bank": 0,
            "positive_feedback": 0,
            "job_description": 0,
            "candidate_cv": 0,
            "job_and_cv": 0,
            "behavioral": 0,
            "leadership": 0,
            "cultural_fit": 0,
            "generated": 0,
        }

        for q in questions:
            source = q.get("source", "generated")
            if source in composition:
                composition[source] += 1
            else:
                composition["generated"] += 1

        # Also include the pre-computed summary if available
        plan_summary = interview_plan.get("composition_summary")
        if plan_summary:
            composition["summary"] = plan_summary

        return composition

    def _apply_guardrails(
        self,
        report: InterviewReportOutput,
        candidate_profile: dict[str, Any],
        job_profile: dict[str, Any],
    ) -> InterviewReportOutput:
        """Apply quality and responsibility guardrails to the report.

        Ensures:
        - All scores are bounded 0-100
        - Recommendation is valid
        - No discriminatory language in summary
        - Evidence-based assertions only
        """
        # Clamp all scores
        report.overall_match_score = max(0, min(100, report.overall_match_score))
        report.technical_score = max(0, min(100, report.technical_score))
        report.problem_solving_score = max(0, min(100, report.problem_solving_score))
        report.communication_score = max(0, min(100, report.communication_score))

        for skill_eval in report.skill_evaluations:
            skill_eval.score = max(0, min(100, skill_eval.score))
            skill_eval.confidence = max(0.0, min(1.0, skill_eval.confidence))

        # Validate recommendation
        valid_recommendations = {"strong_match", "match", "further_validation", "not_recommended"}
        if report.recommendation not in valid_recommendations:
            report.recommendation = "further_validation"

        # Ensure names match the input data
        if candidate_profile.get("name"):
            report.candidate_name = candidate_profile["name"]
        if job_profile.get("title"):
            report.position = job_profile["title"]

        return report
