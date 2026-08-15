"""Candidate API routes - isolated, secure endpoints for interview participants."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status

from app.api.auth_deps import CurrentUser, RequireCandidate, get_current_user
from app.api.deps import (
    get_document_parser,
    get_interview_repository,
    get_llm_provider,
    get_observability_provider,
    get_vector_store,
)
from app.application.interfaces import (
    DocumentParser,
    InterviewRepository,
    LLMProvider,
    ObservabilityProvider,
    VectorStore,
)
from app.application.services.interview_service import InterviewService
from app.core.logging import get_logger
from app.domain.enums import UserRole

logger = get_logger(__name__)

router = APIRouter(prefix="/candidate/interviews", tags=["candidate"])


def _get_service(
    repo: InterviewRepository = Depends(get_interview_repository),
    llm: LLMProvider = Depends(get_llm_provider),
    parser: DocumentParser = Depends(get_document_parser),
    observability: ObservabilityProvider = Depends(get_observability_provider),
    vector_store: VectorStore = Depends(get_vector_store),
) -> InterviewService:
    return InterviewService(
        repository=repo,
        llm_provider=llm,
        document_parser=parser,
        observability=observability,
        vector_store=vector_store,
    )


async def _verify_candidate_ownership(
    interview_id: UUID,
    current_user: CurrentUser,
    service: InterviewService,
) -> dict[str, Any]:
    """Verify the candidate owns this interview. Raises 403/404 on failure."""
    interview = await service.get_interview(interview_id)
    if interview is None:
        raise HTTPException(status_code=404, detail="Interview not found")

    # The candidate must be the assigned user for this interview
    interview_user_id = interview.get("user_id")
    if interview_user_id is None or str(current_user.id) != str(interview_user_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this interview",
        )
    return interview


@router.get("")
async def list_my_interviews(
    current_user: RequireCandidate,
    repo: InterviewRepository = Depends(get_interview_repository),
) -> list[dict[str, Any]]:
    """List interviews assigned to the current candidate."""
    interviews = await repo.list_by_candidate_user(current_user.id)
    # Return safe subset — no internal data
    return [
        {
            "id": i["id"],
            "title": i["title"],
            "status": i["status"],
            "job_title": i.get("job_title"),
            "created_at": i.get("created_at"),
        }
        for i in interviews
    ]


@router.get("/{interview_id}/job")
async def get_job_description_safe(
    interview_id: UUID,
    current_user: RequireCandidate,
    service: InterviewService = Depends(_get_service),
) -> dict[str, Any]:
    """Get a safe, read-only view of the job description for the candidate."""
    interview = await _verify_candidate_ownership(interview_id, current_user, service)

    plan_data = interview.get("interview_plan") or {}
    job_profile = plan_data.get("_job_profile", {})

    # Return ONLY safe fields — no interview plan, no evaluation criteria
    return {
        "title": job_profile.get("title", ""),
        "summary": job_profile.get("summary", ""),
        "responsibilities": job_profile.get("responsibilities", []),
        "required_skills": job_profile.get("required_skills", []),
        "preferred_skills": job_profile.get("preferred_skills", []),
        "experience_requirements": job_profile.get("experience_requirements", ""),
        "seniority": job_profile.get("seniority", ""),
    }


@router.post("/{interview_id}/resume")
async def upload_resume(
    interview_id: UUID,
    current_user: RequireCandidate,
    file: UploadFile = File(...),
    service: InterviewService = Depends(_get_service),
) -> dict[str, Any]:
    """Upload candidate's CV (candidate only uploads their own CV)."""
    await _verify_candidate_ownership(interview_id, current_user, service)

    from app.core.security import validate_file_upload

    content = await file.read()
    try:
        validate_file_upload(
            content=content,
            filename=file.filename or "resume.pdf",
            content_type=file.content_type,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail={"error": {"code": "DOCUMENT_PROCESSING_FAILED", "message": str(e)}},
        )

    result = await service.upload_candidate_resume(
        interview_id=interview_id,
        file_content=content,
        filename=file.filename or "resume.pdf",
        content_type=file.content_type or "application/pdf",
    )

    # Return safe subset — no internal analysis details
    return {"status": "uploaded", "message": "Resume uploaded successfully"}


