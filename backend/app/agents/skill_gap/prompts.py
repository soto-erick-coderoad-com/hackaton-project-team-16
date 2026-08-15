"""Prompts for skill gap analysis agent."""

SKILL_GAP_PROMPT = """Perform a skill gap analysis comparing the candidate profile against job requirements.

Candidate Profile:
{candidate_profile}

Job Requirements Profile:
{job_profile}

Classify each required and preferred skill as one of:
- "strong_match": Candidate has extensive, demonstrated experience
- "match": Candidate has clear experience with the skill
- "partial_match": Candidate has some related experience but not directly demonstrated
- "missing": Skill is clearly absent from candidate's background
- "needs_validation": Skill cannot be confirmed from resume alone (do NOT assume missing just because it's not explicitly stated)

IMPORTANT: Use "needs_validation" for skills that the candidate might possess but did not explicitly mention.
Do NOT classify a skill as "missing" unless you are confident it is genuinely absent.

Return as JSON:
{{
    "overall_match_score": float between 0 and 100,
    "skill_matches": [
        {{"skill": "skill name", "level": "strong_match|match|partial_match", "evidence": "brief evidence from resume"}}
    ],
    "skill_gaps": [
        {{"skill": "skill name", "level": "missing|needs_validation|partial_match", "evidence": "why this classification"}}
    ],
    "priority_validation_areas": ["skills that should be explored during interview"]
}}"""
