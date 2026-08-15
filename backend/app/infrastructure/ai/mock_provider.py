from __future__ import annotations
"""Mock LLM provider for development mode."""

import json
from typing import Any

from app.application.interfaces import LLMProvider
from app.core.logging import get_logger

logger = get_logger(__name__)

# Realistic mock data for a Senior QA Automation Engineer scenario
MOCK_CANDIDATE_PROFILE = {
    "name": "Alex Rodriguez",
    "email": "alex.rodriguez@email.com",
    "years_of_experience": 7,
    "current_role": "Senior QA Automation Engineer",
    "roles": [
        "Senior QA Automation Engineer at TechCorp (2021-present)",
        "QA Engineer at StartupXYZ (2018-2021)",
        "Junior Test Engineer at SoftSolutions (2016-2018)",
    ],
    "technical_skills": [
        "Playwright", "Selenium", "TypeScript", "Python", "JavaScript",
        "API Testing", "Performance Testing", "CI/CD",
    ],
    "programming_languages": ["TypeScript", "Python", "JavaScript", "Java"],
    "frameworks": ["Playwright", "Selenium WebDriver", "Pytest", "Jest", "Mocha"],
    "tools": ["Jenkins", "GitHub Actions", "Docker", "Postman", "JMeter", "Grafana"],
    "certifications": ["ISTQB Foundation Level", "AWS Cloud Practitioner"],
    "relevant_experience": [
        "Led migration from Selenium to Playwright reducing test execution time by 60%",
        "Designed page object model architecture for 500+ test cases",
        "Implemented API test automation framework using Python and Pytest",
        "Set up CI/CD pipelines with GitHub Actions for automated test execution",
        "Mentored team of 3 junior QA engineers",
    ],
}

MOCK_JOB_PROFILE = {
    "title": "Senior QA Automation Engineer",
    "seniority": "Senior",
    "required_skills": [
        "Playwright", "TypeScript", "API Testing", "CI/CD",
        "Docker", "Test Architecture",
    ],
    "preferred_skills": [
        "Kubernetes", "Cloud Architecture", "Performance Testing",
        "Security Testing", "Mobile Testing",
    ],
    "required_experience_years": 5,
    "responsibilities": [
        "Design and implement test automation frameworks",
        "Lead automation strategy for web and API testing",
        "Mentor junior team members",
        "Collaborate with development teams on quality initiatives",
        "Maintain CI/CD pipelines for automated testing",
        "Establish testing standards and best practices",
    ],
    "technical_competencies": [
        "Test automation architecture",
        "Cross-browser testing",
        "API testing and contract testing",
        "Performance and load testing",
        "Container-based test environments",
    ],
}

MOCK_SKILL_GAP = {
    "overall_match_score": 78.5,
    "skill_matches": [
        {"skill": "Playwright", "level": "strong_match", "evidence": "Led migration to Playwright, 3+ years experience"},
        {"skill": "TypeScript", "level": "strong_match", "evidence": "Primary language for test automation"},
        {"skill": "API Testing", "level": "strong_match", "evidence": "Built API test framework with Pytest"},
        {"skill": "CI/CD", "level": "match", "evidence": "GitHub Actions experience, Jenkins background"},
        {"skill": "Docker", "level": "partial_match", "evidence": "Listed in tools but limited detail on usage"},
        {"skill": "Test Architecture", "level": "strong_match", "evidence": "Designed POM architecture for 500+ tests"},
    ],
    "skill_gaps": [
        {"skill": "Kubernetes", "level": "needs_validation", "evidence": "Not explicitly mentioned in resume"},
        {"skill": "Cloud Architecture", "level": "missing", "evidence": "AWS practitioner cert but no architecture experience shown"},
        {"skill": "Performance Testing", "level": "partial_match", "evidence": "JMeter listed but no detailed experience"},
        {"skill": "Security Testing", "level": "missing", "evidence": "Not mentioned in resume"},
    ],
    "priority_validation_areas": [
        "Docker proficiency depth",
        "Kubernetes knowledge",
        "Cloud architecture understanding",
        "Performance testing methodology",
    ],
}

