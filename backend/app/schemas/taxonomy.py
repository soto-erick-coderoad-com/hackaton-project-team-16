"""Pydantic schemas for taxonomy management."""

from __future__ import annotations

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


# --- Skill Taxonomy ---

class TaxonomySkillCreate(BaseModel):
    canonical_name: str = Field(..., min_length=1, max_length=255)
    synonyms: Optional[list[str]] = None
    category: Optional[str] = None


class TaxonomySkillUpdate(BaseModel):
    canonical_name: Optional[str] = None
    synonyms: Optional[list[str]] = None
    category: Optional[str] = None
    active: Optional[bool] = None


class TaxonomySkillResponse(BaseModel):
    id: UUID
    canonical_name: str
    synonyms: Optional[list[str]] = None
    category: Optional[str] = None
    active: bool = True
    created_at: Optional[datetime] = None


# --- Technology Taxonomy ---

class TaxonomyTechnologyCreate(BaseModel):
    canonical_name: str = Field(..., min_length=1, max_length=255)
    synonyms: Optional[list[str]] = None
    related_skills: Optional[list[str]] = None
    category: Optional[str] = None


class TaxonomyTechnologyUpdate(BaseModel):
    canonical_name: Optional[str] = None
    synonyms: Optional[list[str]] = None
    related_skills: Optional[list[str]] = None
    category: Optional[str] = None
    active: Optional[bool] = None


class TaxonomyTechnologyResponse(BaseModel):
    id: UUID
    canonical_name: str
    synonyms: Optional[list[str]] = None
    related_skills: Optional[list[str]] = None
    category: Optional[str] = None
    active: bool = True
    created_at: Optional[datetime] = None


# --- Role Taxonomy ---

class TaxonomyRoleCreate(BaseModel):
    canonical_name: str = Field(..., min_length=1, max_length=255)
    synonyms: Optional[list[str]] = None
    job_family: Optional[str] = None
    seniority_levels: Optional[list[str]] = None


class TaxonomyRoleUpdate(BaseModel):
    canonical_name: Optional[str] = None
    synonyms: Optional[list[str]] = None
    job_family: Optional[str] = None
    seniority_levels: Optional[list[str]] = None
    active: Optional[bool] = None


class TaxonomyRoleResponse(BaseModel):
    id: UUID
    canonical_name: str
    synonyms: Optional[list[str]] = None
    job_family: Optional[str] = None
    seniority_levels: Optional[list[str]] = None
    active: bool = True
    created_at: Optional[datetime] = None


# --- Acronym Taxonomy ---

class TaxonomyAcronymCreate(BaseModel):
    acronym: str = Field(..., min_length=1, max_length=50)
    expansion: str = Field(..., min_length=1, max_length=500)
    synonyms: Optional[list[str]] = None
    related_technologies: Optional[list[str]] = None
    related_skills: Optional[list[str]] = None


class TaxonomyAcronymUpdate(BaseModel):
    acronym: Optional[str] = None
    expansion: Optional[str] = None
    synonyms: Optional[list[str]] = None
    related_technologies: Optional[list[str]] = None
    related_skills: Optional[list[str]] = None
    active: Optional[bool] = None


class TaxonomyAcronymResponse(BaseModel):
    id: UUID
    acronym: str
    expansion: str
    synonyms: Optional[list[str]] = None
    related_technologies: Optional[list[str]] = None
    related_skills: Optional[list[str]] = None
    active: bool = True
    created_at: Optional[datetime] = None


# --- Taxonomy Normalization Output (from Agent) ---

class NormalizedSkill(BaseModel):
    canonical: str
    original_terms: list[str] = []


class NormalizedTechnology(BaseModel):
    canonical: str
    original_terms: list[str] = []


class NormalizedAcronym(BaseModel):
    term: str
    expansion: str


class TaxonomyNormalizationResult(BaseModel):
    """Output of the TaxonomyNormalizationAgent."""
    role: Optional[str] = None
    seniority: Optional[str] = None
    job_family: Optional[str] = None
    skills: list[NormalizedSkill] = []
    technologies: list[NormalizedTechnology] = []
    acronyms: list[NormalizedAcronym] = []
    domains: list[str] = []
    certifications: list[str] = []
    methodologies: list[str] = []
