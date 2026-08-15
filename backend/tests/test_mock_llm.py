"""Tests for the mock LLM provider to verify deterministic behavior."""

import pytest

from app.infrastructure.ai.mock_provider import (
    MockLLMProvider,
    MOCK_CANDIDATE_PROFILE,
    MOCK_JOB_PROFILE,
    MOCK_SKILL_GAP,
    MOCK_INTERVIEW_PLAN,
    MOCK_REPORT,
)


@pytest.fixture
def provider():
    return MockLLMProvider()


@pytest.mark.asyncio
async def test_candidate_analysis(provider):
    result = await provider.generate_structured(
        prompt="Analyze this candidate resume text here",
        response_schema=dict,
    )
    assert result["name"] == "Alex Rodriguez"
    assert result["years_of_experience"] == 7
    assert "Playwright" in result["technical_skills"]


@pytest.mark.asyncio
async def test_job_analysis(provider):
    result = await provider.generate_structured(
        prompt="Analyze this job description requirements",
        response_schema=dict,
    )
    assert result["title"] == "Senior QA Automation Engineer"
    assert "Playwright" in result["required_skills"]


@pytest.mark.asyncio
async def test_skill_gap_analysis(provider):
    result = await provider.generate_structured(
        prompt="Perform a skill_gap analysis comparing",
        response_schema=dict,
    )
    assert "overall_match_score" in result
    assert result["overall_match_score"] == 78.5
    assert len(result["skill_matches"]) > 0


@pytest.mark.asyncio
async def test_interview_plan_generation(provider):
    result = await provider.generate_structured(
        prompt="Generate a personalized interview_plan",
        response_schema=dict,
    )
    assert "questions" in result
    assert result["total_questions"] == 10
    assert result["questions"][0]["question_id"] == "q1"


@pytest.mark.asyncio
async def test_report_generation(provider):
    result = await provider.generate_structured(
        prompt="Generate a comprehensive report",
        response_schema=dict,
    )
    assert result["recommendation"] == "match"
    assert result["overall_match_score"] == 79.5
    assert len(result["skill_evaluations"]) > 0


@pytest.mark.asyncio
async def test_evaluation(provider):
    result = await provider.generate_structured(
        prompt="Evaluate the following candidate answer to this question",
        response_schema=dict,
    )
    assert "evaluations" in result
    assert result["evaluations"][0]["score"] > 0
