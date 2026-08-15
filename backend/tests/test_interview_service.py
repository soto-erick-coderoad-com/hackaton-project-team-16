"""Unit tests for InterviewService."""

import pytest
import uuid
from unittest.mock import AsyncMock, MagicMock

from app.application.services.interview_service import InterviewService
from app.domain.enums import InterviewStatus


@pytest.fixture
def mock_repo():
    repo = AsyncMock()
    repo.create.return_value = {"id": str(uuid.uuid4()), "title": "Test", "status": "draft"}
    return repo


@pytest.fixture
def mock_llm():
    """LLM mock that returns appropriate data based on prompt content."""
    llm = AsyncMock()

    def side_effect(prompt, response_schema, context=None):
        prompt_lower = prompt.lower()
        if "job" in prompt_lower and "description" in prompt_lower:
            return {
                "title": "Test Engineer",
                "seniority": "senior",
                "required_skills": ["Python", "FastAPI"],
                "preferred_skills": [],
                "required_experience_years": 5,
                "responsibilities": ["Build things"],
                "technical_competencies": ["Python"],
            }
        else:
            return {
                "name": "Test Candidate",
                "email": "test@test.com",
                "years_of_experience": 5,
                "current_role": "Engineer",
                "roles": [],
                "technical_skills": ["Python", "FastAPI"],
                "programming_languages": ["Python"],
                "frameworks": ["FastAPI"],
                "tools": [],
                "certifications": [],
                "relevant_experience": [],
            }

    llm.generate_structured.side_effect = side_effect
    return llm


@pytest.fixture
def mock_parser():
    parser = AsyncMock()
    parser.parse.return_value = "Extracted document text"
    return parser


@pytest.fixture
def mock_observability():
    obs = MagicMock()
    return obs


@pytest.fixture
def mock_vector_store():
    vs = AsyncMock()
    return vs


@pytest.fixture
def service(mock_repo, mock_llm, mock_parser, mock_observability, mock_vector_store):
    return InterviewService(
        repository=mock_repo,
        llm_provider=mock_llm,
        document_parser=mock_parser,
        observability=mock_observability,
        vector_store=mock_vector_store,
    )


@pytest.mark.asyncio
async def test_create_interview(service, mock_repo):
    result = await service.create_interview("Test Interview")
    mock_repo.create.assert_called_once_with({
        "title": "Test Interview",
        "recruiter_id": None,
        "interview_plan": {"_num_questions": 10},
    })
    assert "id" in result


@pytest.mark.asyncio
async def test_upload_job_description(service, mock_repo, mock_parser, mock_llm):
    interview_id = uuid.uuid4()
    mock_repo.get_by_id.return_value = {"interview_plan": {}}

    result = await service.upload_job_description(
        interview_id=interview_id,
        file_content=b"pdf content",
        filename="jd.pdf",
        content_type="application/pdf",
    )

    mock_parser.parse.assert_called_once()
    mock_llm.generate_structured.assert_called_once()
    assert result["status"] == "uploaded"


@pytest.mark.asyncio
async def test_upload_candidate_resume(service, mock_repo, mock_parser, mock_llm):
    interview_id = uuid.uuid4()
    mock_repo.get_by_id.return_value = {"interview_plan": {}}

    result = await service.upload_candidate_resume(
        interview_id=interview_id,
        file_content=b"pdf content",
        filename="resume.pdf",
        content_type="application/pdf",
    )

    assert result["status"] == "uploaded"
    assert "candidate_profile" in result


@pytest.mark.asyncio
async def test_get_next_question_completion(service, mock_repo):
    interview_id = uuid.uuid4()
    mock_repo.get_by_id.return_value = {
        "interview_state": {"current_question_index": 9},
        "interview_plan": {"questions": [{"question_id": f"q{i}"} for i in range(10)]},
    }

    result = await service.get_next_question(interview_id)
    assert result["is_complete"] is True
    assert result["progress"] == 1.0
