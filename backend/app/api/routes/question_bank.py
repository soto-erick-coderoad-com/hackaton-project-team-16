"""Question Bank API routes - CRUD, CSV upload, feedback, semantic search."""

from __future__ import annotations

from typing import Any, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth_deps import CurrentUser, RequireRecruiter
from app.api.deps import get_vector_store
from app.application.interfaces import VectorStore
from app.application.services.question_bank_service import QuestionBankService
from app.infrastructure.database.session import get_db
from app.schemas.question_bank import (
    QuestionBankCreate,
    QuestionBankListResponse,
    QuestionBankResponse,
    QuestionBankUpdate,
    QuestionFeedbackCreate,
    QuestionFeedbackResponse,
)

router = APIRouter(prefix="/question-bank", tags=["question-bank"])


def _get_service(
    session: AsyncSession = Depends(get_db),
    vector_store: VectorStore = Depends(get_vector_store),
) -> QuestionBankService:
    return QuestionBankService(session, vector_store)


def _model_to_response(q) -> QuestionBankResponse:
    return QuestionBankResponse(
        id=q.id,
        question_text=q.question_text,
        profile=q.profile,
        role=q.role,
        seniority=q.seniority,
        technology=q.technology,
        skill=q.skill,
        category=q.category,
        difficulty=q.difficulty,
        language=q.language,
        source=q.source,
        mandatory=q.mandatory,
        active=q.active,
        human_approved=q.human_approved,
        quality_score=q.quality_score,
        usage_count=q.usage_count,
        average_rating=q.average_rating,
        tags=q.tags,
        version=q.version,
        created_at=q.created_at,
        updated_at=q.updated_at,
    )


# -------------------------------------------------------------------------
# CRUD
# -------------------------------------------------------------------------


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_question(
    request: QuestionBankCreate,
    current_user: RequireRecruiter,
    service: QuestionBankService = Depends(_get_service),
    session: AsyncSession = Depends(get_db),
) -> QuestionBankResponse:
    """Create a new question in the bank (recruiter/admin only)."""
    question = await service.create_question(
        question_text=request.question_text,
        created_by=current_user.id,
        profile=request.profile,
        role=request.role,
        seniority=request.seniority,
        technology=request.technology,
        skill=request.skill,
        category=request.category,
        difficulty=request.difficulty,
        language=request.language,
        mandatory=request.mandatory,
        tags=request.tags,
    )
    await session.commit()
    return _model_to_response(question)