MOCK_INTERVIEW_PLAN = {
    "questions": [
        {
            "question_id": "q1",
            "category": "introduction",
            "skill": "General",
            "difficulty": "easy",
            "question": "Tell me about your experience leading the migration from Selenium to Playwright. What were the key challenges and how did you approach them?",
            "intent": "Validate leadership experience and technical decision-making",
            "expected_evidence": ["Migration strategy", "Team coordination", "Performance improvements"],
            "follow_up_strategy": "If strong answer, ask about specific technical challenges. If weak, ask about team size and role.",
        },
        {
            "question_id": "q2",
            "category": "technical_fundamentals",
            "skill": "Playwright",
            "difficulty": "medium",
            "question": "How do you handle authentication in Playwright tests? Explain your approach to managing test user sessions across a test suite.",
            "intent": "Validate deep Playwright knowledge on auth patterns",
            "expected_evidence": ["storageState", "Global setup", "Session reuse", "Token management"],
            "follow_up_strategy": "If mentions storageState, ask about multi-role testing. If not, probe basic auth handling.",
        },
        {
            "question_id": "q3",
            "category": "technical_fundamentals",
            "skill": "Playwright",
            "difficulty": "hard",
            "question": "Describe how you would architect a Playwright test suite for parallel execution across multiple browsers while maintaining test isolation.",
            "intent": "Assess architecture thinking for complex test scenarios",
            "expected_evidence": ["Worker isolation", "Fixture scoping", "Browser contexts", "Shared vs isolated state"],
            "follow_up_strategy": "Probe on specific isolation challenges they've faced. Ask about flaky test strategies.",
        },
        {
            "question_id": "q4",
            "category": "experience_validation",
            "skill": "Test Architecture",
            "difficulty": "medium",
            "question": "You mentioned designing a Page Object Model architecture for 500+ tests. How did you structure it for maintainability? How do you handle pages that share components?",
            "intent": "Validate real-world architecture experience at scale",
            "expected_evidence": ["Component composition", "Inheritance vs composition", "Reusable components", "Naming conventions"],
            "follow_up_strategy": "Ask about how they handle changes when UI components are refactored.",
        },
        {
            "question_id": "q5",
            "category": "technical_fundamentals",
            "skill": "API Testing",
            "difficulty": "medium",
            "question": "Explain your approach to API test automation. How do you handle authentication, data setup, and response validation in your API tests?",
            "intent": "Assess API testing depth and methodology",
            "expected_evidence": ["Request/response validation", "Schema validation", "Auth handling", "Test data management"],
            "follow_up_strategy": "If strong, ask about contract testing. If basic, ask about specific tools used.",
        },
        {
            "question_id": "q6",
            "category": "skill_gap_validation",
            "skill": "Docker",
            "difficulty": "medium",
            "question": "How do you use Docker in your testing workflow? Describe how you'd containerize a test environment.",
            "intent": "Validate Docker knowledge depth (identified as partial match)",
            "expected_evidence": ["Docker Compose", "Test containers", "Image building", "Network configuration"],
            "follow_up_strategy": "If limited knowledge, ask about basic Docker concepts. If strong, ask about orchestration.",
        },
        {
            "question_id": "q7",
            "category": "skill_gap_validation",
            "skill": "Kubernetes",
            "difficulty": "medium",
            "question": "What's your experience with Kubernetes? How would you deploy a test infrastructure on a Kubernetes cluster?",
            "intent": "Validate Kubernetes knowledge (needs validation area)",
            "expected_evidence": ["Pods", "Services", "Deployments", "Helm charts", "Test job orchestration"],
            "follow_up_strategy": "If no experience, understand their willingness to learn. If some, probe on specific patterns.",
        },
        {
            "question_id": "q8",
            "category": "problem_solving",
            "skill": "CI/CD",
            "difficulty": "medium",
            "question": "Your CI pipeline is taking 45 minutes to run the full test suite. Walk me through your approach to diagnosing and reducing this time.",
            "intent": "Assess problem-solving ability in CI/CD context",
            "expected_evidence": ["Parallelization", "Test selection", "Caching", "Pipeline optimization", "Test prioritization"],
            "follow_up_strategy": "Ask about specific optimizations they've implemented in the past.",
        },
        {
            "question_id": "q9",
            "category": "architecture_design",
            "skill": "Test Architecture",
            "difficulty": "hard",
            "question": "Design a testing strategy for a microservices application with 10 services. How would you handle integration testing, contract testing, and end-to-end testing?",
            "intent": "Assess system-level testing architecture thinking",
            "expected_evidence": ["Testing pyramid", "Contract testing", "Service virtualization", "E2E scope", "Environment management"],
            "follow_up_strategy": "Probe on how they handle test data across services.",
        },
        {
            "question_id": "q10",
            "category": "closing",
            "skill": "General",
            "difficulty": "easy",
            "question": "What excites you most about this role? Is there anything about the tech stack or team structure you'd like to know more about?",
            "intent": "Cultural fit and motivation assessment",
            "expected_evidence": ["Genuine interest", "Relevant questions", "Growth mindset"],
            "follow_up_strategy": "Answer their questions briefly and close the interview.",
        },
    ],
    "total_questions": 10,
    "estimated_duration_minutes": 45,
}

MOCK_ANSWER_EVALUATION = {
    "evaluations": [
        {
            "dimension": "technical_accuracy",
            "score": 82,
            "reasoning": "Candidate demonstrated solid understanding of the concept with some gaps in advanced areas.",
            "evidence": ["Correctly explained core approach", "Mentioned relevant tools and patterns"],
            "confidence": 0.8,
        },
        {
            "dimension": "depth_of_knowledge",
            "score": 75,
            "reasoning": "Good foundational knowledge with some areas that could be deeper.",
            "evidence": ["Provided practical examples", "Showed real-world experience"],
            "confidence": 0.75,
        },
        {
            "dimension": "communication",
            "score": 85,
            "reasoning": "Clear and structured communication. Explained complex topics well.",
            "evidence": ["Logical flow in answer", "Used concrete examples"],
            "confidence": 0.85,
        },
    ],
    "next_action": "move_to_next_topic",
    "follow_up_suggestion": None,
}

