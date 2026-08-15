"""Interview API routes."""

import uuid
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status

from app.api.auth_deps import CurrentUser, RequireRecruiter, get_current_user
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
from app.core.config import get_settings
from app.domain.enums import UserRole
from app.schemas.interview import (
    CreateInterviewRequest,
    InterviewDetailResponse,
    InterviewPlanResponse,
    InterviewReportResponse,
    NextQuestionResponse,
    SubmitAnswerRequest,
)

router = APIRouter(prefix="/interviews", tags=["interviews"])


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


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_interview(
    request: CreateInterviewRequest,
    current_user: RequireRecruiter,
    service: InterviewService = Depends(_get_service),
) -> dict[str, Any]:
    """Create a new interview (recruiter/admin only)."""
    result = await service.create_interview(request.title, recruiter_id=current_user.id, num_questions=request.num_questions)
    return result


@router.get("")
async def list_interviews(
    current_user: RequireRecruiter,
    repo: InterviewRepository = Depends(get_interview_repository),
) -> list[dict[str, Any]]:
    """List interviews for the current recruiter (or all for admin)."""
    if current_user.is_admin:
        return await repo.list_all()
    return await repo.list_by_recruiter(current_user.id)


@router.patch("/{interview_id}")
async def update_interview(
    interview_id: UUID,
    current_user: RequireRecruiter,
    title: str = None,
    num_questions: int = None,
    service: InterviewService = Depends(_get_service),
) -> dict[str, Any]:
    """Update interview title or settings (recruiter/admin only)."""
    from app.api.deps import get_interview_repository
    interview = await service.get_interview(interview_id)
    if interview is None:
        raise HTTPException(status_code=404, detail="Interview not found")

    update_data: dict[str, Any] = {}
    if title is not None:
        update_data["title"] = title

    if num_questions is not None:
        plan = interview.get("interview_plan") or {}
        plan["_num_questions"] = max(3, min(20, num_questions))
        update_data["interview_plan"] = plan

    if update_data:
        from app.api.deps import get_interview_repository
        from app.infrastructure.database.session import async_session_factory
        from app.infrastructure.repositories.interview_repository import SQLAlchemyInterviewRepository
        async with async_session_factory() as session:
            repo = SQLAlchemyInterviewRepository(session)
            await repo.update(interview_id, update_data)
            await session.commit()

    return {"status": "updated"}


@router.delete("/{interview_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_interview(
    interview_id: UUID,
    current_user: RequireRecruiter,
    service: InterviewService = Depends(_get_service),
) -> None:
    """Delete an interview and all related data (recruiter/admin only)."""
    interview = await service.get_interview(interview_id)
    if interview is None:
        raise HTTPException(status_code=404, detail="Interview not found")

    from app.infrastructure.database.session import async_session_factory
    from app.infrastructure.repositories.interview_repository import SQLAlchemyInterviewRepository
    from sqlalchemy import text

    async with async_session_factory() as session:
        # Delete in order due to foreign keys
        await session.execute(text("DELETE FROM interview_reports WHERE interview_id = :id"), {"id": interview_id})
        await session.execute(text("DELETE FROM evaluations WHERE interview_id = :id"), {"id": interview_id})
        await session.execute(text("DELETE FROM interview_answers WHERE interview_id = :id"), {"id": interview_id})
        await session.execute(text("DELETE FROM interview_questions WHERE interview_id = :id"), {"id": interview_id})
        await session.execute(text("DELETE FROM interviews WHERE id = :id"), {"id": interview_id})
        await session.commit()


