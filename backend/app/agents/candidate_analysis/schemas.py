"""Pydantic schemas for candidate analysis agent outputs."""

from __future__ import annotations

from typing import Optional
from pydantic import BaseModel, Field, field_validator


class CandidateProfileOutput(BaseModel):
    """Structured output from candidate resume analysis."""

    name: str = Field(description="Candidate's full name")
    email: Optional[str] = Field(default="", description="Email address if found")
    years_of_experience: Optional[int] = Field(default=0, description="Total years of professional experience")
    current_role: Optional[str] = Field(default="", description="Most recent job title")
    roles: list[str] = Field(default_factory=list, description="List of previous roles with company and dates")
    technical_skills: list[str] = Field(default_factory=list, description="All technical skills mentioned")
    programming_languages: list[str] = Field(default_factory=list, description="Programming languages")
    frameworks: list[str] = Field(default_factory=list, description="Frameworks and libraries")
    tools: list[str] = Field(default_factory=list, description="Tools and platforms")
    certifications: list[str] = Field(default_factory=list, description="Certifications if any")
    relevant_experience: list[str] = Field(
        default_factory=list, description="Key achievements and project highlights"
    )

    @field_validator("email", "current_role", mode="before")
    @classmethod
    def coerce_none_to_empty(cls, v):
        return v if v is not None else ""

    @field_validator("years_of_experience", mode="before")
    @classmethod
    def coerce_none_to_zero(cls, v):
        return v if v is not None else 0


class JobProfileOutput(BaseModel):
    """Structured output from job description analysis."""

    title: str = Field(description="Job title")
    seniority: Optional[str] = Field(default="", description="Seniority level: junior/mid/senior/lead/principal")
    required_skills: list[str] = Field(default_factory=list, description="Required/must-have skills")
    preferred_skills: list[str] = Field(default_factory=list, description="Nice-to-have skills")
    required_experience_years: Optional[int] = Field(default=0, description="Minimum years of experience")
    responsibilities: list[str] = Field(default_factory=list, description="Key responsibilities")
    technical_competencies: list[str] = Field(default_factory=list, description="Technical competency areas")

    @field_validator("seniority", mode="before")
    @classmethod
    def coerce_none_str(cls, v):
        return v if v is not None else ""

    @field_validator("required_experience_years", mode="before")
    @classmethod
    def coerce_none_int(cls, v):
        return v if v is not None else 0