@router.post("/{interview_id}/start")
async def start_candidate_interview(
    interview_id: UUID,
    current_user: RequireCandidate,
    service: InterviewService = Depends(_get_service),
) -> dict[str, Any]:
    """Start the interview session for the candidate."""
    await _verify_candidate_ownership(interview_id, current_user, service)
    result = await service.start_interview(interview_id)

    # Return ONLY the current question — never future questions
    question = result.get("question")
    safe_question = None
    if question:
        safe_question = {
            "question_id": question.get("question_id"),
            "question": question.get("question"),
            "category": question.get("category"),
        }

    return {
        "status": result.get("status"),
        "question": safe_question,
        "progress": result.get("progress", 0),
        "current_index": result.get("current_index", 0),
        "total_questions": result.get("total_questions", 0),
    }


@router.get("/{interview_id}/current-question")
async def get_current_question(
    interview_id: UUID,
    current_user: RequireCandidate,
    service: InterviewService = Depends(_get_service),
) -> dict[str, Any]:
    """Get ONLY the current question — never reveals future questions."""
    interview = await _verify_candidate_ownership(interview_id, current_user, service)

    interview_state = interview.get("interview_state") or {}
    plan_data = interview.get("interview_plan") or {}
    questions = plan_data.get("questions", [])
    current_idx = interview_state.get("current_question_index", 0)

    if current_idx >= len(questions):
        return {"question": None, "is_complete": True}

    q = questions[current_idx]
    return {
        "question": {
            "question_id": q.get("question_id"),
            "question": q.get("question"),
            "category": q.get("category"),
        },
        "progress": current_idx / len(questions) if questions else 0,
        "current_index": current_idx,
        "total_questions": len(questions),
        "is_complete": False,
    }


@router.post("/{interview_id}/answer")
async def submit_candidate_answer(
    interview_id: UUID,
    current_user: RequireCandidate,
    service: InterviewService = Depends(_get_service),
    question_id: str = "",
    answer_text: str = "",
    duration_seconds: float = 0.0,
) -> dict[str, Any]:
    """Submit an answer and receive the next question."""
    await _verify_candidate_ownership(interview_id, current_user, service)

    from app.schemas.interview import SubmitAnswerRequest
    # Call submit_answer through the service
    result = await service.submit_answer(
        interview_id=interview_id,
        question_id=question_id,
        answer_text=answer_text,
        duration_seconds=duration_seconds,
    )

    # Return ONLY safe data — no scores, no evaluation, no future questions
    next_question = result.get("next_question")
    safe_next = None
    if next_question:
        safe_next = {
            "question_id": next_question.get("question_id"),
            "question": next_question.get("question"),
            "category": next_question.get("category"),
        }

    return {
        "status": "answered",
        "next_question": safe_next,
        "is_complete": result.get("is_complete", False),
        "progress": result.get("progress", 0),
    }


@router.post("/{interview_id}/complete")
async def complete_candidate_interview(
    interview_id: UUID,
    current_user: RequireCandidate,
    service: InterviewService = Depends(_get_service),
) -> dict[str, Any]:
    """Mark interview as complete from candidate's perspective."""
    await _verify_candidate_ownership(interview_id, current_user, service)
    await service.complete_interview(interview_id)

    return {
        "status": "completed",
        "message": "Thank you for completing the interview. Your responses are being evaluated.",
    }


@router.post("/{interview_id}/prepare")
async def prepare_interview(
    interview_id: UUID,
    current_user: RequireCandidate,
    service: InterviewService = Depends(_get_service),
) -> dict[str, Any]:
    """Run analysis and plan generation for the candidate's interview.

    This triggers the AI pipeline to analyze CV vs JD, identify skill gaps,
    and generate a personalized interview plan.
    """
    await _verify_candidate_ownership(interview_id, current_user, service)

    try:
        # Run analysis
        await service.analyze(interview_id)
    except Exception as e:
        logger.warning("candidate_prepare_analyze_error", error=str(e))

    try:
        # Generate plan
        await service.generate_plan(interview_id)
    except Exception as e:
        logger.warning("candidate_prepare_plan_error", error=str(e))

    return {"status": "prepared", "message": "Interview preparation complete"}


@router.get("/{interview_id}/status")
async def get_interview_status(
    interview_id: UUID,
    current_user: RequireCandidate,
    service: InterviewService = Depends(_get_service),
) -> dict[str, Any]:
    """Get the current interview status (safe for candidate)."""
    interview = await _verify_candidate_ownership(interview_id, current_user, service)

    return {
        "id": interview.get("id"),
        "status": interview.get("status"),
        "title": interview.get("title"),
    }
