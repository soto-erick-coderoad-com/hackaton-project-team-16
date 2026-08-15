"""Prompts for candidate analysis agent."""

CANDIDATE_ANALYSIS_PROMPT = """Analyze the following candidate resume and extract structured information.

Resume text:
{resume_text}

Extract the following and return as JSON:
{{
    "name": "candidate full name",
    "email": "email if found",
    "years_of_experience": integer,
    "current_role": "most recent job title",
    "roles": ["list of previous roles with company and dates"],
    "technical_skills": ["list of all technical skills mentioned"],
    "programming_languages": ["list of programming languages"],
    "frameworks": ["list of frameworks and libraries"],
    "tools": ["list of tools and platforms"],
    "certifications": ["list of certifications"],
    "relevant_experience": ["list of key achievements and project highlights"]
}}

Be thorough but only extract information that is explicitly stated or clearly implied in the resume.
Do not invent information that is not present."""

JOB_ANALYSIS_PROMPT = """Analyze the following job description and extract structured requirements.

Job Description text:
{job_text}

Extract the following and return as JSON:
{{
    "title": "job title",
    "seniority": "junior/mid/senior/lead/principal",
    "required_skills": ["list of required/must-have skills"],
    "preferred_skills": ["list of nice-to-have/preferred skills"],
    "required_experience_years": integer,
    "responsibilities": ["list of key responsibilities"],
    "technical_competencies": ["list of technical competency areas"]
}}

Only extract information explicitly stated in the job description."""
