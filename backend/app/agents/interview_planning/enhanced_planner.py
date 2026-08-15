"""Enhanced Interview Question Planner - intelligent question composition from multiple sources."""

from __future__ import annotations

from typing import Any, Optional
from uuid import UUID

from app.agents.interview_planning.agent import InterviewPlanningAgent
from app.agents.taxonomy.agent import TaxonomyNormalizationAgent
from app.application.interfaces import LLMProvider, ObservabilityProvider, VectorStore
from app.application.services.question_bank_service import QuestionBankService
from app.core.logging import get_logger
from app.domain.enums import QuestionSource

logger = get_logger(__name__)


QUESTION_COMPOSITION_PROMPT = """You are an interview question composition specialist. Given the following sources of questions, create a final coherent interview set.

INTERVIEW CONFIGURATION:
- Total questions needed: {total_questions}
- Mandatory questions: {mandatory_count}
- JD-driven percentage: {jd_percentage}%
- CV-driven percentage: {cv_percentage}%
- Required categories: {required_categories}

CANDIDATE CONTEXT:
- Role: {role}
- Seniority: {seniority}
- Key skills from JD: {jd_skills}
- Key skills from CV: {cv_skills}
- Skills needing validation: {validation_skills}

MANDATORY QUESTIONS (must include as-is):
{mandatory_questions}

RETRIEVED BANK QUESTIONS (high-quality existing questions, may reuse):
{bank_questions}

GENERATED QUESTIONS (newly created for gaps):
{generated_questions}

Your task:
1. Include ALL mandatory questions
2. Select the best bank questions that are relevant and non-duplicated
3. Fill remaining slots with generated questions
4. Ensure questions are ordered naturally: intro -> experience -> technical -> problem-solving -> behavioral -> leadership -> closing
5. Avoid semantic duplicates (two questions asking essentially the same thing)
6. Ensure good coverage of required categories
7. Balance JD-driven vs CV-driven questions per the configured percentage

For each question in the final set, return:
- question_id: unique identifier (q1, q2, etc.)
- category: the question category
- skill: skill being assessed
- difficulty: difficulty level
- question: the question text
- intent: what we're trying to learn
- expected_evidence: what a strong answer includes
- follow_up_strategy: how to adapt
- source: one of "mandatory", "question_bank", "positive_feedback", "job_description", "candidate_cv", "job_and_cv", "behavioral", "leadership", "cultural_fit", "generated"
- bank_question_id: UUID of the bank question if reused, null otherwise

Return as JSON:
{{
    "questions": [array of question objects],
    "total_questions": integer,
    "estimated_duration_minutes": integer,
    "composition_summary": {{
        "mandatory": count,
        "question_bank": count,
        "generated": count,
        "jd_driven": count,
        "cv_driven": count
    }}
}}
"""


