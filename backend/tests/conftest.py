"""Pytest configuration and fixtures."""

import pytest


@pytest.fixture
def sample_resume_text():
    return """
    Alex Rodriguez
    Senior QA Automation Engineer
    alex.rodriguez@email.com

    EXPERIENCE:
    Senior QA Automation Engineer | TechCorp | 2021 - Present
    - Led migration from Selenium to Playwright, reducing test execution time by 60%
    - Designed Page Object Model architecture for 500+ automated test cases
    - Mentored team of 3 junior QA engineers
    - Implemented CI/CD pipeline with GitHub Actions for automated test execution

    QA Engineer | StartupXYZ | 2018 - 2021
    - Built API test automation framework using Python and Pytest
    - Implemented performance testing using JMeter
    - Developed Selenium WebDriver test suites for web applications

    Junior Test Engineer | SoftSolutions | 2016 - 2018
    - Manual and automated testing of web applications
    - Created test plans and test cases
    - Bug tracking and reporting using Jira

    SKILLS:
    Languages: TypeScript, Python, JavaScript, Java
    Frameworks: Playwright, Selenium WebDriver, Pytest, Jest, Mocha
    Tools: Jenkins, GitHub Actions, Docker, Postman, JMeter, Grafana
    Certifications: ISTQB Foundation Level, AWS Cloud Practitioner
    """


@pytest.fixture
def sample_job_description_text():
    return """
    Senior QA Automation Engineer

    We are looking for a Senior QA Automation Engineer to join our engineering team.

    Requirements:
    - 5+ years of experience in test automation
    - Strong proficiency in Playwright and TypeScript
    - Experience with API testing and contract testing
    - CI/CD pipeline management (GitHub Actions, Jenkins)
    - Docker and container-based test environments
    - Test architecture and framework design

    Nice to have:
    - Kubernetes experience
    - Cloud architecture (AWS/GCP)
    - Performance and load testing
    - Security testing
    - Mobile testing experience

    Responsibilities:
    - Design and implement test automation frameworks
    - Lead automation strategy for web and API testing
    - Mentor junior team members
    - Collaborate with development teams on quality initiatives
    - Maintain CI/CD pipelines for automated testing
    - Establish testing standards and best practices
    """
