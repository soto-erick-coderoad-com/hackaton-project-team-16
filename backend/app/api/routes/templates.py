"""Question Templates API routes.

Templates are mandatory questions (soft skills, company-specific, etc.)
that get included in every interview or specific positions.
"""

from __future__ import annotations

import uuid
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import text

from app.api.auth_deps import CurrentUser, RequireRecruiter
from app.infrastructure.database.session import async_session_factory

router = APIRouter(prefix="/templates", tags=["templates"])


# --- Schemas ---

class CreateTemplateRequest(BaseModel):
    question_text: str = Field(min_length=10)
    category: str = Field(default="soft_skills")
    scope: str = Field(default="global")  # "global" or "position"
    position_title: str | None = None
    difficulty: str = Field(default="medium")
    intent: str | None = None


class UpdateTemplateRequest(BaseModel):
    question_text: str | None = None
    category: str | None = None
    scope: str | None = None
    position_title: str | None = None
    difficulty: str | None = None
    intent: str | None = None
    active: bool | None = None


# --- Endpoints ---

@router.get("")
async def list_templates(
    current_user: RequireRecruiter,
    scope: str | None = None,
    position_title: str | None = None,
    category: str | None = None,
) -> list[dict[str, Any]]:
    """List all active question templates, optionally filtered."""
    async with async_session_factory() as session:
        query = "SELECT * FROM question_templates WHERE active = true"
        params: dict[str, Any] = {}

        if scope:
            query += " AND scope = :scope"
            params["scope"] = scope
        if position_title:
            query += " AND (scope = 'global' OR position_title = :position_title)"
            params["position_title"] = position_title
        if category:
            query += " AND category = :category"
            params["category"] = category

        query += " ORDER BY created_at DESC"
        result = await session.execute(text(query), params)
        rows = result.mappings().all()
        return [dict(row) for row in rows]


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_template(
    request: CreateTemplateRequest,
    current_user: RequireRecruiter,
) -> dict[str, Any]:
    """Create a new question template."""
    if request.scope == "position" and not request.position_title:
        raise HTTPException(
            status_code=400,
            detail="position_title is required when scope is 'position'"
        )

    template_id = uuid.uuid4()
    async with async_session_factory() as session:
        await session.execute(
            text("""
                INSERT INTO question_templates (id, question_text, category, scope, position_title, difficulty, intent, created_by)
                VALUES (:id, :question_text, :category, :scope, :position_title, :difficulty, :intent, :created_by)
            """),
            {
                "id": template_id,
                "question_text": request.question_text,
                "category": request.category,
                "scope": request.scope,
                "position_title": request.position_title,
                "difficulty": request.difficulty,
                "intent": request.intent,
                "created_by": current_user.id,
            },
        )
        await session.commit()

        # Fetch and return
        result = await session.execute(
            text("SELECT * FROM question_templates WHERE id = :id"),
            {"id": template_id},
        )
        row = result.mappings().first()
        return dict(row) if row else {"id": str(template_id)}


@router.put("/{template_id}")
async def update_template(
    template_id: UUID,
    request: UpdateTemplateRequest,
    current_user: RequireRecruiter,
) -> dict[str, Any]:
    """Update an existing template."""
    updates = []
    params: dict[str, Any] = {"id": template_id}

    if request.question_text is not None:
        updates.append("question_text = :question_text")
        params["question_text"] = request.question_text
    if request.category is not None:
        updates.append("category = :category")
        params["category"] = request.category
    if request.scope is not None:
        updates.append("scope = :scope")
        params["scope"] = request.scope
    if request.position_title is not None:
        updates.append("position_title = :position_title")
        params["position_title"] = request.position_title
    if request.difficulty is not None:
        updates.append("difficulty = :difficulty")
        params["difficulty"] = request.difficulty
    if request.intent is not None:
        updates.append("intent = :intent")
        params["intent"] = request.intent
    if request.active is not None:
        updates.append("active = :active")
        params["active"] = request.active

    if not updates:
        raise HTTPException(status_code=400, detail="No fields to update")

    updates.append("updated_at = NOW()")

    async with async_session_factory() as session:
        await session.execute(
            text(f"UPDATE question_templates SET {', '.join(updates)} WHERE id = :id"),
            params,
        )
        await session.commit()

        result = await session.execute(
            text("SELECT * FROM question_templates WHERE id = :id"),
            {"id": template_id},
        )
        row = result.mappings().first()
        if not row:
            raise HTTPException(status_code=404, detail="Template not found")
        return dict(row)


@router.delete("/{template_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_template(
    template_id: UUID,
    current_user: RequireRecruiter,
):
    """Soft-delete a template (set active=false)."""
    async with async_session_factory() as session:
        await session.execute(
            text("UPDATE question_templates SET active = false, updated_at = NOW() WHERE id = :id"),
            {"id": template_id},
        )
        await session.commit()


@router.get("/for-interview")
async def get_templates_for_interview(
    current_user: RequireRecruiter,
    position_title: str = "",
) -> list[dict[str, Any]]:
    """Get all templates that should be included in an interview for a given position.

    Returns global templates + position-specific templates matching the title.
    """
    async with async_session_factory() as session:
        result = await session.execute(
            text("""
                SELECT * FROM question_templates
                WHERE active = true
                AND (scope = 'global' OR (scope = 'position' AND position_title = :position_title))
                ORDER BY category, created_at
            """),
            {"position_title": position_title},
        )
        rows = result.mappings().all()
        return [dict(row) for row in rows]
