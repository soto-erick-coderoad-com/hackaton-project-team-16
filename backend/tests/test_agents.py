"""Tests for AI agent logic and structured outputs."""

import pytest
from unittest.mock import AsyncMock, MagicMock

from app.agents.candidate_analysis.agent import CandidateAnalysisAgent
from app.agents.candidate_analysis.schemas import CandidateProfileOutput, JobProfileOutput
from app.agents.skill_gap.agent import SkillGapAgent
from app.agents.skill_gap.schemas import SkillGapAnalysisOutput, SkillMatchOutput
from app.infrastructure.ai.mock_provider import (
    MockLLMProvider,
    MOCK_CANDIDATE_PROFILE,
    MOCK_JOB_PROFILE,
    MOCK_SKILL_GAP,
)


@pytest.fixture
def mock_obs():
    obs = MagicMock()
    return obs


@pytest.fixture
def mock_llm():
    return MockLLMProvider()


# ---- CandidateAnalysisAgent Tests ----


class TestCandidateAnalysisAgent:
    @pytest.mark.asyncio
    async def test_analyze_resume_returns_valid_schema(self, mock_llm, mock_obs):
        agent = CandidateAnalysisAgent(mock_llm, mock_obs)
        result = await agent.analyze_resume("Sample resume text for a candidate")

        # Validate output conforms to schema
        validated = CandidateProfileOutput.model_validate(result)
        assert validated.name == "Alex Rodriguez"
        assert validated.years_of_experience == 7
        assert "Playwright" in validated.technical_skills
        assert "TypeScript" in validated.programming_languages

    @pytest.mark.asyncio
    async def test_analyze_job_description_returns_valid_schema(self, mock_llm, mock_obs):
        agent = CandidateAnalysisAgent(mock_llm, mock_obs)
        result = await agent.analyze_job_description("Sample job description text")

        validated = JobProfileOutput.model_validate(result)
        assert validated.title == "Senior QA Automation Engineer"
        assert "Playwright" in validated.required_skills
        assert validated.required_experience_years == 5

    @pytest.mark.asyncio
    async def test_analyze_resume_logs_observability(self, mock_llm, mock_obs):
        agent = CandidateAnalysisAgent(mock_llm, mock_obs)
        await agent.analyze_resume("Sample resume text")

        mock_obs.log_generation.assert_called_once()
        call_kwargs = mock_obs.log_generation.call_args
        assert call_kwargs[1]["name"] == "candidate_analysis"
        assert call_kwargs[1]["metadata"]["agent"] == "CandidateAnalysisAgent"


# ---- SkillGapAgent Tests ----


class TestSkillGapAgent:
    @pytest.mark.asyncio
    async def test_analyze_returns_valid_schema(self, mock_llm, mock_obs):
        agent = SkillGapAgent(mock_llm, mock_obs)
        result = await agent.analyze(MOCK_CANDIDATE_PROFILE, MOCK_JOB_PROFILE)

        validated = SkillGapAnalysisOutput.model_validate(result)
        assert validated.overall_match_score == 78.5
        assert len(validated.skill_matches) > 0
        assert len(validated.skill_gaps) > 0
        assert len(validated.priority_validation_areas) > 0

    @pytest.mark.asyncio
    async def test_analyze_clamps_score(self, mock_obs):
        """Score should be bounded between 0 and 100."""
        llm = AsyncMock()
        llm.generate_structured.return_value = {
            "overall_match_score": 150,  # Invalid - over 100
            "skill_matches": [],
            "skill_gaps": [],
            "priority_validation_areas": [],
        }

        agent = SkillGapAgent(llm, mock_obs)
        result = await agent.analyze(
            {"technical_skills": [], "programming_languages": [], "frameworks": [], "tools": []},
            {"required_skills": []},
        )

        assert result["overall_match_score"] == 100  # Clamped

    @pytest.mark.asyncio
    async def test_guardrails_correct_false_missing(self, mock_obs):
        """If a skill is in the candidate profile but marked 'missing', correct to 'needs_validation'."""
        llm = AsyncMock()
        llm.generate_structured.return_value = {
            "overall_match_score": 70,
            "skill_matches": [],
            "skill_gaps": [
                {"skill": "Docker", "level": "missing", "evidence": "Not found"},
            ],
            "priority_validation_areas": ["Docker"],
        }

        candidate_profile = {
            "technical_skills": ["Docker"],  # Candidate HAS Docker
            "programming_languages": [],
            "frameworks": [],
            "tools": ["Docker"],
        }
        job_profile = {"required_skills": ["Docker"]}

        agent = SkillGapAgent(llm, mock_obs)
        result = await agent.analyze(candidate_profile, job_profile)

        # Docker should be upgraded from "missing" to "needs_validation"
        docker_gap = next(g for g in result["skill_gaps"] if g["skill"] == "Docker")
        assert docker_gap["level"] == "needs_validation"

    @pytest.mark.asyncio
    async def test_analyze_logs_observability(self, mock_llm, mock_obs):
        agent = SkillGapAgent(mock_llm, mock_obs)
        await agent.analyze(MOCK_CANDIDATE_PROFILE, MOCK_JOB_PROFILE)

        mock_obs.log_generation.assert_called_once()
        call_kwargs = mock_obs.log_generation.call_args
        assert call_kwargs[1]["metadata"]["agent"] == "SkillGapAgent"


# ---- Schema Validation Tests ----


class TestSchemaValidation:
    def test_candidate_profile_handles_missing_fields(self):
        """Schema should handle partial data with defaults."""
        minimal = {"name": "Test Candidate"}
        validated = CandidateProfileOutput.model_validate(minimal)
        assert validated.name == "Test Candidate"
        assert validated.years_of_experience == 0
        assert validated.technical_skills == []

    def test_job_profile_handles_missing_fields(self):
        minimal = {"title": "Engineer"}
        validated = JobProfileOutput.model_validate(minimal)
        assert validated.title == "Engineer"
        assert validated.required_skills == []

    def test_skill_gap_accepts_out_of_range_score_for_guardrail_clamping(self):
        """Score out of range is accepted by schema (clamped by agent guardrails)."""
        result = SkillGapAnalysisOutput.model_validate({
            "overall_match_score": -5,
            "skill_matches": [],
            "skill_gaps": [],
            "priority_validation_areas": [],
        })
        # Schema accepts it; the agent guardrails will clamp it
        assert result.overall_match_score == -5

    def test_skill_match_output_validates(self):
        match = SkillMatchOutput(
            skill="Python",
            level="strong_match",
            evidence="5 years of Python experience",
        )
        assert match.skill == "Python"
        assert match.level == "strong_match"
