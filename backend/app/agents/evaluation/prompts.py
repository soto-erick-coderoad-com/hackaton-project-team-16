"""Prompts for answer evaluation agent."""

ANSWER_EVALUATION_PROMPT = """Evaluate the following candidate answer to an interview question.

Question asked:
{question}

Candidate's answer:
{answer}

Job requirements context:
{job_profile}

Evaluate the answer across these dimensions:
1. technical_accuracy - Is the answer technically correct?
2. depth_of_knowledge - Does the answer show deep understanding?
3. problem_solving - Does the answer demonstrate problem-solving ability?
4. communication - Is the answer clear and well-structured?
5. relevance - Is the answer relevant to the question and role?
6. experience_validation - Does it validate real experience?

For each dimension, provide:
- score: 0-100
- reasoning: brief explanation
- evidence: list of specific points from the answer
- confidence: 0.0-1.0 (how confident are you in this score)

Also determine the recommended next action:
- "ask_follow_up": Answer was good, dig deeper
- "move_to_next_topic": Answer was adequate, move on
- "increase_difficulty": Answer was excellent, challenge further
- "decrease_difficulty": Candidate struggled, simplify
- "clarify": Answer was unclear, ask for clarification

Return as JSON:
{{
    "evaluations": [
        {{
            "dimension": "dimension_name",
            "score": integer 0-100,
            "reasoning": "explanation",
            "evidence": ["specific evidence points"],
            "confidence": float 0.0-1.0
        }}
    ],
    "next_action": "recommended_action",
    "follow_up_suggestion": "suggested follow-up question if applicable, null otherwise"
}}

IMPORTANT:
- Base scoring only on job-relevant information
- Do not penalize for personal characteristics
- Score based on demonstrated knowledge, not presentation style
- Use evidence from the actual answer"""
