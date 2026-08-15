"""Tests for the Adaptive Interview Agent."""

import pytest
from unittest.mock import AsyncMock, MagicMock

from app.agents.interview.agent import AdaptiveInterviewAgent
from app.agents.interview.schemas import AnswerEvaluationOutput, InterviewDecision
from app.infrastructure.ai.mock_provider import MockLLMProvider


@pytest.fixture
def mock_obs():
    return MagicMock()


@pytest.fixture
def mock_llm():
    return MockLLMProvider()


@pytest.fixture
def sample_question():
    return {
        "question_id": "q2",
        "category": "technical_fundamentals",
        "skill": "Playwright",
        "difficulty": "medium",
        "question": "How do you handle authentication in Playwright tests?",
    }


@pytest.fixture
def sample_state():
    return {
        "current_question_index": 1,
        "total_questions": 10,
        "answers": [{"question_id": "q1", "answer_text": "I led..."}],
        "evaluated_skills": ["General"],
        "current_difficulty": "medium",
    }


@pytest.fixture
def sample_questions():
    return [
        {"question_id": f"q{i}", "skill": f"Skill{i}", "difficulty": "medium"}
        for i in range(1, 11)
    ]


class TestAdaptiveInterviewAgent:
    @pytest.mark.asyncio
    async def test_evaluate_and_decide_returns_decision(
        self, mock_llm, mock_obs, sample_question, sample_state, sample_questions
    ):
        agent = AdaptiveInterviewAgent(mock_llm, mock_obs)
        decision = await agent.evaluate_and_decide(
            current_question=sample_question,
            answer_text="I use storageState to save and restore authentication state.",
            interview_state=sample_state,
            job_profile={"title": "Senior QA Engineer"},
            planned_questions=sample_questions,
        )

        assert isinstance(decision, InterviewDecision)
        assert decision.action in (
            "ask_follow_up", "move_to_next_topic",
            "increase_difficulty", "decrease_difficulty",
            "clarify", "end_interview",
        )

    @pytest.mark.asyncio
    async def test_logs_observability(
        self, mock_llm, mock_obs, sample_question, sample_state, sample_questions
    ):
        agent = AdaptiveInterviewAgent(mock_llm, mock_obs)
        await agent.evaluate_and_decide(
            current_question=sample_question,
            answer_text="My answer about auth.",
            interview_state=sample_state,
            job_profile={},
            planned_questions=sample_questions,
        )

        mock_obs.log_generation.assert_called_once()
        call_kwargs = mock_obs.log_generation.call_args[1]
        assert call_kwargs["metadata"]["agent"] == "AdaptiveInterviewAgent"


class TestAdaptiveDecisionLogic:
    def test_end_interview_at_last_question(self):
        agent = AdaptiveInterviewAgent(MagicMock(), MagicMock())

        evaluation = AnswerEvaluationOutput(
            score=80,
            confidence=0.8,
            next_action="move_to_next_topic",
        )

        decision = agent._make_decision(
            evaluation=evaluation,
            current_idx=9,  # Last question (0-indexed, total=10)
            total_questions=10,
            planned_questions=[{} for _ in range(10)],
            current_difficulty="medium",
        )

        assert decision.action == "end_interview"

    def test_follow_up_with_custom_question(self):
        agent = AdaptiveInterviewAgent(MagicMock(), MagicMock())

        evaluation = AnswerEvaluationOutput(
            score=90,
            confidence=0.9,
            next_action="ask_follow_up",
            follow_up_question="Can you explain how you handle parallel test isolation?",
        )

        decision = agent._make_decision(
            evaluation=evaluation,
            current_idx=2,
            total_questions=10,
            planned_questions=[{} for _ in range(10)],
            current_difficulty="medium",
        )

        assert decision.action == "ask_follow_up"
        assert "parallel" in decision.custom_question

    def test_increase_difficulty(self):
        agent = AdaptiveInterviewAgent(MagicMock(), MagicMock())

        evaluation = AnswerEvaluationOutput(
            score=95,
            confidence=0.9,
            next_action="increase_difficulty",
            reasoning="Excellent answer, candidate should be challenged further.",
        )

        decision = agent._make_decision(
            evaluation=evaluation,
            current_idx=3,
            total_questions=10,
            planned_questions=[{} for _ in range(10)],
            current_difficulty="medium",
        )

        assert decision.action == "increase_difficulty"
        assert decision.difficulty_adjustment == "hard"

    def test_decrease_difficulty(self):
        agent = AdaptiveInterviewAgent(MagicMock(), MagicMock())

        evaluation = AnswerEvaluationOutput(
            score=30,
            confidence=0.7,
            next_action="decrease_difficulty",
            reasoning="Candidate struggled significantly.",
        )

        decision = agent._make_decision(
            evaluation=evaluation,
            current_idx=4,
            total_questions=10,
            planned_questions=[{} for _ in range(10)],
            current_difficulty="hard",
        )

        assert decision.action == "decrease_difficulty"
        assert decision.difficulty_adjustment == "medium"

    def test_difficulty_increase_caps_at_expert(self):
        assert AdaptiveInterviewAgent._increase_difficulty("expert") == "expert"

    def test_difficulty_decrease_caps_at_easy(self):
        assert AdaptiveInterviewAgent._decrease_difficulty("easy") == "easy"