@router.get("")
async def list_questions(
    current_user: RequireRecruiter,
    service: QuestionBankService = Depends(_get_service),
    profile: Optional[str] = None,
    role: Optional[str] = None,
    seniority: Optional[str] = None,
    technology: Optional[str] = None,
    skill: Optional[str] = None,
    category: Optional[str] = None,
    difficulty: Optional[str] = None,
    language: Optional[str] = None,
    source: Optional[str] = None,
    mandatory: Optional[bool] = None,
    active: Optional[bool] = None,
    human_approved: Optional[bool] = None,
    min_rating: Optional[float] = None,
    search_text: Optional[str] = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> QuestionBankListResponse:
    """List questions with filtering and pagination (recruiter/admin only)."""
    filters = {
        "profile": profile,
        "role": role,
        "seniority": seniority,
        "technology": technology,
        "skill": skill,
        "category": category,
        "difficulty": difficulty,
        "language": language,
        "source": source,
        "mandatory": mandatory,
        "active": active,
        "human_approved": human_approved,
        "min_rating": min_rating,
        "search_text": search_text,
    }
    # Remove None values
    filters = {k: v for k, v in filters.items() if v is not None}

    questions, total = await service.list_questions(
        filters=filters, page=page, page_size=page_size
    )
    return QuestionBankListResponse(
        questions=[_model_to_response(q) for q in questions],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/search")
async def semantic_search(
    current_user: RequireRecruiter,
    query: str = Query(..., min_length=3),
    profile: Optional[str] = None,
    seniority: Optional[str] = None,
    technology: Optional[str] = None,
    category: Optional[str] = None,
    n_results: int = Query(default=10, ge=1, le=50),
    service: QuestionBankService = Depends(_get_service),
) -> list[dict[str, Any]]:
    """Semantic search for questions using vector similarity (recruiter/admin only)."""
    results = await service.retrieve_questions_for_interview(
        query=query,
        profile=profile,
        seniority=seniority,
        technology=technology,
        category=category,
        n_results=n_results,
    )
    return results


@router.get("/{question_id}")
async def get_question(
    question_id: UUID,
    current_user: RequireRecruiter,
    service: QuestionBankService = Depends(_get_service),
) -> QuestionBankResponse:
    """Get a specific question by ID (recruiter/admin only)."""
    question = await service.get_question(question_id)
    if question is None:
        raise HTTPException(status_code=404, detail="Question not found")
    return _model_to_response(question)


@router.patch("/{question_id}")
async def update_question(
    question_id: UUID,
    request: QuestionBankUpdate,
    current_user: RequireRecruiter,
    service: QuestionBankService = Depends(_get_service),
    session: AsyncSession = Depends(get_db),
) -> QuestionBankResponse:
    """Update a question (recruiter/admin only). Creates version if text changes."""
    update_data = request.model_dump(exclude_unset=True, exclude_none=True)
    if not update_data:
        raise HTTPException(status_code=400, detail="No fields to update")

    question = await service.update_question(
        question_id=question_id,
        updated_by=current_user.id,
        **update_data,
    )
    if question is None:
        raise HTTPException(status_code=404, detail="Question not found")

    await session.commit()
    return _model_to_response(question)


@router.delete("/{question_id}", status_code=status.HTTP_204_NO_CONTENT, response_model=None)
async def delete_question(
    question_id: UUID,
    current_user: RequireRecruiter,
    service: QuestionBankService = Depends(_get_service),
    session: AsyncSession = Depends(get_db),
) -> None:
    """Soft-delete (deactivate) a question (recruiter/admin only)."""
    success = await service.delete_question(question_id)
    if not success:
        raise HTTPException(status_code=404, detail="Question not found")
    await session.commit()


@router.post("/{question_id}/approve")
async def approve_question(
    question_id: UUID,
    current_user: RequireRecruiter,
    service: QuestionBankService = Depends(_get_service),
    session: AsyncSession = Depends(get_db),
) -> QuestionBankResponse:
    """Approve a question for reuse (recruiter/admin only)."""
    question = await service.approve_question(question_id)
    if question is None:
        raise HTTPException(status_code=404, detail="Question not found")
    await session.commit()
    return _model_to_response(question)


# -------------------------------------------------------------------------
# Feedback
# -------------------------------------------------------------------------


@router.post("/{question_id}/feedback", status_code=status.HTTP_201_CREATED)
async def add_feedback(
    question_id: UUID,
    request: QuestionFeedbackCreate,
    current_user: RequireRecruiter,
    service: QuestionBankService = Depends(_get_service),
    session: AsyncSession = Depends(get_db),
) -> QuestionFeedbackResponse:
    """Submit feedback on a question (recruiter/admin only)."""
    # Verify question exists
    question = await service.get_question(question_id)
    if question is None:
        raise HTTPException(status_code=404, detail="Question not found")

    feedback = await service.add_feedback(
        question_id=question_id,
        user_id=current_user.id,
        rating=request.rating,
        approved=request.approved,
        comment=request.comment,
        interview_id=request.interview_id,
    )
    await session.commit()
    return QuestionFeedbackResponse(
        id=feedback.id,
        question_id=feedback.question_id,
        user_id=feedback.user_id,
        interview_id=feedback.interview_id,
        rating=feedback.rating,
        approved=feedback.approved,
        comment=feedback.comment,
        created_at=feedback.created_at,
    )


@router.get("/{question_id}/feedback")
async def get_feedback(
    question_id: UUID,
    current_user: RequireRecruiter,
    service: QuestionBankService = Depends(_get_service),
) -> list[QuestionFeedbackResponse]:
    """Get all feedback for a question (recruiter/admin only)."""
    feedbacks = await service.get_feedback(question_id)
    return [
        QuestionFeedbackResponse(
            id=f.id,
            question_id=f.question_id,
            user_id=f.user_id,
            interview_id=f.interview_id,
            rating=f.rating,
            approved=f.approved,
            comment=f.comment,
            created_at=f.created_at,
        )
        for f in feedbacks
    ]


# -------------------------------------------------------------------------
# CSV Upload
# -------------------------------------------------------------------------


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_csv(
    current_user: RequireRecruiter,
    file: UploadFile = File(...),
    service: QuestionBankService = Depends(_get_service),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Upload questions from a CSV file (recruiter/admin only).

    Expected CSV columns: question, profile, technology, seniority, category,
                          difficulty, language, mandatory
    """
    if not file.filename or not file.filename.endswith(".csv"):
        raise HTTPException(
            status_code=400,
            detail="File must be a CSV (.csv) file",
        )

    content = await file.read()
    try:
        csv_text = content.decode("utf-8")
    except UnicodeDecodeError:
        try:
            csv_text = content.decode("latin-1")
        except Exception:
            raise HTTPException(status_code=400, detail="Unable to decode file. Use UTF-8 encoding.")

    result = await service.upload_csv(csv_text, created_by=current_user.id)
    await session.commit()
    return result
