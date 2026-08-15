"""Prompts for report generation agent."""

REPORT_GENERATION_PROMPT = """Generate a comprehensive interview assessment report.

Candidate Profile:
{candidate_profile}

Job Requirements:
{job_profile}

Skill Gap Analysis:
{skill_gap_data}

Interview Plan:
{interview_plan}

Interview Results (answers and evaluations):
{interview_state}

Generate a structured report as JSON:
{{
    "candidate_name": "name",
    "position": "job title",
    "overall_match_score": float 0-100,
    "technical_score": float 0-100,
    "problem_solving_score": float 0-100,
    "communication_score": float 0-100,
    "skill_evaluations": [
        {{
            "skill": "skill name",
            "score": float 0-100,
            "confidence": float 0.0-1.0,
            "evidence": ["evidence from interview"],
            "demonstrated": boolean
        }}
    ],
    "strengths": ["list of demonstrated strengths"],
    "knowledge_gaps": ["list of identified gaps"],
    "validated_experience": ["experience claims that were validated during interview"],
    "areas_requiring_validation": ["areas that need further assessment"],
    "interview_summary": "2-3 paragraph summary of the interview",
    "recommendation": "strong_match|match|further_validation|not_recommended"
}}

GUIDELINES:
- Base all scores on evidence from the interview
- Do not fabricate evidence
- Use "further_validation" when there isn't enough data to make a strong recommendation
- The recommendation is decision support only, not a hiring decision
- Focus on job-relevant competencies only
- Do not consider protected characteristics"""