class EnhancedInterviewPlanner:
    """Intelligently composes interview questions from multiple sources.

    Pipeline:
    1. Normalize JD/CV with TaxonomyAgent
    2. Determine required question count and category distribution
    3. Retrieve mandatory questions from bank
    4. Retrieve high-quality existing questions via semantic search
    5. Generate only missing questions
    6. Compose final interview set (deduplicate, order, balance)
    """

    def __init__(
        self,
        llm_provider: LLMProvider,
        observability: ObservabilityProvider,
        vector_store: Optional[VectorStore] = None,
        question_bank_service: Optional[QuestionBankService] = None,
    ):
        self._llm = llm_provider
        self._obs = observability
        self._vector = vector_store
        self._qb_service = question_bank_service
        self._taxonomy_agent = TaxonomyNormalizationAgent(llm_provider, observability)
        self._base_planner = InterviewPlanningAgent(llm_provider, observability)

    async def generate_enhanced_plan(
        self,
        candidate_profile: dict[str, Any],
        job_profile: dict[str, Any],
        skill_gap_data: dict[str, Any],
        configuration: Optional[dict[str, Any]] = None,
        num_questions: int = 12,
    ) -> dict[str, Any]:
        """Generate an intelligent interview plan using the full pipeline.

        Falls back to the base planner if enhanced features are unavailable.
        """
        config = configuration or {}
        total_questions = config.get("total_questions", num_questions)
        jd_pct = config.get("jd_question_percentage", 60)
        cv_pct = config.get("cv_question_percentage", 40)
        use_mandatory = config.get("use_mandatory_questions", True)
        reuse_approved = config.get("reuse_approved_questions", True)
        generate_only_needed = config.get("generate_only_when_needed", True)
        categories_config = config.get("categories_config", {})

        # Step 1: Taxonomy normalization (non-blocking, fallback gracefully)
        jd_taxonomy = {}
        cv_taxonomy = {}
        try:
            jd_text = job_profile.get("raw_text") or str(job_profile)
            cv_text = candidate_profile.get("raw_text") or str(candidate_profile)

            if len(jd_text) > 50:
                jd_taxonomy = await self._taxonomy_agent.normalize_job_description(jd_text)
            if len(cv_text) > 50:
                cv_taxonomy = await self._taxonomy_agent.normalize_cv(cv_text)
        except Exception as e:
            logger.warning("taxonomy_normalization_failed", error=str(e))

        role = jd_taxonomy.get("role") or job_profile.get("title", "")
        seniority = jd_taxonomy.get("seniority") or job_profile.get("seniority", "")

        # Step 2: Determine required categories
        required_categories = self._determine_required_categories(
            seniority, categories_config
        )

        # Step 3: Retrieve mandatory questions
        mandatory_questions = []
        if use_mandatory and self._qb_service:
            try:
                mandatory_models = await self._qb_service.get_mandatory_questions(
                    profile=role, seniority=seniority
                )
                mandatory_questions = [
                    {
                        "question_id": f"m{i+1}",
                        "question": q.question_text,
                        "category": q.category,
                        "skill": q.skill or "",
                        "difficulty": q.difficulty,
                        "source": QuestionSource.MANDATORY.value,
                        "bank_question_id": str(q.id),
                    }
                    for i, q in enumerate(mandatory_models[:5])  # Cap at 5 mandatory
                ]
            except Exception as e:
                logger.warning("mandatory_question_retrieval_failed", error=str(e))

        # Step 4: Retrieve existing high-quality questions via semantic search
        bank_questions = []
        if reuse_approved and self._qb_service:
            try:
                # Build search queries from validation areas
                validation_areas = skill_gap_data.get("priority_validation_areas", [])
                jd_skills = [s.get("canonical", "") for s in jd_taxonomy.get("skills", [])]
                search_topics = validation_areas + jd_skills

                for topic in search_topics[:6]:  # Limit searches
                    if not topic:
                        continue
                    results = await self._qb_service.retrieve_questions_for_interview(
                        query=topic,
                        profile=role or None,
                        seniority=seniority or None,
                        n_results=3,
                        threshold=0.60,  # Slightly lower for retrieval
                    )
                    for r in results:
                        meta = r.get("metadata", {})
                        bank_questions.append({
                            "question_id": f"b{len(bank_questions)+1}",
                            "question": r.get("document", ""),
                            "category": meta.get("category", "technical"),
                            "skill": meta.get("skill", ""),
                            "difficulty": meta.get("difficulty", "medium"),
                            "source": QuestionSource.QUESTION_BANK.value,
                            "bank_question_id": meta.get("question_id"),
                            "similarity": r.get("similarity", 0),
                        })
            except Exception as e:
                logger.warning("bank_question_retrieval_failed", error=str(e))

        # Deduplicate bank questions
        seen_texts = set()
        unique_bank = []
        for q in bank_questions:
            text_key = q["question"][:80].lower()
            if text_key not in seen_texts:
                seen_texts.add(text_key)
                unique_bank.append(q)
        bank_questions = unique_bank[:8]  # Cap

        # Step 5: Calculate remaining questions to generate
        mandatory_count = len(mandatory_questions)
        bank_count = min(len(bank_questions), total_questions - mandatory_count - 2)  # Reserve 2 for intro/closing
        remaining = total_questions - mandatory_count - bank_count

        # Step 6: Generate missing questions using base planner
        generated_questions = []
        if remaining > 0 or not generate_only_needed:
            try:
                base_plan = await self._base_planner.generate_plan(
                    candidate_profile=candidate_profile,
                    job_profile=job_profile,
                    skill_gap_data=skill_gap_data,
                    num_questions=max(remaining, 5),
                )
                for q in base_plan.get("questions", []):
                    q["source"] = self._classify_source(q, jd_taxonomy, cv_taxonomy)
                    q["bank_question_id"] = None
                generated_questions = base_plan.get("questions", [])
            except Exception as e:
                logger.warning("question_generation_failed", error=str(e))

        # Step 7: Compose final interview using LLM for intelligent ordering
        if mandatory_questions or bank_questions:
            final_plan = await self._compose_final_plan(
                mandatory_questions=mandatory_questions,
                bank_questions=bank_questions[:bank_count],
                generated_questions=generated_questions,
                total_questions=total_questions,
                jd_pct=jd_pct,
                cv_pct=cv_pct,
                role=role,
                seniority=seniority,
                jd_taxonomy=jd_taxonomy,
                cv_taxonomy=cv_taxonomy,
                skill_gap_data=skill_gap_data,
                required_categories=required_categories,
            )
        else:
            # Fallback: use generated questions directly
            final_plan = {
                "questions": generated_questions[:total_questions],
                "total_questions": min(len(generated_questions), total_questions),
                "estimated_duration_minutes": total_questions * 4,
                "composition_summary": {
                    "mandatory": 0,
                    "question_bank": 0,
                    "generated": min(len(generated_questions), total_questions),
                    "jd_driven": 0,
                    "cv_driven": 0,
                },
            }

        # Ensure sources are tagged
        for q in final_plan.get("questions", []):
            if "source" not in q:
                q["source"] = QuestionSource.GENERATED.value
            if "bank_question_id" not in q:
                q["bank_question_id"] = None

        # Step 8: Store generated questions in bank for future use
        if self._qb_service:
            await self._store_generated_questions(final_plan.get("questions", []), role, seniority)

        # Increment usage for reused bank questions
        if self._qb_service:
            for q in final_plan.get("questions", []):
                bid = q.get("bank_question_id")
                if bid:
                    try:
                        from uuid import UUID as UUIDType
                        await self._qb_service.increment_usage(UUIDType(bid))
                    except Exception:
                        pass

        self._obs.log_generation(
            name="enhanced_interview_planning",
            model="gemini",
            input_data={
                "role": role,
                "seniority": seniority,
                "total_questions": total_questions,
                "mandatory_count": mandatory_count,
                "bank_retrieved": len(bank_questions),
            },
            output_data=final_plan.get("composition_summary", {}),
            metadata={"agent": "EnhancedInterviewPlanner"},
        )

        logger.info(
            "enhanced_plan_generated",
            total=final_plan.get("total_questions"),
            mandatory=len(mandatory_questions),
            bank=bank_count,
            generated=len(generated_questions),
        )

        return final_plan

    async def _compose_final_plan(
        self,
        mandatory_questions: list[dict],
        bank_questions: list[dict],
        generated_questions: list[dict],
        total_questions: int,
        jd_pct: int,
        cv_pct: int,
        role: str,
        seniority: str,
        jd_taxonomy: dict,
        cv_taxonomy: dict,
        skill_gap_data: dict,
        required_categories: list[str],
    ) -> dict[str, Any]:
        """Use LLM to compose a coherent final interview from all sources."""
        jd_skills = [s.get("canonical", "") for s in jd_taxonomy.get("skills", [])]
        cv_skills = [s.get("canonical", "") for s in cv_taxonomy.get("skills", [])]
        validation_skills = skill_gap_data.get("priority_validation_areas", [])

        prompt = QUESTION_COMPOSITION_PROMPT.format(
            total_questions=total_questions,
            mandatory_count=len(mandatory_questions),
            jd_percentage=jd_pct,
            cv_percentage=cv_pct,
            required_categories=", ".join(required_categories),
            role=role,
            seniority=seniority,
            jd_skills=", ".join(jd_skills[:10]),
            cv_skills=", ".join(cv_skills[:10]),
            validation_skills=", ".join(str(v) for v in validation_skills[:5]),
            mandatory_questions=self._format_questions(mandatory_questions),
            bank_questions=self._format_questions(bank_questions),
            generated_questions=self._format_questions(generated_questions[:10]),
        )

        try:
            raw_output = await self._llm.generate_structured(
                prompt=prompt,
                response_schema=dict,
            )

            questions = raw_output.get("questions", [])
            # Ensure question IDs are unique
            for i, q in enumerate(questions):
                q["question_id"] = f"q{i+1}"

            return {
                "questions": questions[:total_questions],
                "total_questions": min(len(questions), total_questions),
                "estimated_duration_minutes": raw_output.get("estimated_duration_minutes", total_questions * 4),
                "composition_summary": raw_output.get("composition_summary", {}),
            }
        except Exception as e:
            logger.warning("composition_llm_failed", error=str(e))
            # Fallback: simple concatenation with ordering
            all_questions = mandatory_questions + bank_questions + generated_questions
            return {
                "questions": all_questions[:total_questions],
                "total_questions": min(len(all_questions), total_questions),
                "estimated_duration_minutes": total_questions * 4,
                "composition_summary": {
                    "mandatory": len(mandatory_questions),
                    "question_bank": len(bank_questions),
                    "generated": len(generated_questions),
                },
            }

    def _determine_required_categories(
        self, seniority: str, categories_config: dict
    ) -> list[str]:
        """Determine which question categories are required based on seniority and config."""
        if categories_config:
            return [cat for cat, enabled in categories_config.items() if enabled]

        # Default based on seniority
        base = ["technical", "behavioral", "problem_solving", "communication"]
        if seniority and seniority.lower() in ("senior", "lead", "principal", "staff", "director"):
            base.append("leadership")
        return base

    def _classify_source(
        self, question: dict, jd_taxonomy: dict, cv_taxonomy: dict
    ) -> str:
        """Classify a generated question's source based on its content."""
        skill = question.get("skill", "").lower()
        category = question.get("category", "").lower()

        # Check category-based sources
        if category in ("behavioral",):
            return QuestionSource.BEHAVIORAL.value
        if category in ("leadership",):
            return QuestionSource.LEADERSHIP.value
        if category in ("cultural_fit",):
            return QuestionSource.CULTURAL_FIT.value

        # Check if skill appears in JD taxonomy
        jd_skills = {s.get("canonical", "").lower() for s in jd_taxonomy.get("skills", [])}
        jd_tech = {t.get("canonical", "").lower() for t in jd_taxonomy.get("technologies", [])}
        cv_skills = {s.get("canonical", "").lower() for s in cv_taxonomy.get("skills", [])}
        cv_tech = {t.get("canonical", "").lower() for t in cv_taxonomy.get("technologies", [])}

        in_jd = skill in jd_skills or skill in jd_tech
        in_cv = skill in cv_skills or skill in cv_tech

        if in_jd and in_cv:
            return QuestionSource.JOB_AND_CV.value
        elif in_jd:
            return QuestionSource.JOB_DESCRIPTION.value
        elif in_cv:
            return QuestionSource.CANDIDATE_CV.value

        return QuestionSource.GENERATED.value

    async def _store_generated_questions(
        self, questions: list[dict], role: str, seniority: str
    ) -> None:
        """Store newly generated questions in the bank for future retrieval."""
        for q in questions:
            source = q.get("source", "")
            bank_id = q.get("bank_question_id")
            # Only store questions that were generated (not reused from bank)
            if bank_id or source in (QuestionSource.MANDATORY.value, QuestionSource.QUESTION_BANK.value):
                continue
            try:
                await self._qb_service.store_generated_question(
                    question_text=q.get("question", ""),
                    profile=role,
                    seniority=seniority,
                    skill=q.get("skill"),
                    category=q.get("category", "technical"),
                    difficulty=q.get("difficulty", "medium"),
                )
            except Exception as e:
                logger.debug("generated_question_store_failed", error=str(e))

    def _format_questions(self, questions: list[dict]) -> str:
        """Format questions for prompt inclusion."""
        if not questions:
            return "(none)"
        lines = []
        for q in questions:
            lines.append(
                f"- [{q.get('category', 'technical')}] [{q.get('difficulty', 'medium')}] "
                f"{q.get('question', q.get('question_text', ''))}"
            )
        return "\n".join(lines)
