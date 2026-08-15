"""Tests for the interview platform enhancements.

Covers:
- Duplicate application prevention
- Question bank service
- Taxonomy normalization
- Interview configuration
- Role normalization
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

from app.application.services.application_service import (
    ApplicationService,
    DuplicateApplicationError,
    normalize_role,
    extract_seniority,
)
from app.application.services.question_bank_service import QuestionBankService
from app.domain.enums import (
    ApplicationStatus,
    QuestionCategory,
    QuestionDifficulty,
    QuestionSource,
    VoiceGender,
)
from app.schemas.question_bank import QuestionBankCreate, QuestionFeedbackCreate
from app.schemas.interview_config import InterviewConfigurationCreate
from app.schemas.taxonomy import TaxonomyNormalizationResult


# ===========================================================================
# Role Normalization Tests
# ===========================================================================


class TestRoleNormalization:
    """Tests for role normalization logic."""

    def test_basic_normalization(self):
        assert normalize_role("Senior QA Automation Engineer") == "senior qa automation engineer"

    def test_sr_abbreviation(self):
        assert normalize_role("Sr. QA Automation Engineer") == "senior qa automation engineer"

    def test_jr_abbreviation(self):
        assert normalize_role("Jr. Developer") == "junior developer"

    def test_eng_abbreviation(self):
        assert normalize_role("Sr. QA Automation Eng.") == "senior qa automation engineer"

    def test_empty_string(self):
        assert normalize_role("") == ""

    def test_whitespace_handling(self):
        assert normalize_role("  Senior   QA   Engineer  ") == "senior qa engineer"

    def test_same_role_different_format(self):
        """Sr. and Senior should normalize to the same value."""
        assert normalize_role("Sr. QA Automation Engineer") == normalize_role("Senior QA Automation Engineer")

    def test_different_roles_remain_different(self):
        """QA Engineer and QA Automation Engineer are different."""
        assert normalize_role("QA Engineer") != normalize_role("QA Automation Engineer")


class TestExtractSeniority:
    """Tests for seniority extraction."""

    def test_senior(self):
        assert extract_seniority("Senior QA Engineer") == "senior"

    def test_junior(self):
        assert extract_seniority("Junior Developer") == "junior"

    def test_lead(self):
        assert extract_seniority("Lead Engineer") == "lead"

    def test_no_seniority(self):
        assert extract_seniority("QA Engineer") is None


# ===========================================================================
# Enum Tests
# ===========================================================================


class TestEnums:
    """Tests for new domain enums."""

    def test_question_source_values(self):
        assert QuestionSource.MANDATORY.value == "mandatory"
        assert QuestionSource.QUESTION_BANK.value == "question_bank"
        assert QuestionSource.POSITIVE_FEEDBACK.value == "positive_feedback"
        assert QuestionSource.JOB_DESCRIPTION.value == "job_description"
        assert QuestionSource.CANDIDATE_CV.value == "candidate_cv"
        assert QuestionSource.JOB_AND_CV.value == "job_and_cv"
        assert QuestionSource.GENERATED.value == "generated"

    def test_application_status_values(self):
        assert ApplicationStatus.APPLIED.value == "applied"
        assert ApplicationStatus.IN_PROGRESS.value == "in_progress"
        assert ApplicationStatus.COMPLETED.value == "completed"
        assert ApplicationStatus.WITHDRAWN.value == "withdrawn"

    def test_voice_gender_values(self):
        assert VoiceGender.MALE.value == "male"
        assert VoiceGender.FEMALE.value == "female"

    def test_extended_question_categories(self):
        assert QuestionCategory.BEHAVIORAL.value == "behavioral"
        assert QuestionCategory.LEADERSHIP.value == "leadership"
        assert QuestionCategory.CULTURAL_FIT.value == "cultural_fit"
        assert QuestionCategory.COMMUNICATION.value == "communication"
        assert QuestionCategory.TECHNICAL.value == "technical"


# ===========================================================================
# Schema Validation Tests
# ===========================================================================


class TestSchemaValidation:
    """Tests for Pydantic schema validation."""

    def test_question_bank_create_valid(self):
        q = QuestionBankCreate(
            question_text="How would you design a Playwright automation framework for a large project?",
            profile="QA Engineer",
            technology="Playwright",
            seniority="Senior",
            category="technical",
            difficulty="hard",
        )
        assert q.question_text.startswith("How would")
        assert q.category == "technical"

    def test_question_bank_create_short_text(self):
        with pytest.raises(Exception):
            QuestionBankCreate(question_text="Too short", category="technical")

    def test_question_bank_create_invalid_category(self):
        with pytest.raises(Exception):
            QuestionBankCreate(
                question_text="This is a valid length question text for testing purposes.",
                category="invalid_category",
            )

    def test_interview_config_percentage_validation(self):
        config = InterviewConfigurationCreate(
            total_questions=12,
            jd_question_percentage=60,
            cv_question_percentage=40,
        )
        assert config.jd_question_percentage + config.cv_question_percentage == 100

    def test_interview_config_invalid_percentage(self):
        with pytest.raises(Exception):
            InterviewConfigurationCreate(
                total_questions=12,
                jd_question_percentage=60,
                cv_question_percentage=50,  # 60 + 50 != 100
            )

    def test_interview_config_voice_gender_validation(self):
        config = InterviewConfigurationCreate(
            jd_question_percentage=60,
            cv_question_percentage=40,
            voice_gender="female",
        )
        assert config.voice_gender == "female"

    def test_interview_config_invalid_voice_gender(self):
        with pytest.raises(Exception):
            InterviewConfigurationCreate(
                jd_question_percentage=60,
                cv_question_percentage=40,
                voice_gender="robot",
            )

    def test_question_feedback_rating_bounds(self):
        fb = QuestionFeedbackCreate(rating=5, approved=True, comment="Great question")
        assert fb.rating == 5

    def test_question_feedback_invalid_rating(self):
        with pytest.raises(Exception):
            QuestionFeedbackCreate(rating=6)  # Must be 1-5

    def test_taxonomy_normalization_result(self):
        result = TaxonomyNormalizationResult(
            role="QA Automation Engineer",
            seniority="senior",
            skills=[{"canonical": "UI Automation", "original_terms": ["browser automation"]}],
            technologies=[{"canonical": "Playwright", "original_terms": ["Playwright JS"]}],
            acronyms=[{"term": "E2E", "expansion": "End-to-End"}],
        )
        assert result.role == "QA Automation Engineer"
        assert len(result.skills) == 1
        assert result.skills[0].canonical == "UI Automation"


# ===========================================================================
# Application Service Tests (with mocked DB)
# ===========================================================================


class TestApplicationServiceDuplicateCheck:
    """Tests for duplicate application prevention logic."""

    @pytest.mark.asyncio
    async def test_create_application_success(self):
        """First application should succeed."""
        mock_session = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None  # No existing application
        mock_session.execute.return_value = mock_result
        mock_session.flush = AsyncMock()

        service = ApplicationService(mock_session)
        # The service will call execute (for duplicate check) then add + flush
        app = await service.create_application(
            candidate_email="test@example.com",
            canonical_role="QA Automation Engineer",
            seniority="senior",
        )
        assert app is not None

    @pytest.mark.asyncio
    async def test_duplicate_application_raises_error(self):
        """Second application for same role should raise DuplicateApplicationError."""
        mock_session = AsyncMock()
        mock_existing = MagicMock()
        mock_existing.id = uuid4()
        mock_existing.candidate_email = "test@example.com"
        mock_existing.canonical_role = "qa automation engineer"
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_existing
        mock_session.execute.return_value = mock_result

        service = ApplicationService(mock_session)
        with pytest.raises(DuplicateApplicationError) as exc_info:
            await service.create_application(
                candidate_email="test@example.com",
                canonical_role="QA Automation Engineer",
                seniority="senior",
            )
        assert exc_info.value.existing_application_id == mock_existing.id


# ===========================================================================
# Question Bank Service Tests
# ===========================================================================


class TestQuestionBankCSVParsing:
    """Tests for CSV upload parsing."""

    @pytest.mark.asyncio
    async def test_csv_upload_parsing(self):
        """Test that CSV content is parsed correctly."""
        mock_session = AsyncMock()
        mock_session.flush = AsyncMock()
        mock_session.refresh = AsyncMock()
        mock_vector = AsyncMock()

        service = QuestionBankService(mock_session, mock_vector)

        csv_content = """question,profile,technology,seniority,category,difficulty,language,mandatory
