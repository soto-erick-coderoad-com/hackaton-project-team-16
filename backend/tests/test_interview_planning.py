"""Tests for Interview Planning Agent."""

import pytest
from unittest.mock import MagicMock

from app.agents.interview_planning.agent import InterviewPlanningAgent
from app.agents.interview_planning.schemas import InterviewPlanOutput, InterviewQuestionOutput
from app.infrastructure.ai.mock_provider import (
    MockLLMProvider,
    MOCK_CANDIDATE_PROFILE,
    MOCK_JOB_PROFILE,
    MOCK_SKILL_GAP,
)


@pytest.fixture
def mock_obs():
    return MagicMock()


@pytest.fixture
def mock_llm():
    return MockLLMProvider()


class TestInterviewPlanningAgent:
    @pytest.mark.asyncio
    async def test_generates_valid_plan(self, mock_llm, mock_obs):
        agent = InterviewPlanningAgent(mock_llm, mock_obs)
        result = await agent.generate_plan(
            candidate_profile=MOCK_CANDIDATE_PROFILE,
            job_profile=MOCK_JOB_PROFILE,
            skill_gap_data=MOCK_SKILL_GAP,
        )

        # Validate structure
        validated = InterviewPlanOutput.model_validate(result)
        assert validated.total_questions == 10
        assert validated.estimated_duration_minutes == 45
        assert len(validated.questions) == 10

    @pytest.mark.asyncio
    async def test_questions_have_required_fields(self, mock_llm, mock_obs):
        agent = InterviewPlanningAgent(mock_llm, mock_obs)
        result = await agent.generate_plan(
            candidate_profile=MOCK_CANDIDATE_PROFILE,
            job_profile=MOCK_JOB_PROFILE,
            skill_gap_data=MOCK_SKILL_GAP,
        )

        for q in result["questions"]:
            assert "question_id" in q
            assert "question" in q
            assert "skill" in q
            assert "difficulty" in q
            assert "category" in q
            assert len(q["question"]) > 10  # Not empty/trivial

    @pytest.mark.asyncio
    async def test_covers_skill_gap_validation(self, mock_llm, mock_obs):
        agent = InterviewPlanningAgent(mock_llm, mock_obs)
        result = await agent.generate_plan(
            candidate_profile=MOCK_CANDIDATE_PROFILE,
            job_profile=MOCK_JOB_PROFILE,
            skill_gap_data=MOCK_SKILL_GAP,
        )

        categories = [q["category"] for q in result["questions"]]
        assert "skill_gap_validation" in categories

    @pytest.mark.asyncio
    async def test_includes_introduction_and_closing(self, mock_llm, mock_obs):
        agent = InterviewPlanningAgent(mock_llm, mock_obs)
        result = await agent.generate_plan(
            candidate_profile=MOCK_CANDIDATE_PROFILE,
            job_profile=MOCK_JOB_PROFILE,
            skill_gap_data=MOCK_SKILL_GAP,
        )

        categories = [q["category"] for q in result["questions"]]
        assert "introduction" in categories
        assert "closing" in categories

    @pytest.mark.asyncio
    async def test_question_ids_are_unique(self, mock_llm, mock_obs):
        agent = InterviewPlanningAgent(mock_llm, mock_obs)
        result = await agent.generate_plan(
            candidate_profile=MOCK_CANDIDATE_PROFILE,
            job_profile=MOCK_JOB_PROFILE,
            skill_gap_data=MOCK_SKILL_GAP,
        )

        ids = [q["question_id"] for q in result["questions"]]
        assert len(ids) == len(set(ids))

    @pytest.mark.asyncio
    async def test_logs_observability(self, mock_llm, mock_obs):
        agent = InterviewPlanningAgent(mock_llm, mock_obs)
        await agent.generate_plan(
            candidate_profile=MOCK_CANDIDATE_PROFILE,
            job_profile=MOCK_JOB_PROFILE,
            skill_gap_data=MOCK_SKILL_GAP,
        )

        mock_obs.log_generation.assert_called_once()
        call_kwargs = mock_obs.log_generation.call_args[1]
        assert call_kwargs["metadata"]["agent"] == "InterviewPlanningAgent"


class TestPlanGuardrails:
    def test_filters_discriminatory_questions(self):
        """Questions about protected characteristics should be removed."""
        agent = InterviewPlanningAgent(MagicMock(), MagicMock())

        plan = InterviewPlanOutput(
            questions=[
                InterviewQuestionOutput(
                    question_id="q1",
                    category="introduction",
                    skill="General",
                    difficulty="easy",
                    question="Tell me about your technical background.",
                ),
                InterviewQuestionOutput(
                    question_id="q2",
                    category="introduction",
                    skill="General",
                    difficulty="easy",
                    question="Are you married and do you plan to have children soon?",
                ),
            ],
            total_questions=2,
            estimated_duration_minutes=30,
        )

        result = agent._apply_guardrails(plan, {}, {})
        assert len(result.questions) == 1
        assert result.questions[0].question_id == "q1"
        assert result.total_questions == 1

    def test_fixes_duplicate_question_ids(self):
        agent = InterviewPlanningAgent(MagicMock(), MagicMock())

        plan = InterviewPlanOutput(
            questions=[
                InterviewQuestionOutput(
                    question_id="q1", category="intro", skill="A",
                    difficulty="easy", question="Q1",
                ),
                InterviewQuestionOutput(
                    question_id="q1", category="tech", skill="B",
                    difficulty="medium", question="Q2",
                ),
            ],
            total_questions=2,
            estimated_duration_minutes=30,
        )

        result = agent._apply_guardrails(plan, {}, {})
        ids = [q.question_id for q in result.questions]
        assert len(ids) == len(set(ids))

    def test_clamps_duration(self):
        agent = InterviewPlanningAgent(MagicMock(), MagicMock())

        plan = InterviewPlanOutput(
            questions=[],
            total_questions=0,
            estimated_duration_minutes=200,  # Way too long
        )

        result = agent._apply_guardrails(plan, {}, {})
        assert result.estimated_duration_minutes == 90
