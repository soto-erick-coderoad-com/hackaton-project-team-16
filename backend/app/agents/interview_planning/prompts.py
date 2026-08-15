"""Prompts for interview planning agent."""

INTERVIEW_PLAN_PROMPT = """Generate a personalized technical interview plan based on the following:

Candidate Profile:
{candidate_profile}

Job Requirements:
{job_profile}

Skill Gap Analysis:
{skill_gap_data}

Design an interview with exactly {num_questions} questions that:
1. Starts with an introduction/experience validation question
2. Covers technical fundamentals for matched skills (to validate depth)
3. Explores skill gaps and "needs validation" areas
4. Includes problem-solving scenarios relevant to the role
5. Includes architecture/design questions for senior candidates
6. Ends with a closing question

For each question, provide:
- question_id: unique identifier (q1, q2, etc.)
- category: one of "introduction", "technical_fundamentals", "experience_validation", "problem_solving", "architecture_design", "skill_gap_validation", "closing"
- skill: the specific skill being assessed
- difficulty: "easy", "medium", "hard", or "expert"
- question: the actual interview question (conversational, not robotic)
- intent: what you're trying to learn from this question
- expected_evidence: list of things a strong answer would include
- follow_up_strategy: how to adapt based on the answer quality

Return as JSON:
{{
    "questions": [array of question objects],
    "total_questions": {num_questions},
    "estimated_duration_minutes": integer (estimate based on {num_questions} questions)
}}

GUIDELINES:
- Generate exactly {num_questions} questions
- Questions should feel natural and conversational
- Reference specific items from the candidate's resume when validating experience
- Difficulty should match seniority level
- Do not ask about protected characteristics (age, gender, race, religion, etc.)
- Focus exclusively on job-relevant technical competencies"""