"Explain Playwright fixtures.",QA Engineer,Playwright,Senior,technical,medium,English,true
"Tell me about a conflict.",QA Engineer,,Senior,behavioral,medium,English,false
"""
        # This will try to interact with the session, which is mocked
        # We're mainly testing the parsing logic here
        result = await service.upload_csv(csv_content, created_by=uuid4())
        # Should parse 2 rows (may have DB errors due to mocking)
        assert result["total_rows"] >= 2


# ===========================================================================
# Model Import Tests
# ===========================================================================


class TestModelImports:
    """Tests that all new models can be imported without errors."""

    def test_import_new_models(self):
        from app.infrastructure.database.models import (
            QuestionBankModel,
            QuestionVersionModel,
            QuestionFeedbackModel,
            CandidateApplicationModel,
            InterviewPolicyModel,
            InterviewConfigurationModel,
            TaxonomySkillModel,
            TaxonomyTechnologyModel,
            TaxonomyRoleModel,
            TaxonomyAcronymModel,
        )
        assert QuestionBankModel.__tablename__ == "question_bank"
        assert CandidateApplicationModel.__tablename__ == "candidate_applications"
        assert TaxonomySkillModel.__tablename__ == "taxonomy_skills"

    def test_import_enhanced_planner(self):
        from app.agents.interview_planning.enhanced_planner import EnhancedInterviewPlanner
        assert EnhancedInterviewPlanner is not None

    def test_import_taxonomy_agent(self):
        from app.agents.taxonomy.agent import TaxonomyNormalizationAgent
        assert TaxonomyNormalizationAgent is not None

    def test_import_application_service(self):
        from app.application.services.application_service import ApplicationService
        assert ApplicationService is not None

    def test_import_question_bank_service(self):
        from app.application.services.question_bank_service import QuestionBankService
        assert QuestionBankService is not None


# ===========================================================================
# API Route Registration Tests
# ===========================================================================


class TestRouteRegistration:
    """Tests that all new routes are registered correctly."""

    def test_app_loads_all_routes(self):
        from app.main import app
        route_paths = [r.path for r in app.routes if hasattr(r, "path")]
        # Check key new routes exist
        assert "/api/v1/question-bank" in route_paths or any("/question-bank" in p for p in route_paths)
        assert any("/taxonomy" in p for p in route_paths)
        assert any("/applications" in p for p in route_paths)
        assert any("/interview-config" in p for p in route_paths)

    def test_total_route_count(self):
        from app.main import app
        # We should have significantly more routes than the original
        assert len(app.routes) >= 70


# ===========================================================================
# Configuration Tests
# ===========================================================================


class TestSettings:
    """Tests for configuration settings."""

    def test_voice_ids_in_settings(self):
        from app.core.config import get_settings
        settings = get_settings()
        assert settings.voice_female_id != ""
        assert settings.voice_male_id != ""

    def test_question_retrieval_threshold(self):
        from app.core.config import get_settings
        settings = get_settings()
        assert 0.0 < settings.question_retrieval_threshold <= 1.0
        assert settings.question_retrieval_threshold == 0.80