MOCK_REPORT = {
    "candidate_name": "Alex Rodriguez",
    "position": "Senior QA Automation Engineer",
    "overall_match_score": 79.5,
    "technical_score": 82.0,
    "problem_solving_score": 76.0,
    "communication_score": 85.0,
    "skill_evaluations": [
        {"skill": "Playwright", "score": 92, "confidence": 0.91, "evidence": ["Strong migration experience", "Deep framework knowledge"], "demonstrated": True},
        {"skill": "TypeScript", "score": 85, "confidence": 0.85, "evidence": ["Primary language", "Framework integration"], "demonstrated": True},
        {"skill": "API Testing", "score": 80, "confidence": 0.80, "evidence": ["Built automation framework", "Pytest experience"], "demonstrated": True},
        {"skill": "CI/CD", "score": 78, "confidence": 0.75, "evidence": ["GitHub Actions", "Pipeline optimization"], "demonstrated": True},
        {"skill": "Docker", "score": 65, "confidence": 0.60, "evidence": ["Basic usage mentioned", "Limited depth shown"], "demonstrated": False},
        {"skill": "Kubernetes", "score": 30, "confidence": 0.40, "evidence": ["No practical experience demonstrated"], "demonstrated": False},
        {"skill": "Test Architecture", "score": 88, "confidence": 0.88, "evidence": ["POM design", "500+ test management", "Team leadership"], "demonstrated": True},
    ],
    "strengths": [
        "Strong Playwright expertise with proven migration experience",
        "Solid test architecture and design pattern knowledge",
        "Good leadership and mentoring skills",
        "Clear technical communication",
        "Practical CI/CD experience",
    ],
    "knowledge_gaps": [
        "Limited Kubernetes experience",
        "Docker knowledge appears basic",
        "No cloud architecture depth",
        "Security testing not demonstrated",
    ],
    "validated_experience": [
        "Selenium to Playwright migration - confirmed with detailed technical discussion",
        "Page Object Model architecture at scale - demonstrated understanding",
        "CI/CD pipeline management - confirmed with practical examples",
    ],
    "areas_requiring_validation": [
        "Docker proficiency in production environments",
        "Ability to learn Kubernetes quickly",
        "Performance testing methodology depth",
    ],
    "interview_summary": (
        "Alex Rodriguez demonstrated strong expertise in Playwright and test automation architecture, "
        "consistent with their resume. They showed excellent technical communication and practical "
        "problem-solving skills. Key gaps were identified in container orchestration (Kubernetes) "
        "and cloud architecture. Docker knowledge appears foundational but may need development "
        "for the role requirements. Overall a strong candidate for the automation aspects of the "
        "role with growth needed in infrastructure areas."
    ),
    "recommendation": "match",
    "disclaimer": (
        "AI-generated assessment for decision support. "
        "Final hiring decisions should be made by qualified human reviewers."
    ),
}


MOCK_ADAPTIVE_DECISION = {
    "score": 78,
    "confidence": 0.8,
    "key_points": ["Explained core concept clearly", "Provided practical example"],
    "gaps_identified": ["Could have mentioned edge cases"],
    "next_action": "move_to_next_topic",
    "follow_up_question": None,
    "reasoning": "Candidate demonstrated solid understanding. Moving to next topic to cover remaining skills.",
}


class MockLLMProvider(LLMProvider):
    """Mock LLM provider for development/demo without API keys."""

    async def generate_structured(
        self, prompt: str, response_schema: type, context: dict[str, Any] | None = None
    ) -> Any:
        """Return mock structured data based on prompt context."""
        logger.info("mock_llm_structured_generation", prompt_length=len(prompt))

        # Detect what kind of generation is requested based on the INSTRUCTION part
        # (first 200 chars) to avoid matching embedded data
        prompt_lower = prompt.lower()
        instruction = prompt_lower[:300]

        if "interview plan" in instruction or "generate a personalized" in instruction:
            return MOCK_INTERVIEW_PLAN
        elif "technical interviewer conducting" in instruction or "decide what to do next" in instruction:
            return MOCK_ADAPTIVE_DECISION
        elif "skill gap" in instruction or "skill_gap" in instruction:
            return MOCK_SKILL_GAP
        elif "evaluat" in instruction and "answer" in instruction:
            return MOCK_ANSWER_EVALUATION
        elif "report" in instruction or "assessment report" in instruction:
            return MOCK_REPORT
        elif "job" in instruction and ("description" in instruction or "requirement" in instruction):
            return MOCK_JOB_PROFILE
        elif "candidate" in instruction and "resume" in instruction:
            return MOCK_CANDIDATE_PROFILE
        elif "report" in prompt_lower:
            return MOCK_REPORT
        else:
            return {"status": "mock_response", "data": "Generated in development mode"}

    async def generate_text(self, prompt: str, context: dict[str, Any] | None = None) -> str:
        """Return mock text response."""
        logger.info("mock_llm_text_generation", prompt_length=len(prompt))
        return "This is a development mode response. Configure GEMINI_API_KEY for real AI generation."
