"""Tests for the Interview State Machine."""

import pytest

from app.domain.enums import InterviewStatus
from app.domain.state_machine import InterviewStateMachine, VALID_TRANSITIONS


class TestStateMachineTransitions:
    """Test valid and invalid state transitions."""

    def test_draft_to_documents_uploaded(self):
        result = InterviewStateMachine.transition(
            InterviewStatus.DRAFT, InterviewStatus.DOCUMENTS_UPLOADED
        )
        assert result == InterviewStatus.DOCUMENTS_UPLOADED

    def test_documents_uploaded_to_analyzing(self):
        result = InterviewStateMachine.transition(
            InterviewStatus.DOCUMENTS_UPLOADED, InterviewStatus.ANALYZING
        )
        assert result == InterviewStatus.ANALYZING

    def test_analyzing_to_analysis_ready(self):
        result = InterviewStateMachine.transition(
            InterviewStatus.ANALYZING, InterviewStatus.ANALYSIS_READY
        )
        assert result == InterviewStatus.ANALYSIS_READY

    def test_analysis_ready_to_planning(self):
        result = InterviewStateMachine.transition(
            InterviewStatus.ANALYSIS_READY, InterviewStatus.PLANNING
        )
        assert result == InterviewStatus.PLANNING

    def test_planning_to_ready(self):
        result = InterviewStateMachine.transition(
            InterviewStatus.PLANNING, InterviewStatus.READY
        )
        assert result == InterviewStatus.READY

    def test_ready_to_in_progress(self):
        result = InterviewStateMachine.transition(
            InterviewStatus.READY, InterviewStatus.IN_PROGRESS
        )
        assert result == InterviewStatus.IN_PROGRESS

    def test_in_progress_to_completed(self):
        result = InterviewStateMachine.transition(
            InterviewStatus.IN_PROGRESS, InterviewStatus.COMPLETED
        )
        assert result == InterviewStatus.COMPLETED

    def test_in_progress_to_paused(self):
        result = InterviewStateMachine.transition(
            InterviewStatus.IN_PROGRESS, InterviewStatus.PAUSED
        )
        assert result == InterviewStatus.PAUSED

    def test_paused_to_in_progress(self):
        result = InterviewStateMachine.transition(
            InterviewStatus.PAUSED, InterviewStatus.IN_PROGRESS
        )
        assert result == InterviewStatus.IN_PROGRESS

    def test_completed_to_evaluating(self):
        result = InterviewStateMachine.transition(
            InterviewStatus.COMPLETED, InterviewStatus.EVALUATING
        )
        assert result == InterviewStatus.EVALUATING

    def test_evaluating_to_report_ready(self):
        result = InterviewStateMachine.transition(
            InterviewStatus.EVALUATING, InterviewStatus.REPORT_READY
        )
        assert result == InterviewStatus.REPORT_READY

    def test_any_state_to_failed(self):
        """All non-terminal states can transition to FAILED."""
        non_terminal = [
            s for s in InterviewStatus
            if s not in (InterviewStatus.REPORT_READY, InterviewStatus.FAILED)
        ]
        for state in non_terminal:
            result = InterviewStateMachine.transition(state, InterviewStatus.FAILED)
            assert result == InterviewStatus.FAILED


class TestStateMachineInvalidTransitions:
    """Test that invalid transitions are rejected."""

    def test_cannot_skip_analyzing(self):
        with pytest.raises(ValueError, match="Invalid state transition"):
            InterviewStateMachine.transition(
                InterviewStatus.DOCUMENTS_UPLOADED, InterviewStatus.READY
            )

    def test_cannot_go_backwards(self):
        with pytest.raises(ValueError, match="Invalid state transition"):
            InterviewStateMachine.transition(
                InterviewStatus.ANALYSIS_READY, InterviewStatus.DRAFT
            )

    def test_cannot_start_from_draft(self):
        with pytest.raises(ValueError, match="Invalid state transition"):
            InterviewStateMachine.transition(
                InterviewStatus.DRAFT, InterviewStatus.IN_PROGRESS
            )

    def test_report_ready_is_terminal(self):
        with pytest.raises(ValueError, match="Invalid state transition"):
            InterviewStateMachine.transition(
                InterviewStatus.REPORT_READY, InterviewStatus.DRAFT
            )

    def test_failed_is_terminal(self):
        with pytest.raises(ValueError, match="Invalid state transition"):
            InterviewStateMachine.transition(
                InterviewStatus.FAILED, InterviewStatus.DRAFT
            )


class TestStateMachineHelpers:
    def test_can_transition_returns_bool(self):
        assert InterviewStateMachine.can_transition(
            InterviewStatus.DRAFT, InterviewStatus.DOCUMENTS_UPLOADED
        ) is True
        assert InterviewStateMachine.can_transition(
            InterviewStatus.DRAFT, InterviewStatus.IN_PROGRESS
        ) is False

    def test_is_terminal(self):
        assert InterviewStateMachine.is_terminal(InterviewStatus.REPORT_READY) is True
        assert InterviewStateMachine.is_terminal(InterviewStatus.FAILED) is True
        assert InterviewStateMachine.is_terminal(InterviewStatus.DRAFT) is False

    def test_is_active(self):
        assert InterviewStateMachine.is_active(InterviewStatus.IN_PROGRESS) is True
        assert InterviewStateMachine.is_active(InterviewStatus.PAUSED) is True
        assert InterviewStateMachine.is_active(InterviewStatus.READY) is False

    def test_get_allowed_transitions(self):
        allowed = InterviewStateMachine.get_allowed_transitions(InterviewStatus.IN_PROGRESS)
        assert InterviewStatus.PAUSED in allowed
        assert InterviewStatus.COMPLETED in allowed
        assert InterviewStatus.FAILED in allowed
        assert InterviewStatus.DRAFT not in allowed