@router.get("/{interview_id}")
async def get_interview(
    interview_id: UUID,
    current_user: RequireRecruiter,
    service: InterviewService = Depends(_get_service),
) -> dict[str, Any]:
    """Get interview details (recruiter/admin only)."""
    result = await service.get_interview(interview_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Interview not found")
    return result


@router.post("/{interview_id}/job-description")
async def upload_job_description(
    interview_id: UUID,
    current_user: RequireRecruiter,
    file: UploadFile = File(...),
    service: InterviewService = Depends(_get_service),
) -> dict[str, Any]:
    """Upload a job description document (recruiter/admin only)."""
    from app.core.security import validate_file_upload

    content = await file.read()
    try:
        validate_file_upload(
            content=content,
            filename=file.filename or "document.pdf",
            content_type=file.content_type,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail={"error": {"code": "DOCUMENT_PROCESSING_FAILED", "message": str(e)}},
        )

    result = await service.upload_job_description(
        interview_id=interview_id,
        file_content=content,
        filename=file.filename or "document.pdf",
        content_type=file.content_type or "application/pdf",
    )
    return result


@router.post("/{interview_id}/job-description-url")
async def fetch_job_description_from_url(
    interview_id: UUID,
    current_user: RequireRecruiter,
    service: InterviewService = Depends(_get_service),
    url: str = "",
) -> dict[str, Any]:
    """Fetch a job description from a Greenhouse (or other ATS) URL."""
    from app.api.deps import get_job_description_provider
    from app.core.config import get_settings
    from app.schemas.interview import JobDescriptionUrlRequest

    if not url:
        raise HTTPException(status_code=400, detail="Job description URL is required")

    settings = get_settings()
    provider = get_job_description_provider(settings)

    if not provider.supports(url):
        raise HTTPException(
            status_code=400,
            detail="Unsupported URL. Please provide a valid Greenhouse job posting URL.",
        )

    try:
        job_data = await provider.fetch(url)
    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail={"error": {"code": "JOB_FETCH_FAILED", "message": str(e)}},
        )

    # Store the fetched JD through the service
    result = await service.store_job_description_from_url(interview_id, job_data)
    return result


@router.post("/{interview_id}/assign-candidate")
async def assign_candidate(
    interview_id: UUID,
    current_user: RequireRecruiter,
    service: InterviewService = Depends(_get_service),
    candidate_email: str = "",
    candidate_name: str = "",
) -> dict[str, Any]:
    """Assign a candidate to this interview by email. Creates the user if needed."""
    from sqlalchemy import select
    from app.infrastructure.database.models import UserModel
    from app.infrastructure.database.session import async_session_factory
    from app.core.auth import hash_password
    from app.domain.enums import UserRole
    import uuid as uuid_mod

    if not candidate_email:
        raise HTTPException(status_code=400, detail="Candidate email is required")

    # Find or create candidate user
    async with async_session_factory() as session:
        stmt = select(UserModel).where(UserModel.email == candidate_email)
        result = await session.execute(stmt)
        candidate_user = result.scalar_one_or_none()

        if candidate_user is None:
            # Create candidate user with a temporary password
            candidate_user = UserModel(
                id=uuid_mod.uuid4(),
                email=candidate_email,
                name=candidate_name or candidate_email.split("@")[0],
                role=UserRole.INTERVIEWED.value,
                hashed_password=hash_password("interview2024"),
                is_active=True,
            )
            session.add(candidate_user)
            await session.commit()
            await session.refresh(candidate_user)

        candidate_user_id = candidate_user.id

    # Assign candidate to interview
    result = await service.assign_candidate(interview_id, candidate_user_id)
    return result


@router.post("/{interview_id}/candidate-resume")
async def upload_candidate_resume(
    interview_id: UUID,
    current_user: RequireRecruiter,
    file: UploadFile = File(...),
    service: InterviewService = Depends(_get_service),
) -> dict[str, Any]:
    """Upload a candidate resume (recruiter/admin only)."""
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
    return result


@router.post("/{interview_id}/analyze")
async def analyze_interview(
    interview_id: UUID,
    current_user: RequireRecruiter,
    service: InterviewService = Depends(_get_service),
) -> dict[str, Any]:
    """Run candidate and skill gap analysis (recruiter/admin only)."""
    result = await service.analyze(interview_id)
    return result


