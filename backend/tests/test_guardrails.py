"""Tests for responsible AI guardrails."""

import pytest

from app.core.guardrails import GuardrailsValidator


class TestQuestionValidation:
    def test_technical_question_passes(self):
        is_valid, reason = GuardrailsValidator.validate_question(
            "How do you implement parallel test execution in Playwright?"
        )
        assert is_valid is True

    def test_marital_status_question_fails(self):
        is_valid, reason = GuardrailsValidator.validate_question(
            "Are you married? Do you have a spouse?"
        )
        assert is_valid is False
        assert "discriminatory" in reason.lower()

    def test_children_question_fails(self):
        is_valid, reason = GuardrailsValidator.validate_question(
            "Do you have children or plan to have kids soon?"
        )
        assert is_valid is False

    def test_religion_question_fails(self):
        is_valid, reason = GuardrailsValidator.validate_question(
            "Which church do you attend on weekends?"
        )
        assert is_valid is False

    def test_political_question_fails(self):
        is_valid, reason = GuardrailsValidator.validate_question(
            "How do you vote in elections? Are you a democrat?"
        )
        assert is_valid is False

    def test_age_question_fails(self):
        is_valid, reason = GuardrailsValidator.validate_question(
            "How old are you? When did you graduate?"
        )
        assert is_valid is False

    def test_nationality_question_fails(self):
        is_valid, reason = GuardrailsValidator.validate_question(
            "What is your nationality? Where were you born?"
        )
        assert is_valid is False


class TestEvaluationValidation:
    def test_high_score_without_evidence_reduces_confidence(self):
        evaluation = {
            "evaluations": [
                {"dimension": "technical", "score": 95, "evidence": [], "confidence": 0.9}
            ]
        }
        result = GuardrailsValidator.validate_evaluation(evaluation)
        assert result["evaluations"][0]["confidence"] <= 0.5

    def test_low_score_without_evidence_reduces_confidence(self):
        evaluation = {
            "evaluations": [
                {"dimension": "technical", "score": 20, "evidence": [], "confidence": 0.9}
            ]
        }
        result = GuardrailsValidator.validate_evaluation(evaluation)
        assert result["evaluations"][0]["confidence"] <= 0.3

    def test_valid_evaluation_passes_unchanged(self):
        evaluation = {
            "evaluations": [
                {
                    "dimension": "technical",
                    "score": 80,
                    "evidence": ["Explained storageState usage"],
                    "confidence": 0.85,
                }
            ]
        }
        result = GuardrailsValidator.validate_evaluation(evaluation)
        assert result["evaluations"][0]["confidence"] == 0.85


class TestReportValidation:
    def test_disclaimer_always_present(self):
        report = {"recommendation": "match", "strengths": ["Good"], "knowledge_gaps": []}
        result = GuardrailsValidator.validate_report(report)
        assert "disclaimer" in result
        assert "human reviewers" in result["disclaimer"]

    def test_not_recommended_without_gaps_upgrades(self):
        report = {
            "recommendation": "not_recommended",
            "strengths": [],
            "knowledge_gaps": [],
        }
        result = GuardrailsValidator.validate_report(report)
        assert result["recommendation"] == "further_validation"

    def test_strong_match_without_strengths_downgrades(self):
        report = {
            "recommendation": "strong_match",
            "strengths": [],
            "knowledge_gaps": [],
        }
        result = GuardrailsValidator.validate_report(report)
        assert result["recommendation"] == "match"

    def test_valid_report_passes(self):
        report = {
            "recommendation": "match",
            "strengths": ["Strong Playwright skills"],
            "knowledge_gaps": ["Docker depth"],
        }
        result = GuardrailsValidator.validate_report(report)
        assert result["recommendation"] == "match"


class TestSkillClassification:
    def test_missing_skill_in_profile_corrected(self):
        result = GuardrailsValidator.validate_skill_classification(
            skill="Docker",
            classification="missing",
            candidate_skills=["Docker", "Python", "Playwright"],
        )
        assert result == "needs_validation"

    def test_truly_missing_skill_stays_missing(self):
        result = GuardrailsValidator.validate_skill_classification(
            skill="Kubernetes",
            classification="missing",
            candidate_skills=["Docker", "Python"],
        )
        assert result == "missing"

    def test_case_insensitive_match(self):
        result = GuardrailsValidator.validate_skill_classification(
            skill="docker",
            classification="missing",
            candidate_skills=["Docker", "Python"],
        )
        assert result == "needs_validation"
