"""Candidate Analysis Agent - extracts structured profiles from documents."""

from __future__ import annotations

from typing import Any

from app.agents.candidate_analysis.prompts import CANDIDATE_ANALYSIS_PROMPT, JOB_ANALYSIS_PROMPT
from app.agents.candidate_analysis.schemas import CandidateProfileOutput, JobProfileOutput
from app.application.interfaces import LLMProvider, ObservabilityProvider
from app.core.logging import get_logger

logger = get_logger(__name__)


class CandidateAnalysisAgent:
    """Analyzes candidate resumes and extracts structured profiles.

    This agent is responsible for:
    - Extracting candidate information from resume text
    - Structuring the data into a validated schema
    - Ensuring no information is fabricated
    """

    def __init__(self, llm_provider: LLMProvider, observability: ObservabilityProvider):
        self._llm = llm_provider
        self._obs = observability

    async def analyze_resume(self, resume_text: str) -> dict[str, Any]:
        """Analyze a candidate resume and return structured profile.

        Args:
            resume_text: The extracted text from the candidate's resume PDF.

        Returns:
            Validated candidate profile as a dictionary.
        """
        logger.info("candidate_analysis_started", text_length=len(resume_text))

        prompt = CANDIDATE_ANALYSIS_PROMPT.format(resume_text=resume_text)

        raw_output = await self._llm.generate_structured(
            prompt=prompt,
            response_schema=dict,
        )

        # Validate output against schema
        validated = CandidateProfileOutput.model_validate(raw_output)

        self._obs.log_generation(
            name="candidate_analysis",
            model="gemini",
            input_data={"text_length": len(resume_text)},
            output_data=validated.model_dump(),
            metadata={"agent": "CandidateAnalysisAgent"},
        )

        logger.info(
            "candidate_analysis_complete",
            candidate_name=validated.name,
            skills_count=len(validated.technical_skills),
        )

        return validated.model_dump()

    async def analyze_job_description(self, job_text: str) -> dict[str, Any]:
        """Analyze a job description and return structured requirements.

        Args:
            job_text: The extracted text from the job description PDF.

        Returns:
            Validated job profile as a dictionary.
        """
        logger.info("job_analysis_started", text_length=len(job_text))

        prompt = JOB_ANALYSIS_PROMPT.format(job_text=job_text)

        raw_output = await self._llm.generate_structured(
            prompt=prompt,
            response_schema=dict,
        )

        # Validate output against schema
        validated = JobProfileOutput.model_validate(raw_output)

        self._obs.log_generation(
            name="job_analysis",
            model="gemini",
            input_data={"text_length": len(job_text)},
            output_data=validated.model_dump(),
            metadata={"agent": "CandidateAnalysisAgent"},
        )

        logger.info(
            "job_analysis_complete",
            job_title=validated.title,
            required_skills_count=len(validated.required_skills),
        )

        return validated.model_dump()
