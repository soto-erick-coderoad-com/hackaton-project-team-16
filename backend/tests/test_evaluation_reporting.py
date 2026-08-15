"""Tests for Evaluation Agent and Reporting Agent."""

import pytest
from unittest.mock import MagicMock

from app.agents.evaluation.agent import EvaluationAgent
from app.agents.evaluation.schemas import AnswerEvaluationResult, DimensionEvaluation
from app.agents.reporting.agent import ReportingAgent
from app.agents.reporting.schemas import InterviewReportOutput, SkillEvaluationOutput
from app.infrastructure.ai.mock_provider import (
    MockLLMProvider,
    MOCK_CANDIDATE_PROFILE,
    MOCK_JOB_PROFILE,
    MOCK_SKILL_GAP,
    MOCK_INTERVIEW_PLAN,
)


@pytest.fixture
def mock_obs():
    return MagicMock()


@pytest.fixture
def mock_llm():
    return MockLLMProvider()


# ---- Evaluation Agent ----


class TestEvaluationAgent:
    @pytest.mark.asyncio
    async def test_evaluate_answer_returns_valid_result(self, mock_llm, mock_obs):
        agent = EvaluationAgent(mock_llm, mock_obs)
        result = await agent.evaluate_answer(
            question={"question_id": "q1", "question": "Tell me about Playwright"},
            answer_text="I have 3 years of Playwright experience...",
            job_profile=MOCK_JOB_PROFILE,
        )

        assert isinstance(result, AnswerEvaluationResult)
        assert len(result.evaluations) > 0
        assert all(0 <= e.score <= 100 for e in result.evaluations)
        assert all(0 <= e.confidence <= 1.0 for e in result.evaluations)

    @pytest.mark.asyncio
    async def test_evaluate_logs_observability(self, mock_llm, mock_obs):
        agent = EvaluationAgent(mock_llm, mock_obs)
        await agent.evaluate_answer(
            question={"question_id": "q2", "question": "Explain Docker"},
            answer_text="Docker containers...",
            job_profile={},
        )

        mock_obs.log_generation.assert_called_once()
        call_kwargs = mock_obs.log_generation.call_args[1]
        assert call_kwargs["metadata"]["agent"] == "EvaluationAgent"

    def test_guardrails_clamp_scores(self):
        agent = EvaluationAgent(MagicMock(), MagicMock())
        result = AnswerEvaluationResult(
            evaluations=[
                DimensionEvaluation(dimension="test", score=150, confidence=1.5),
                DimensionEvaluation(dimension="test2", score=-10, confidence=-0.2),
            ]
        )

        clamped = agent._apply_guardrails(result)
        assert clamped.evaluations[0].score == 100
        assert clamped.evaluations[0].confidence == 1.0
        assert clamped.evaluations[1].score == 0
        assert clamped.evaluations[1].confidence == 0.0


# ---- Reporting Agent ----


class TestReportingAgent:
    @pytest.mark.asyncio
    async def test_generate_report_returns_valid_output(self, mock_llm, mock_obs):
        agent = ReportingAgent(mock_llm, mock_obs)
        result = await agent.generate_report(
            candidate_profile=MOCK_CANDIDATE_PROFILE,
            job_profile=MOCK_JOB_PROFILE,
            skill_gap_data=MOCK_SKILL_GAP,
            interview_plan=MOCK_INTERVIEW_PLAN,
            interview_state={"answers": [{"question_id": "q1", "answer_text": "test"}]},
        )

        assert result["candidate_name"] == "Alex Rodriguez"
        assert result["position"] == "Senior QA Automation Engineer"
        assert 0 <= result["overall_match_score"] <= 100
        assert result["recommendation"] in (
            "strong_match", "match", "further_validation", "not_recommended"
        )
        assert result["disclaimer"] == ReportingAgent.DISCLAIMER

    @pytest.mark.asyncio
    async def test_report_includes_required_sections(self, mock_llm, mock_obs):
        agent = ReportingAgent(mock_llm, mock_obs)
        result = await agent.generate_report(
            candidate_profile=MOCK_CANDIDATE_PROFILE,
            job_profile=MOCK_JOB_PROFILE,
            skill_gap_data=MOCK_SKILL_GAP,
            interview_plan=MOCK_INTERVIEW_PLAN,
            interview_state={"answers": []},
        )

        # Required sections
        assert "strengths" in result
        assert "knowledge_gaps" in result
        assert "skill_evaluations" in result
        assert "interview_summary" in result
        assert "validated_experience" in result
        assert "areas_requiring_validation" in result

    @pytest.mark.asyncio
    async def test_report_logs_observability(self, mock_llm, mock_obs):
        agent = ReportingAgent(mock_llm, mock_obs)
        await agent.generate_report(
            candidate_profile=MOCK_CANDIDATE_PROFILE,
            job_profile=MOCK_JOB_PROFILE,
            skill_gap_data={},
            interview_plan={},
            interview_state={"answers": []},
        )

        mock_obs.log_generation.assert_called_once()
        call_kwargs = mock_obs.log_generation.call_args[1]
        assert call_kwargs["metadata"]["agent"] == "ReportingAgent"

    def test_guardrails_clamp_report_scores(self):
        agent = ReportingAgent(MagicMock(), MagicMock())
        report = InterviewReportOutput(
            candidate_name="Test",
            position="Engineer",
            overall_match_score=150,
            technical_score=-10,
            problem_solving_score=200,
            communication_score=50,
            recommendation="invalid_value",
        )

        result = agent._apply_guardrails(report, {"name": "Real Name"}, {"title": "Real Title"})
        assert result.overall_match_score == 100
        assert result.technical_score == 0
        assert result.problem_solving_score == 100
        assert result.communication_score == 50
        assert result.recommendation == "further_validation"
        assert result.candidate_name == "Real Name"
        assert result.position == "Real Title"

    def test_disclaimer_is_present(self):
        assert "decision support" in ReportingAgent.DISCLAIMER
        assert "human reviewers" in ReportingAgent.DISCLAIMER
