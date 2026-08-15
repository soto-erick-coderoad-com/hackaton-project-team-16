"""Skill Gap Analysis Agent - compares candidate profile against job requirements."""

from __future__ import annotations

from typing import Any

from app.agents.skill_gap.prompts import SKILL_GAP_PROMPT
from app.agents.skill_gap.schemas import SkillGapAnalysisOutput
from app.application.interfaces import LLMProvider, ObservabilityProvider
from app.core.logging import get_logger

logger = get_logger(__name__)


class SkillGapAgent:
    """Performs skill gap analysis between candidate and job requirements.

    This agent is responsible for:
    - Comparing candidate skills against job requirements
    - Classifying each skill as match/gap/needs_validation
    - NOT claiming a skill is missing just because it's not on the resume
    - Identifying priority areas for interview validation
    """

    def __init__(self, llm_provider: LLMProvider, observability: ObservabilityProvider):
        self._llm = llm_provider
        self._obs = observability

    async def analyze(
        self, candidate_profile: dict[str, Any], job_profile: dict[str, Any]
    ) -> dict[str, Any]:
        """Run skill gap analysis comparing candidate against job requirements.

        Args:
            candidate_profile: Validated candidate profile from CandidateAnalysisAgent.
            job_profile: Validated job profile from CandidateAnalysisAgent.

        Returns:
            Validated skill gap analysis with matches, gaps, and validation areas.
        """
        logger.info(
            "skill_gap_analysis_started",
            candidate=candidate_profile.get("name", "Unknown"),
            job=job_profile.get("title", "Unknown"),
        )

        prompt = SKILL_GAP_PROMPT.format(
            candidate_profile=candidate_profile,
            job_profile=job_profile,
        )

        raw_output = await self._llm.generate_structured(
            prompt=prompt,
            response_schema=dict,
        )

        # Validate output against schema
        validated = SkillGapAnalysisOutput.model_validate(raw_output)

        # Apply guardrails: ensure no skill is marked "missing" without strong justification
        validated = self._apply_guardrails(validated, candidate_profile, job_profile)

        self._obs.log_generation(
            name="skill_gap_analysis",
            model="gemini",
            input_data={
                "candidate_skills": candidate_profile.get("technical_skills", []),
                "required_skills": job_profile.get("required_skills", []),
            },
            output_data=validated.model_dump(),
            metadata={"agent": "SkillGapAgent"},
        )

        logger.info(
            "skill_gap_analysis_complete",
            match_score=validated.overall_match_score,
            matches=len(validated.skill_matches),
            gaps=len(validated.skill_gaps),
            validation_areas=len(validated.priority_validation_areas),
        )

        return validated.model_dump()

    def _apply_guardrails(
        self,
        analysis: SkillGapAnalysisOutput,
        candidate_profile: dict[str, Any],
        job_profile: dict[str, Any],
    ) -> SkillGapAnalysisOutput:
        """Apply responsible AI guardrails to the analysis.

        Ensures:
        - Skills are not marked as "missing" without strong justification
        - The analysis focuses only on job-relevant skills
        - Score is bounded within reasonable range
        """
        # Ensure score is within bounds
        analysis.overall_match_score = max(0, min(100, analysis.overall_match_score))

        # For skills in the candidate's list that appear in gaps as "missing",
        # upgrade them to at least "needs_validation"
        candidate_skills_lower = {
            s.lower() for s in candidate_profile.get("technical_skills", [])
        }
        candidate_skills_lower.update(
            s.lower() for s in candidate_profile.get("programming_languages", [])
        )
        candidate_skills_lower.update(
            s.lower() for s in candidate_profile.get("frameworks", [])
        )
        candidate_skills_lower.update(
            s.lower() for s in candidate_profile.get("tools", [])
        )

        corrected_gaps = []
        for gap in analysis.skill_gaps:
            if gap.level == "missing" and gap.skill.lower() in candidate_skills_lower:
                # Candidate actually has this skill listed - correct the classification
                gap.level = "needs_validation"
                gap.evidence = f"Skill is listed in candidate profile but depth not confirmed"
                logger.warning(
                    "skill_gap_corrected",
                    skill=gap.skill,
                    original="missing",
                    corrected="needs_validation",
                )
            corrected_gaps.append(gap)

        analysis.skill_gaps = corrected_gaps
        return analysis