@router.get("/{interview_id}/analysis")
async def get_analysis(
    interview_id: UUID,
    current_user: RequireRecruiter,
    service: InterviewService = Depends(_get_service),
) -> dict[str, Any]:
    """Get analysis results (recruiter/admin only)."""
    result = await service.get_interview(interview_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Interview not found")
    return {
        "candidate_profile": result.get("candidate_profile"),
        "job_profile": result.get("job_profile"),
        "skill_gap_data": result.get("skill_gap_data"),
    }


@router.post("/{interview_id}/generate-plan")
async def generate_plan(
    interview_id: UUID,
    current_user: RequireRecruiter,
    service: InterviewService = Depends(_get_service),
    num_questions: int = 10,
) -> dict[str, Any]:
    """Generate interview plan (recruiter/admin only)."""
    # Clamp to reasonable range
    num_questions = max(3, min(20, num_questions))
    result = await service.generate_plan(interview_id, num_questions=num_questions)
    return result


@router.get("/{interview_id}/plan")
async def get_plan(
    interview_id: UUID,
    current_user: RequireRecruiter,
    service: InterviewService = Depends(_get_service),
) -> dict[str, Any]:
    """Get the interview plan (recruiter/admin only)."""
    result = await service.get_interview(interview_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Interview not found")
    return {"interview_plan": result.get("interview_plan")}


@router.post("/{interview_id}/start")
async def start_interview(
    interview_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    service: InterviewService = Depends(_get_service),
) -> dict[str, Any]:
    """Start the interview session (recruiter or assigned candidate)."""
    result = await service.start_interview(interview_id)
    return result


@router.post("/{interview_id}/answers")
async def submit_answer(
    interview_id: UUID,
    request: SubmitAnswerRequest,
    current_user: CurrentUser = Depends(get_current_user),
    service: InterviewService = Depends(_get_service),
) -> dict[str, Any]:
    """Submit a candidate answer."""
    result = await service.submit_answer(
        interview_id=interview_id,
        question_id=request.question_id,
        answer_text=request.answer_text,
        duration_seconds=request.duration_seconds,
    )
    return result


@router.post("/{interview_id}/next-question")
async def get_next_question(
    interview_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    service: InterviewService = Depends(_get_service),
) -> dict[str, Any]:
    """Get the next interview question (adaptive)."""
    result = await service.get_next_question(interview_id)
    return result


@router.post("/{interview_id}/complete")
async def complete_interview(
    interview_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    service: InterviewService = Depends(_get_service),
) -> dict[str, Any]:
    """Complete the interview and generate report."""
    result = await service.complete_interview(interview_id)
    return result


@router.get("/{interview_id}/report")
async def get_report(
    interview_id: UUID,
    current_user: RequireRecruiter,
    service: InterviewService = Depends(_get_service),
) -> dict[str, Any]:
    """Get the interview report (recruiter/admin only)."""
    result = await service.get_report(interview_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Report not found")
    return result


@router.get("/{interview_id}/transcript")
async def get_transcript(
    interview_id: UUID,
    current_user: RequireRecruiter,
    repo: InterviewRepository = Depends(get_interview_repository),
) -> dict[str, Any]:
    """Get the interview Q&A transcript (recruiter/admin only)."""
    from sqlalchemy import select
    from app.infrastructure.database.models import InterviewQuestionModel, InterviewAnswerModel
    from app.infrastructure.database.session import async_session_factory

    async with async_session_factory() as session:
        # Get questions
        q_stmt = select(InterviewQuestionModel).where(
            InterviewQuestionModel.interview_id == interview_id
        ).order_by(InterviewQuestionModel.order_index)
        q_result = await session.execute(q_stmt)
        questions = q_result.scalars().all()

        # Get answers
        a_stmt = select(InterviewAnswerModel).where(
            InterviewAnswerModel.interview_id == interview_id
        )
        a_result = await session.execute(a_stmt)
        answers = a_result.scalars().all()

    # Build answer lookup
    answer_map = {a.question_id: a.answer_text for a in answers}

    transcript = []
    for q in questions:
        transcript.append({
            "question_id": q.question_id,
            "question": q.question_text,
            "skill": q.skill,
            "category": q.category,
            "difficulty": q.difficulty,
            "answer": answer_map.get(q.question_id, None),
        })

    return {"transcript": transcript, "total_questions": len(questions), "total_answers": len(answers)}
