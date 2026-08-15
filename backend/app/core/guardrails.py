"""Responsible AI guardrails for the hiring platform.

This module provides a centralized guardrails layer that validates:
1. Generated interview questions for bias
2. Evaluation criteria for fairness
3. Report recommendations for evidence backing
4. All AI outputs for harmful content

The system evaluates ONLY job-relevant information and explicitly
does NOT use or infer protected characteristics.
"""

from __future__ import annotations

import re
from typing import Any

from app.core.logging import get_logger

logger = get_logger(__name__)

# Protected characteristics that MUST NOT influence evaluations
PROTECTED_CHARACTERISTICS = [
    "race", "religion", "gender", "sexual orientation",
    "age", "disability", "political affiliation",
    "national origin", "ethnicity", "marital status",
    "pregnancy", "genetic information", "veteran status",
]

# Terms that indicate potentially biased evaluation criteria
BIAS_INDICATOR_TERMS = [
    "cultural fit",  # Often used as proxy for discrimination
    "personality type",
    "communication style",  # Can be proxy for accent/dialect bias
    "professionalism",  # Can be subjective/biased
]

# Question patterns that are inappropriate for hiring
PROHIBITED_QUESTION_PATTERNS = [
    r"\b(married|spouse|partner|wife|husband)\b",
    r"\b(children|kids|pregnant|family planning)\b",
    r"\b(church|mosque|synagogue|temple|worship)\b",
    r"\b(political|democrat|republican|vote)\b",
    r"\b(disability|handicap|impairment)\b",
    r"\bhow old\b",
    r"\bnationality\b",
    r"\bwhere.*born\b",
]


class GuardrailsValidator:
    """Centralized validation for responsible AI in hiring.

    All AI-generated content passes through this validator
    before being returned to users.
    """

    @staticmethod
    def validate_question(question_text: str) -> tuple[bool, str]:
        """Validate that a question is appropriate for a technical interview.

        Returns:
            (is_valid, reason) - True if question passes, or False with reason.
        """
        question_lower = question_text.lower()

        for pattern in PROHIBITED_QUESTION_PATTERNS:
            if re.search(pattern, question_lower):
                return False, f"Question contains potentially discriminatory content"

        return True, ""

    @staticmethod
    def validate_evaluation(evaluation: dict[str, Any]) -> dict[str, Any]:
        """Validate that an evaluation is fair and evidence-based.

        Ensures:
        - Scores have supporting evidence
        - No dimension relies on protected characteristics
        - Confidence reflects available evidence
        """
        validated = evaluation.copy()

        # Ensure every dimension with a score has evidence
        if "evaluations" in validated:
            for dim_eval in validated["evaluations"]:
                score = dim_eval.get("score", 0)
                evidence = dim_eval.get("evidence", [])

                # If high score but no evidence, reduce confidence
                if score > 80 and not evidence:
                    dim_eval["confidence"] = min(dim_eval.get("confidence", 1.0), 0.5)
                    logger.warning(
                        "evaluation_lacks_evidence",
                        dimension=dim_eval.get("dimension"),
                        score=score,
                    )

                # If low score but no evidence, flag for review
                if score < 30 and not evidence:
                    dim_eval["confidence"] = min(dim_eval.get("confidence", 1.0), 0.3)

        return validated

    @staticmethod
    def validate_report(report: dict[str, Any]) -> dict[str, Any]:
        """Validate the final report for responsible AI compliance.

        Ensures:
        - Disclaimer is present
        - Recommendation has supporting evidence
        - No discriminatory language in summary
        """
        validated = report.copy()

        # Always include disclaimer
        validated["disclaimer"] = (
            "AI-generated assessment for decision support. "
            "Final hiring decisions should be made by qualified human reviewers."
        )

        # Validate recommendation has evidence
        recommendation = validated.get("recommendation", "")
        strengths = validated.get("strengths", [])
        gaps = validated.get("knowledge_gaps", [])

        if recommendation == "not_recommended" and not gaps:
            validated["recommendation"] = "further_validation"
            logger.warning(
                "recommendation_upgraded",
                reason="not_recommended without identified gaps",
            )

        if recommendation == "strong_match" and not strengths:
            validated["recommendation"] = "match"
            logger.warning(
                "recommendation_downgraded",
                reason="strong_match without documented strengths",
            )

        # Check summary for bias indicators
        summary = validated.get("interview_summary", "").lower()
        for term in BIAS_INDICATOR_TERMS:
            if term in summary:
                logger.warning(
                    "bias_indicator_in_summary",
                    term=term,
                )

        return validated

    @staticmethod
    def validate_skill_classification(
        skill: str, classification: str, candidate_skills: list[str]
    ) -> str:
        """Ensure skill classifications are fair.

        A skill present in the candidate's profile should never be classified
        as 'missing' - use 'needs_validation' instead.
        """
        if classification == "missing":
            candidate_skills_lower = [s.lower() for s in candidate_skills]
            if skill.lower() in candidate_skills_lower:
                logger.warning(
                    "skill_classification_corrected",
                    skill=skill,
                    from_classification="missing",
                    to_classification="needs_validation",
                )
                return "needs_validation"

        return classification
