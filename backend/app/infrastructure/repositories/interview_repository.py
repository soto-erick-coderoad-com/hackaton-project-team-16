from __future__ import annotations
"""SQLAlchemy implementation of InterviewRepository."""

import uuid
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.interfaces import InterviewRepository
from app.domain.enums import InterviewStatus
from app.infrastructure.database.models import (
    EvaluationModel,
    InterviewAnswerModel,
    InterviewModel,
    InterviewQuestionModel,
    InterviewReportModel,
)


class SQLAlchemyInterviewRepository(InterviewRepository):
    """PostgreSQL implementation of the interview repository."""

    def __init__(self, session: AsyncSession):
        self._session = session

    async def create(self, data: dict[str, Any]) -> dict[str, Any]:
        interview = InterviewModel(
            id=uuid.uuid4(),
            title=data.get("title"),
            status="draft",
            recruiter_id=data.get("recruiter_id"),
            user_id=data.get("user_id"),
            interview_plan=data.get("interview_plan"),
        )
        self._session.add(interview)
        await self._session.flush()
        await self._session.refresh(interview)
        return self._to_dict(interview)

    async def get_by_id(self, interview_id: UUID) -> dict[str, Any] | None:
        stmt = (
            select(InterviewModel)
            .where(InterviewModel.id == interview_id)
        )
        result = await self._session.execute(stmt)
        interview = result.scalar_one_or_none()
        if interview is None:
            return None
        return self._to_detail_dict(interview)

    async def update(self, interview_id: UUID, data: dict[str, Any]) -> dict[str, Any]:
        stmt = select(InterviewModel).where(InterviewModel.id == interview_id)
        result = await self._session.execute(stmt)
        interview = result.scalar_one_or_none()
        if interview is None:
            raise ValueError(f"Interview {interview_id} not found")

        for key, value in data.items():
            if hasattr(interview, key):
                setattr(interview, key, value)

        await self._session.flush()
        await self._session.refresh(interview)
        return self._to_dict(interview)

    async def list_all(self, limit: int = 50, offset: int = 0) -> list[dict[str, Any]]:
        stmt = (
            select(InterviewModel)
            .order_by(InterviewModel.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self._session.execute(stmt)
        interviews = result.scalars().all()
        return [self._to_list_dict(i) for i in interviews]

    async def list_by_recruiter(self, recruiter_id: uuid.UUID, limit: int = 50, offset: int = 0) -> list[dict[str, Any]]:
        stmt = (
            select(InterviewModel)
            .where(InterviewModel.recruiter_id == recruiter_id)
            .order_by(InterviewModel.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self._session.execute(stmt)
        interviews = result.scalars().all()
        return [self._to_list_dict(i) for i in interviews]

    async def list_by_candidate_user(self, user_id: uuid.UUID, limit: int = 50, offset: int = 0) -> list[dict[str, Any]]:
        stmt = (
            select(InterviewModel)
            .where(InterviewModel.user_id == user_id)
            .order_by(InterviewModel.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self._session.execute(stmt)
        interviews = result.scalars().all()
        return [self._to_list_dict(i) for i in interviews]

    async def save_questions(self, interview_id: UUID, questions: list[dict]) -> None:
        for idx, q in enumerate(questions):
            question = InterviewQuestionModel(
                id=uuid.uuid4(),
                interview_id=interview_id,
                question_id=q["question_id"],
                category=q["category"],
                skill=q["skill"],
                difficulty=q["difficulty"],
                question_text=q["question"],
                intent=q.get("intent", ""),
                expected_evidence=q.get("expected_evidence", []),
                follow_up_strategy=q.get("follow_up_strategy", ""),
                order_index=idx,
            )
            self._session.add(question)
        await self._session.flush()

    async def save_answer(self, interview_id: UUID, answer: dict) -> None:
        answer_model = InterviewAnswerModel(
            id=uuid.uuid4(),
            interview_id=interview_id,
            question_id=answer["question_id"],
            answer_text=answer["answer_text"],
            duration_seconds=answer.get("duration_seconds", 0.0),
        )
        self._session.add(answer_model)
        await self._session.flush()

    async def save_evaluation(self, interview_id: UUID, evaluation: dict) -> None:
        eval_model = EvaluationModel(
            id=uuid.uuid4(),
            interview_id=interview_id,
            question_id=evaluation.get("question_id"),
            dimension=evaluation["dimension"],
            score=evaluation["score"],
            reasoning=evaluation.get("reasoning", ""),
            evidence=evaluation.get("evidence", []),
            confidence=evaluation.get("confidence", 0.0),
        )
        self._session.add(eval_model)
        await self._session.flush()

    async def save_report(self, interview_id: UUID, report: dict) -> None:
        report_model = InterviewReportModel(
            id=uuid.uuid4(),
            interview_id=interview_id,
            candidate_name=report["candidate_name"],
            position=report["position"],
            overall_match_score=report["overall_match_score"],
            technical_score=report["technical_score"],
            problem_solving_score=report["problem_solving_score"],
            communication_score=report["communication_score"],
            skill_evaluations=report.get("skill_evaluations"),
            strengths=report.get("strengths"),
            knowledge_gaps=report.get("knowledge_gaps"),
            validated_experience=report.get("validated_experience"),
            areas_requiring_validation=report.get("areas_requiring_validation"),
            interview_summary=report.get("interview_summary", ""),
            recommendation=report["recommendation"],
            report_data=report,
        )
        self._session.add(report_model)
        await self._session.flush()

    async def get_report(self, interview_id: UUID) -> dict[str, Any] | None:
        stmt = select(InterviewReportModel).where(
            InterviewReportModel.interview_id == interview_id
        )
        result = await self._session.execute(stmt)
        report = result.scalar_one_or_none()
        if report is None:
            return None
        return {
            "interview_id": str(report.interview_id),
            "candidate_name": report.candidate_name,
            "position": report.position,
            "overall_match_score": report.overall_match_score,
            "technical_score": report.technical_score,
            "problem_solving_score": report.problem_solving_score,
            "communication_score": report.communication_score,
            "skill_evaluations": report.skill_evaluations or [],
            "strengths": report.strengths or [],
            "knowledge_gaps": report.knowledge_gaps or [],
            "validated_experience": report.validated_experience or [],
            "areas_requiring_validation": report.areas_requiring_validation or [],
            "interview_summary": report.interview_summary or "",
            "recommendation": report.recommendation,
            "disclaimer": (
                "AI-generated assessment for decision support. "
                "Final hiring decisions should be made by qualified human reviewers."
            ),
        }

    def _to_dict(self, interview: InterviewModel) -> dict[str, Any]:
        return {
            "id": str(interview.id),
            "title": interview.title,
            "status": interview.status,
            "created_at": interview.created_at,
            "updated_at": interview.updated_at,
        }

    def _to_list_dict(self, interview: InterviewModel) -> dict[str, Any]:
        plan_data = interview.interview_plan or {}
        candidate_profile = plan_data.get("_candidate_profile")
        job_profile = plan_data.get("_job_profile")
        return {
            "id": str(interview.id),
            "title": interview.title,
            "status": interview.status if interview.status else "draft",
            "candidate_name": candidate_profile.get("name") if candidate_profile else None,
            "job_title": job_profile.get("title") if job_profile else None,
            "created_at": interview.created_at.isoformat() if interview.created_at else None,
            "updated_at": interview.updated_at.isoformat() if interview.updated_at else None,
        }

    def _to_detail_dict(self, interview: InterviewModel) -> dict[str, Any]:
        # Extract profiles from interview_plan internal data if present
        plan_data = interview.interview_plan or {}
        candidate_profile = plan_data.get("_candidate_profile")
        job_profile = plan_data.get("_job_profile")

        return {
            "id": str(interview.id),
            "title": interview.title,
            "status": interview.status if interview.status else "draft",
            "user_id": str(interview.user_id) if interview.user_id else None,
            "recruiter_id": str(interview.recruiter_id) if interview.recruiter_id else None,
            "candidate_id": str(interview.candidate_id) if interview.candidate_id else None,
            "candidate_name": candidate_profile.get("name") if candidate_profile else None,
            "candidate_profile": candidate_profile,
            "job_title": job_profile.get("title") if job_profile else None,
            "job_profile": job_profile,
            "skill_gap_data": interview.skill_gap_data,
            "interview_plan": interview.interview_plan,
            "interview_state": interview.interview_state,
            "created_at": interview.created_at.isoformat() if interview.created_at else None,
            "updated_at": interview.updated_at.isoformat() if interview.updated_at else None,
        }
