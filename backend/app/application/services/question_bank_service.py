"""Question Bank service - manages reusable interview questions with vector storage."""

from __future__ import annotations

import csv
import io
import uuid
from typing import Any, Optional
from uuid import UUID

from sqlalchemy import and_, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.interfaces import VectorStore
from app.core.logging import get_logger
from app.domain.enums import QuestionSource
from app.infrastructure.database.models import (
    QuestionBankModel,
    QuestionFeedbackModel,
    QuestionVersionModel,
)

logger = get_logger(__name__)

# ChromaDB collection name for the question bank
QUESTION_BANK_COLLECTION = "question_bank"


class QuestionBankService:
    """Manages the question bank with CRUD, CSV upload, and vector storage."""

    def __init__(self, session: AsyncSession, vector_store: Optional[VectorStore] = None):
        self._session = session
        self._vector = vector_store

    # -------------------------------------------------------------------------
    # CRUD Operations
    # -------------------------------------------------------------------------

    async def create_question(
        self,
        question_text: str,
        created_by: Optional[UUID] = None,
        **kwargs: Any,
    ) -> QuestionBankModel:
        """Create a new question and store its embedding."""
        question = QuestionBankModel(
            id=uuid.uuid4(),
            question_text=question_text,
            profile=kwargs.get("profile"),
            role=kwargs.get("role"),
            seniority=kwargs.get("seniority"),
            technology=kwargs.get("technology"),
            skill=kwargs.get("skill"),
            category=kwargs.get("category", "technical"),
            difficulty=kwargs.get("difficulty", "medium"),
            language=kwargs.get("language", "English"),
            source=kwargs.get("source", QuestionSource.QUESTION_BANK.value),
            mandatory=kwargs.get("mandatory", False),
            active=True,
            human_approved=kwargs.get("human_approved", False),
            quality_score=kwargs.get("quality_score"),
            tags=kwargs.get("tags"),
            metadata_extra=kwargs.get("metadata_extra"),
            version=1,
            created_by=created_by,
        )
        self._session.add(question)
        await self._session.flush()
        await self._session.refresh(question)

        # Store embedding in ChromaDB
        await self._store_embedding(question)

        logger.info("question_created", question_id=str(question.id), category=question.category)
        return question

    async def get_question(self, question_id: UUID) -> Optional[QuestionBankModel]:
        """Get a question by ID."""
        stmt = select(QuestionBankModel).where(QuestionBankModel.id == question_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def update_question(
        self,
        question_id: UUID,
        updated_by: Optional[UUID] = None,
        **kwargs: Any,
    ) -> Optional[QuestionBankModel]:
        """Update a question and create a version record."""
        question = await self.get_question(question_id)
        if question is None:
            return None

        # Save version before update if question_text is changing
        old_text = question.question_text
        new_text = kwargs.get("question_text")

        if new_text and new_text != old_text:
            version_record = QuestionVersionModel(
                id=uuid.uuid4(),
                question_id=question_id,
                version=question.version,
                question_text=old_text,
                change_summary=f"Updated from version {question.version}",
                updated_by=updated_by,
            )
            self._session.add(version_record)
            question.version += 1

        # Update fields
        updatable_fields = [
            "question_text", "profile", "role", "seniority", "technology",
            "skill", "category", "difficulty", "language", "mandatory",
            "active", "tags", "human_approved", "quality_score",
        ]
        for field in updatable_fields:
            if field in kwargs and kwargs[field] is not None:
                setattr(question, field, kwargs[field])

        await self._session.flush()
        await self._session.refresh(question)

        # Update embedding if text changed
        if new_text and new_text != old_text:
            await self._store_embedding(question)

        logger.info("question_updated", question_id=str(question_id), version=question.version)
        return question

    async def delete_question(self, question_id: UUID) -> bool:
        """Soft-delete a question (set active=False)."""
        question = await self.get_question(question_id)
        if question is None:
            return False

        question.active = False
        await self._session.flush()

        # Remove from vector store
        await self._remove_embedding(question_id)

        logger.info("question_deactivated", question_id=str(question_id))
        return True

    async def list_questions(
        self,
        filters: Optional[dict[str, Any]] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[QuestionBankModel], int]:
        """List questions with filters and pagination."""
        stmt = select(QuestionBankModel)
        count_stmt = select(func.count(QuestionBankModel.id))

        if filters:
            conditions = self._build_filter_conditions(filters)
            if conditions:
                stmt = stmt.where(and_(*conditions))
                count_stmt = count_stmt.where(and_(*conditions))

        # Get total count
        total_result = await self._session.execute(count_stmt)
        total = total_result.scalar() or 0

        # Get paginated results
        stmt = stmt.order_by(QuestionBankModel.created_at.desc())
        stmt = stmt.offset((page - 1) * page_size).limit(page_size)
        result = await self._session.execute(stmt)
        questions = list(result.scalars().all())

        return questions, total

    # -------------------------------------------------------------------------
    # CSV Upload
    # -------------------------------------------------------------------------

    async def upload_csv(
        self, csv_content: str, created_by: Optional[UUID] = None
    ) -> dict[str, Any]:
        """Parse and import questions from CSV content.

        Expected columns: question, profile, technology, seniority, category,
                         difficulty, language, mandatory
        """
        reader = csv.DictReader(io.StringIO(csv_content))
        created = 0
        errors = []

        for row_num, row in enumerate(reader, start=2):  # start=2 because row 1 is header
            try:
                question_text = row.get("question", "").strip()
                if not question_text or len(question_text) < 10:
                    errors.append({"row": row_num, "error": "Question text too short or missing"})
                    continue

                mandatory_val = row.get("mandatory", "false").strip().lower()
                is_mandatory = mandatory_val in ("true", "1", "yes")

                question = await self.create_question(
                    question_text=question_text,
                    profile=row.get("profile", "").strip() or None,
                    technology=row.get("technology", "").strip() or None,
                    seniority=row.get("seniority", "").strip() or None,
                    category=row.get("category", "technical").strip().lower(),
                    difficulty=row.get("difficulty", "medium").strip().lower(),
                    language=row.get("language", "English").strip(),
                    mandatory=is_mandatory,
                    source=QuestionSource.QUESTION_BANK.value,
                    created_by=created_by,
                )
                created += 1
            except Exception as e:
                errors.append({"row": row_num, "error": str(e)})

        logger.info("csv_upload_complete", created=created, errors=len(errors))
        return {
            "created": created,
            "errors": errors,
            "total_rows": created + len(errors),
        }

    # -------------------------------------------------------------------------
    # Feedback & Approval
    # -------------------------------------------------------------------------

    async def add_feedback(
        self,
        question_id: UUID,
        user_id: UUID,
        rating: int,
        approved: Optional[bool] = None,
        comment: Optional[str] = None,
        interview_id: Optional[UUID] = None,
    ) -> QuestionFeedbackModel:
        """Add feedback to a question and update aggregate metrics."""
        feedback = QuestionFeedbackModel(
            id=uuid.uuid4(),
            question_id=question_id,
            user_id=user_id,
            interview_id=interview_id,
            rating=rating,
            approved=approved,
            comment=comment,
        )
        self._session.add(feedback)
        await self._session.flush()

        # Update question metrics
        await self._update_question_metrics(question_id)

        # Auto-promote if positive feedback threshold met
        if approved and rating >= 4:
            await self._check_promotion(question_id)

        logger.info(
            "feedback_added",
            question_id=str(question_id),
            rating=rating,
            approved=approved,
        )
        return feedback

    async def approve_question(self, question_id: UUID) -> Optional[QuestionBankModel]:
        """Manually approve a question for reuse."""
        question = await self.get_question(question_id)
        if question is None:
            return None

        question.human_approved = True
        if question.source == QuestionSource.GENERATED.value:
            question.source = QuestionSource.POSITIVE_FEEDBACK.value

        await self._session.flush()
        logger.info("question_approved", question_id=str(question_id))
        return question

    async def get_feedback(self, question_id: UUID) -> list[QuestionFeedbackModel]:
        """Get all feedback for a question."""
        stmt = (
            select(QuestionFeedbackModel)
            .where(QuestionFeedbackModel.question_id == question_id)
            .order_by(QuestionFeedbackModel.created_at.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    # -------------------------------------------------------------------------
    # Semantic Search (ChromaDB)
    # -------------------------------------------------------------------------

    async def semantic_search(
        self,
        query: str,
        n_results: int = 10,
        metadata_filter: Optional[dict[str, Any]] = None,
    ) -> list[dict[str, Any]]:
        """Search questions by semantic similarity using ChromaDB.

        Returns questions with similarity scores.
        """
        if not self._vector:
            logger.warning("vector_store_not_available_for_search")
            return []

        try:
            results = await self._vector.search(
                collection=QUESTION_BANK_COLLECTION,
                query=query,
                n_results=n_results,
            )

            # Enrich with metadata filter (post-filter since ChromaDB basic search)
            if metadata_filter and results:
                results = [
                    r for r in results
                    if self._matches_metadata_filter(r.get("metadata", {}), metadata_filter)
                ]

            return results
        except Exception as e:
            logger.warning("semantic_search_failed", error=str(e))
            return []

    async def retrieve_questions_for_interview(
        self,
        query: str,
        profile: Optional[str] = None,
        seniority: Optional[str] = None,
        technology: Optional[str] = None,
        category: Optional[str] = None,
        n_results: int = 10,
        threshold: float = 0.80,
    ) -> list[dict[str, Any]]:
        """Retrieve relevant questions for interview planning.

        Uses semantic search with metadata filtering.
        Returns questions above the similarity threshold.
        """
        if not self._vector:
            return []

        try:
            results = await self._vector.search(
                collection=QUESTION_BANK_COLLECTION,
                query=query,
                n_results=n_results * 2,  # Fetch extra for post-filtering
            )

            filtered = []
            for r in results:
                meta = r.get("metadata", {})
                distance = r.get("distance", 1.0)
                # ChromaDB returns L2 distance; lower is more similar
                # Convert to similarity: 1 / (1 + distance)
                similarity = 1.0 / (1.0 + distance)

                if similarity < threshold:
                    continue

                # Apply metadata filters
                if profile and meta.get("profile") and meta["profile"].lower() != profile.lower():
                    continue
                if seniority and meta.get("seniority") and meta["seniority"].lower() != seniority.lower():
                    continue
                if technology and meta.get("technology") and meta["technology"].lower() != technology.lower():
                    continue
                if category and meta.get("category") and meta["category"].lower() != category.lower():
                    continue

                # Only return active, approved questions
                if not meta.get("active", True):
                    continue

                r["similarity"] = similarity
                filtered.append(r)

            # Sort by similarity descending and limit
            filtered.sort(key=lambda x: x.get("similarity", 0), reverse=True)
            return filtered[:n_results]

        except Exception as e:
            logger.warning("question_retrieval_failed", error=str(e))
            return []

    # -------------------------------------------------------------------------
    # Generated Question Storage
    # -------------------------------------------------------------------------

    async def store_generated_question(
        self,
        question_text: str,
        interview_id: Optional[UUID] = None,
        **kwargs: Any,
    ) -> QuestionBankModel:
        """Store a newly generated question for future retrieval.

        Initially marked as human_approved=False.
        """
        return await self.create_question(
            question_text=question_text,
            source=QuestionSource.GENERATED.value,
            human_approved=False,
            **kwargs,
        )

    # -------------------------------------------------------------------------
    # Pre-generation
    # -------------------------------------------------------------------------

    async def get_mandatory_questions(
        self,
        profile: Optional[str] = None,
        seniority: Optional[str] = None,
    ) -> list[QuestionBankModel]:
        """Retrieve mandatory questions for a given profile/seniority."""
        stmt = select(QuestionBankModel).where(
            and_(
                QuestionBankModel.mandatory == True,
                QuestionBankModel.active == True,
            )
        )
        if profile:
            stmt = stmt.where(QuestionBankModel.profile == profile)
        if seniority:
            stmt = stmt.where(QuestionBankModel.seniority == seniority)

        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def increment_usage(self, question_id: UUID) -> None:
        """Increment the usage count for a question."""
        stmt = (
            update(QuestionBankModel)
            .where(QuestionBankModel.id == question_id)
            .values(usage_count=QuestionBankModel.usage_count + 1)
        )
        await self._session.execute(stmt)

    # -------------------------------------------------------------------------
    # Private Helpers
    # -------------------------------------------------------------------------

    async def _store_embedding(self, question: QuestionBankModel) -> None:
        """Store question embedding in ChromaDB."""
        if not self._vector:
            return

        try:
            metadata = {
                "question_id": str(question.id),
                "profile": question.profile or "",
                "role": question.role or "",
                "seniority": question.seniority or "",
                "technology": question.technology or "",
                "skill": question.skill or "",
                "category": question.category,
                "difficulty": question.difficulty,
                "language": question.language,
                "mandatory": question.mandatory,
                "source": question.source,
                "human_approved": question.human_approved,
                "active": question.active,
                "quality_score": question.quality_score or 0.0,
            }

            await self._vector.add_documents(
                collection=QUESTION_BANK_COLLECTION,
                documents=[question.question_text],
                metadatas=[metadata],
                ids=[str(question.id)],
            )
        except Exception as e:
            logger.warning("embedding_store_failed", question_id=str(question.id), error=str(e))

    async def _remove_embedding(self, question_id: UUID) -> None:
        """Remove question embedding from ChromaDB."""
        if not self._vector:
            return

        try:
            await self._vector.delete(
                collection=QUESTION_BANK_COLLECTION,
                ids=[str(question_id)],
            )
        except Exception as e:
            logger.warning("embedding_remove_failed", question_id=str(question_id), error=str(e))

    async def _update_question_metrics(self, question_id: UUID) -> None:
        """Update average_rating based on all feedback."""
        stmt = select(func.avg(QuestionFeedbackModel.rating)).where(
            QuestionFeedbackModel.question_id == question_id
        )
        result = await self._session.execute(stmt)
        avg_rating = result.scalar()

        if avg_rating is not None:
            update_stmt = (
                update(QuestionBankModel)
                .where(QuestionBankModel.id == question_id)
                .values(average_rating=float(avg_rating))
            )
            await self._session.execute(update_stmt)

    async def _check_promotion(self, question_id: UUID) -> None:
        """Check if a generated question should be promoted to approved status.

        Rule: rating >= 4 AND approved = true -> human_approved = true
        """
        question = await self.get_question(question_id)
        if question is None or question.human_approved:
            return

        # Count positive approvals
        stmt = select(func.count(QuestionFeedbackModel.id)).where(
            and_(
                QuestionFeedbackModel.question_id == question_id,
                QuestionFeedbackModel.approved == True,
                QuestionFeedbackModel.rating >= 4,
            )
        )
        result = await self._session.execute(stmt)
        positive_count = result.scalar() or 0

        if positive_count >= 1:
            question.human_approved = True
            if question.source == QuestionSource.GENERATED.value:
                question.source = QuestionSource.POSITIVE_FEEDBACK.value
            await self._session.flush()
            logger.info("question_promoted", question_id=str(question_id))

    def _build_filter_conditions(self, filters: dict[str, Any]) -> list:
        """Build SQLAlchemy filter conditions from a filter dict."""
        conditions = []

        field_map = {
            "profile": QuestionBankModel.profile,
            "role": QuestionBankModel.role,
            "seniority": QuestionBankModel.seniority,
            "technology": QuestionBankModel.technology,
            "skill": QuestionBankModel.skill,
            "category": QuestionBankModel.category,
            "difficulty": QuestionBankModel.difficulty,
            "language": QuestionBankModel.language,
            "source": QuestionBankModel.source,
        }

        for key, column in field_map.items():
            value = filters.get(key)
            if value:
                conditions.append(column == value)

        # Boolean filters
        if filters.get("mandatory") is not None:
            conditions.append(QuestionBankModel.mandatory == filters["mandatory"])
        if filters.get("active") is not None:
            conditions.append(QuestionBankModel.active == filters["active"])
        else:
            # Default: only active questions
            conditions.append(QuestionBankModel.active == True)
        if filters.get("human_approved") is not None:
            conditions.append(QuestionBankModel.human_approved == filters["human_approved"])

        # Min rating filter
        min_rating = filters.get("min_rating")
        if min_rating is not None:
            conditions.append(QuestionBankModel.average_rating >= min_rating)

        # Text search (simple ILIKE)
        search_text = filters.get("search_text")
        if search_text:
            conditions.append(QuestionBankModel.question_text.ilike(f"%{search_text}%"))

        return conditions

    def _matches_metadata_filter(self, metadata: dict, filter_dict: dict) -> bool:
        """Check if metadata matches the given filter."""
        for key, value in filter_dict.items():
            if value and metadata.get(key) and metadata[key].lower() != str(value).lower():
                return False
        return True
