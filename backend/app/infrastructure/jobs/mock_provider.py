"""Mock job description provider for local development."""

from __future__ import annotations

from typing import Any

from app.application.interfaces import JobDescriptionProvider
from app.core.logging import get_logger

logger = get_logger(__name__)


class MockJobDescriptionProvider(JobDescriptionProvider):
    """Returns a sample job description for development/testing."""

    def supports(self, url: str) -> bool:
        """Always supports any URL in mock mode."""
        return True

    async def fetch(self, url: str) -> dict[str, Any]:
        """Return a realistic sample job description."""
        logger.info("mock_jd_provider_fetch", url=url)

        return {
            "title": "Senior QA Automation Engineer",
            "raw_text": (
                "Senior QA Automation Engineer\n\n"
                "About the role:\n"
                "We are looking for a Senior QA Automation Engineer to join our engineering team. "
                "You will be responsible for designing, implementing, and maintaining automated testing "
                "frameworks that ensure the quality and reliability of our products.\n\n"
                "Responsibilities:\n"
                "- Design and implement automated testing frameworks using Playwright and TypeScript\n"
                "- Develop and maintain CI/CD pipelines for automated testing\n"
                "- Create and execute test plans for new features\n"
                "- Collaborate with development teams to identify and resolve quality issues\n"
                "- Mentor junior QA engineers\n"
                "- Define and track quality metrics\n"
                "- Implement API testing and performance testing strategies\n\n"
                "Requirements:\n"
                "- 5+ years of experience in QA automation\n"
                "- Strong experience with Playwright or similar E2E frameworks\n"
                "- Proficiency in TypeScript/JavaScript\n"
                "- Experience with Docker and containerized testing environments\n"
                "- Experience with CI/CD tools (GitHub Actions, Jenkins)\n"
                "- Knowledge of Kubernetes for test infrastructure\n"
                "- Experience with AWS services\n"
                "- Strong communication skills in English\n\n"
                "Nice to have:\n"
                "- Experience with performance testing (k6, Locust)\n"
                "- Knowledge of security testing methodologies\n"
                "- Experience with mobile testing (Appium)\n"
                "- Contributions to open-source testing tools\n"
            ),
            "location": "Remote",
            "responsibilities": [
                "Design and implement automated testing frameworks using Playwright and TypeScript",
                "Develop and maintain CI/CD pipelines for automated testing",
                "Create and execute test plans for new features",
                "Collaborate with development teams to identify and resolve quality issues",
                "Mentor junior QA engineers",
                "Define and track quality metrics",
                "Implement API testing and performance testing strategies",
            ],
            "required_skills": [
                "5+ years of experience in QA automation",
                "Strong experience with Playwright or similar E2E frameworks",
                "Proficiency in TypeScript/JavaScript",
                "Experience with Docker and containerized testing environments",
                "Experience with CI/CD tools (GitHub Actions, Jenkins)",
                "Knowledge of Kubernetes for test infrastructure",
                "Experience with AWS services",
                "Strong communication skills in English",
            ],
            "preferred_skills": [
                "Experience with performance testing (k6, Locust)",
                "Knowledge of security testing methodologies",
                "Experience with mobile testing (Appium)",
                "Contributions to open-source testing tools",
            ],
            "requirements_text": [
                "5+ years of experience in QA automation",
                "Strong experience with Playwright or similar E2E frameworks",
                "Proficiency in TypeScript/JavaScript",
                "Experience with Docker and containerized testing environments",
                "Experience with CI/CD tools (GitHub Actions, Jenkins)",
                "Knowledge of Kubernetes for test infrastructure",
                "Experience with AWS services",
                "Strong communication skills in English",
            ],
            "preferred_text": [
                "Experience with performance testing (k6, Locust)",
                "Knowledge of security testing methodologies",
                "Experience with mobile testing (Appium)",
                "Contributions to open-source testing tools",
            ],
            "experience_requirements": "5+ years of experience in QA automation",
            "seniority": "senior",
            "source_url": url,
            "source": "mock",
        }
