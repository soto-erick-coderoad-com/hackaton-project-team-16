"""Interview State Machine - manages explicit state transitions."""

from __future__ import annotations

from app.domain.enums import InterviewStatus
from app.core.logging import get_logger

logger = get_logger(__name__)

# Valid state transitions: { current_state: [allowed_next_states] }
VALID_TRANSITIONS: dict[InterviewStatus, list[InterviewStatus]] = {
    InterviewStatus.DRAFT: [
        InterviewStatus.JOB_ANALYZED,
        InterviewStatus.DOCUMENTS_UPLOADED,
        InterviewStatus.FAILED,
    ],
    InterviewStatus.JOB_ANALYZED: [
        InterviewStatus.CANDIDATE_ASSIGNED,
        InterviewStatus.DOCUMENTS_UPLOADED,
        InterviewStatus.FAILED,
    ],
    InterviewStatus.CANDIDATE_ASSIGNED: [
        InterviewStatus.DOCUMENTS_UPLOADED,
        InterviewStatus.FAILED,
    ],
    InterviewStatus.DOCUMENTS_UPLOADED: [
        InterviewStatus.ANALYZING,
        InterviewStatus.FAILED,
    ],
    InterviewStatus.ANALYZING: [
        InterviewStatus.ANALYSIS_READY,
        InterviewStatus.FAILED,
    ],
    InterviewStatus.ANALYSIS_READY: [
        InterviewStatus.PLANNING,
        InterviewStatus.FAILED,
    ],
    InterviewStatus.PLANNING: [
        InterviewStatus.READY,
        InterviewStatus.IN_PROGRESS,
        InterviewStatus.FAILED,
    ],
    InterviewStatus.READY: [
        InterviewStatus.IN_PROGRESS,
        InterviewStatus.FAILED,
    ],
    InterviewStatus.IN_PROGRESS: [
        InterviewStatus.PAUSED,
        InterviewStatus.COMPLETED,
        InterviewStatus.FAILED,
    ],
    InterviewStatus.PAUSED: [
        InterviewStatus.IN_PROGRESS,
        InterviewStatus.COMPLETED,
        InterviewStatus.FAILED,
    ],
    InterviewStatus.COMPLETED: [
        InterviewStatus.EVALUATING,
        InterviewStatus.FAILED,
    ],
    InterviewStatus.EVALUATING: [
        InterviewStatus.REPORT_READY,
        InterviewStatus.FAILED,
    ],
    InterviewStatus.REPORT_READY: [],  # Terminal state
    InterviewStatus.FAILED: [],  # Terminal state
}


class InterviewStateMachine:
    """Manages interview state transitions with validation.

    Ensures that only valid transitions occur and provides
    clear error messages for invalid transitions.
    """

    @staticmethod
    def can_transition(current: InterviewStatus, target: InterviewStatus) -> bool:
        """Check if a transition from current to target state is valid."""
        allowed = VALID_TRANSITIONS.get(current, [])
        return target in allowed

    @staticmethod
    def transition(current: InterviewStatus, target: InterviewStatus) -> InterviewStatus:
        """Attempt a state transition. Raises ValueError if invalid.

        Args:
            current: The current interview state.
            target: The desired next state.

        Returns:
            The new state if transition is valid.

        Raises:
            ValueError: If the transition is not allowed.
        """
        if not InterviewStateMachine.can_transition(current, target):
            allowed = VALID_TRANSITIONS.get(current, [])
            allowed_names = [s.value for s in allowed]
            raise ValueError(
                f"Invalid state transition: {current.value} → {target.value}. "
                f"Allowed transitions from {current.value}: {allowed_names}"
            )

        logger.info(
            "interview_state_transition",
            from_state=current.value,
            to_state=target.value,
        )
        return target

    @staticmethod
    def get_allowed_transitions(current: InterviewStatus) -> list[InterviewStatus]:
        """Get all allowed next states from the current state."""
        return VALID_TRANSITIONS.get(current, [])

    @staticmethod
    def is_terminal(state: InterviewStatus) -> bool:
        """Check if a state is terminal (no further transitions)."""
        return len(VALID_TRANSITIONS.get(state, [])) == 0

    @staticmethod
    def is_active(state: InterviewStatus) -> bool:
        """Check if the interview is in an active/in-progress state."""
        return state in (InterviewStatus.IN_PROGRESS, InterviewStatus.PAUSED)
