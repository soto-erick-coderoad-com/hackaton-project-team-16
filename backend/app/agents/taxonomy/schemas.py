"""Pydantic schemas for taxonomy agent outputs."""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class NormalizedSkillOutput(BaseModel):
    """A normalized skill with original terms."""
    canonical: str = Field(description="Canonical skill name")
    original_terms: list[str] = Field(default_factory=list, description="Original terms found in text")


class NormalizedTechnologyOutput(BaseModel):
    """A normalized technology with original terms."""
    canonical: str = Field(description="Canonical technology name")
    original_terms: list[str] = Field(default_factory=list, description="Original terms found in text")


class NormalizedAcronymOutput(BaseModel):
    """An acronym with its expansion."""
    term: str = Field(description="The acronym")
    expansion: str = Field(description="Full expansion of the acronym")


class TaxonomyNormalizationOutput(BaseModel):
    """Structured output from taxonomy normalization."""
    role: Optional[str] = Field(default=None, description="Canonical role title")
    seniority: Optional[str] = Field(default=None, description="Seniority level")
    job_family: Optional[str] = Field(default=None, description="Broader job family")
    skills: list[NormalizedSkillOutput] = Field(default_factory=list, description="Normalized skills")
    technologies: list[NormalizedTechnologyOutput] = Field(default_factory=list, description="Normalized technologies")
    acronyms: list[NormalizedAcronymOutput] = Field(default_factory=list, description="Acronyms found")
    domains: list[str] = Field(default_factory=list, description="Business domains")
    certifications: list[str] = Field(default_factory=list, description="Certifications")
    methodologies: list[str] = Field(default_factory=list, description="Methodologies")


class RelevantTaxonomyOutput(BaseModel):
    """Filtered taxonomy relevant to a specific role."""
    relevant_skills: list[str] = Field(default_factory=list)
    relevant_technologies: list[str] = Field(default_factory=list)
