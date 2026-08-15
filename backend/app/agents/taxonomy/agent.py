"""Taxonomy Normalization Agent - normalizes JD/CV terminology for better retrieval."""

from __future__ import annotations

from typing import Any, Optional

from app.agents.taxonomy.prompts import (
    CONTEXT_SPECIFIC_TAXONOMY_PROMPT,
    TAXONOMY_NORMALIZATION_PROMPT,
)
from app.agents.taxonomy.schemas import (
    RelevantTaxonomyOutput,
    TaxonomyNormalizationOutput,
)
from app.application.interfaces import LLMProvider, ObservabilityProvider
from app.core.logging import get_logger

logger = get_logger(__name__)


class TaxonomyNormalizationAgent:
    """Normalizes terminology from JDs and CVs for consistent retrieval.

    Responsibilities:
    1. Read JD or CV text
    2. Extract terminology
    3. Normalize terminology to canonical forms
    4. Map synonyms
    5. Expand relevant acronyms
    6. Identify canonical skills, technologies, role, seniority
    7. Produce a normalized context object

    This agent does NOT load the entire taxonomy into prompts.
    It identifies what's relevant to the current position.
    """

    def __init__(self, llm_provider: LLMProvider, observability: ObservabilityProvider):
        self._llm = llm_provider
        self._obs = observability

    async def normalize_job_description(self, jd_text: str) -> dict[str, Any]:
        """Normalize terminology from a job description.

        Args:
            jd_text: Raw job description text.

        Returns:
            Normalized taxonomy data with canonical skills, technologies, etc.
        """
        logger.info("taxonomy_jd_normalization_started", text_length=len(jd_text))
        return await self._normalize(jd_text, document_type="job_description")

    async def normalize_cv(self, cv_text: str) -> dict[str, Any]:
        """Normalize terminology from a candidate CV.

        Args:
            cv_text: Raw CV/resume text.

        Returns:
            Normalized taxonomy data with canonical skills, technologies, etc.
        """
        logger.info("taxonomy_cv_normalization_started", text_length=len(cv_text))
        return await self._normalize(cv_text, document_type="candidate_cv")

    async def get_relevant_taxonomy(
        self,
        role: str,
        seniority: str,
        job_family: Optional[str] = None,
        available_skills: Optional[list[str]] = None,
        available_technologies: Optional[list[str]] = None,
    ) -> dict[str, Any]:
        """Filter taxonomy to only what's relevant for a specific role.

        This prevents injecting the entire taxonomy into LLM prompts,
        reducing token cost and improving relevance.
        """
        if not available_skills and not available_technologies:
            return {"relevant_skills": [], "relevant_technologies": []}

        prompt = CONTEXT_SPECIFIC_TAXONOMY_PROMPT.format(
            role=role,
            seniority=seniority,
            job_family=job_family or "Unknown",
            available_skills=", ".join(available_skills or []),
            available_technologies=", ".join(available_technologies or []),
        )

        raw_output = await self._llm.generate_structured(
            prompt=prompt,
            response_schema=dict,
        )

        validated = RelevantTaxonomyOutput.model_validate(raw_output)

        self._obs.log_generation(
            name="taxonomy_filter",
            model="gemini",
            input_data={"role": role, "seniority": seniority},
            output_data=validated.model_dump(),
            metadata={"agent": "TaxonomyNormalizationAgent"},
        )

        return validated.model_dump()

    async def _normalize(self, text: str, document_type: str) -> dict[str, Any]:
        """Core normalization logic shared between JD and CV processing."""
        # Truncate very long texts to avoid token limits
        truncated = text[:8000] if len(text) > 8000 else text

        prompt = TAXONOMY_NORMALIZATION_PROMPT.format(
            text=truncated,
            document_type=document_type,
        )

        raw_output = await self._llm.generate_structured(
            prompt=prompt,
            response_schema=dict,
        )

        # Validate output
        validated = TaxonomyNormalizationOutput.model_validate(raw_output)

        # Apply guardrails
        validated = self._apply_guardrails(validated)

        self._obs.log_generation(
            name=f"taxonomy_normalization_{document_type}",
            model="gemini",
            input_data={"text_length": len(text), "document_type": document_type},
            output_data=validated.model_dump(),
            metadata={"agent": "TaxonomyNormalizationAgent"},
        )

        logger.info(
            "taxonomy_normalization_complete",
            document_type=document_type,
            role=validated.role,
            seniority=validated.seniority,
            skills_count=len(validated.skills),
            technologies_count=len(validated.technologies),
        )

        return validated.model_dump()

    def _apply_guardrails(
        self, result: TaxonomyNormalizationOutput
    ) -> TaxonomyNormalizationOutput:
        """Apply quality guardrails to normalization output.

        - Deduplicate skills/technologies
        - Normalize seniority to known values
        - Remove empty entries
        """
        # Deduplicate skills by canonical name
        seen_skills = set()
        unique_skills = []
        for skill in result.skills:
            key = skill.canonical.lower().strip()
            if key and key not in seen_skills:
                seen_skills.add(key)
                unique_skills.append(skill)
        result.skills = unique_skills

        # Deduplicate technologies by canonical name
        seen_tech = set()
        unique_tech = []
        for tech in result.technologies:
            key = tech.canonical.lower().strip()
            if key and key not in seen_tech:
                seen_tech.add(key)
                unique_tech.append(tech)
        result.technologies = unique_tech

        # Normalize seniority
        if result.seniority:
            seniority_map = {
                "jr": "junior", "jr.": "junior",
                "sr": "senior", "sr.": "senior",
                "mid": "mid", "mid-level": "mid",
                "entry": "junior", "entry-level": "junior",
            }
            normalized = result.seniority.lower().strip()
            result.seniority = seniority_map.get(normalized, normalized)

        # Remove empty domains/certifications/methodologies
        result.domains = [d for d in result.domains if d.strip()]
        result.certifications = [c for c in result.certifications if c.strip()]
        result.methodologies = [m for m in result.methodologies if m.strip()]

        return result
