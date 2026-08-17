from __future__ import annotations
"""Interview orchestration service - coordinates use cases."""

import uuid
from typing import Any
from uuid import UUID

from app.application.interfaces import (
    DocumentParser,
    InterviewRepository,
    LLMProvider,
    ObservabilityProvider,
    VectorStore,
)
from app.core.logging import get_logger
from app.domain.enums import InterviewStatus

logger = get_logger(__name__)


class InterviewService:
    """Orchestrates interview lifecycle operations."""

    def __init__(
        self,
        repository: InterviewRepository,
        llm_provider: LLMProvider,
        document_parser: DocumentParser,
        observability: ObservabilityProvider,
        vector_store: VectorStore,
    ):
        self._repo = repository
        self._llm = llm_provider
        self._parser = document_parser
        self._obs = observability
        self._vector = vector_store

    async def create_interview(self, title: str, recruiter_id: UUID | None = None, num_questions: int = 10) -> dict[str, Any]:
        """Create a new interview in DRAFT state."""
        result = await self._repo.create({
            "title": title,
            "recruiter_id": recruiter_id,
            "interview_plan": {"_num_questions": num_questions},
        })
        logger.info("interview_created", interview_id=result["id"])
        return result

    async def get_interview(self, interview_id: UUID) -> dict[str, Any] | None:
        """Get interview details."""
        return await self._repo.get_by_id(interview_id)

    async def upload_job_description(
        self, interview_id: UUID, file_content: bytes, filename: str, content_type: str
    ) -> dict[str, Any]:
        """Parse and store a job description."""
        text = await self._parser.parse(file_content, filename, content_type)

        # Use CandidateAnalysisAgent for structured extraction
        from app.agents.candidate_analysis.agent import CandidateAnalysisAgent

        agent = CandidateAnalysisAgent(self._llm, self._obs)
        job_profile = await agent.analyze_job_description(text)

        # Update interview with job data
        await self._repo.update(interview_id, {
            "title": job_profile.get("title", "Interview"),
        })

        # Store in vector store for RAG during interview
        try:
            await self._vector.add_documents(
                collection=f"interview_{interview_id}",
                documents=[text],
                metadatas=[{"type": "job_description", "interview_id": str(interview_id)}],
                ids=[f"jd_{interview_id}"],
            )
        except Exception as e:
            logger.warning("vector_store_unavailable", error=str(e))

        # Store job profile in interview's interview_plan JSON field
        current = await self._repo.get_by_id(interview_id)
        interview_plan = current.get("interview_plan") or {}
        await self._repo.update(interview_id, {
            "interview_plan": {**interview_plan, "_job_profile": job_profile, "_jd_text": text},
        })

        return {"status": "uploaded", "job_profile": job_profile}

    async def store_job_description_from_url(
        self, interview_id: UUID, job_data: dict[str, Any]
    ) -> dict[str, Any]:
        """Store a job description fetched from a URL (Greenhouse, etc.)."""
        text = job_data.get("raw_text", "")
        title = job_data.get("title", "Interview")

        # Use CandidateAnalysisAgent for deeper structured extraction
        from app.agents.candidate_analysis.agent import CandidateAnalysisAgent

        agent = CandidateAnalysisAgent(self._llm, self._obs)
        job_profile = await agent.analyze_job_description(text)

        # Merge fetched structured data with AI analysis
        job_profile["source_url"] = job_data.get("source_url", "")
        job_profile["source"] = job_data.get("source", "")
        if not job_profile.get("title"):
            job_profile["title"] = title
        if not job_profile.get("responsibilities"):
            job_profile["responsibilities"] = job_data.get("responsibilities", [])
        if not job_profile.get("required_skills"):
            job_profile["required_skills"] = job_data.get("required_skills", [])
        if not job_profile.get("preferred_skills"):
            job_profile["preferred_skills"] = job_data.get("preferred_skills", [])
        if not job_profile.get("seniority"):
            job_profile["seniority"] = job_data.get("seniority", "")

        # Update interview title
        await self._repo.update(interview_id, {"title": title})

        # Store in vector store for RAG
        try:
            await self._vector.add_documents(
                collection=f"interview_{interview_id}",
                documents=[text],
                metadatas=[{"type": "job_description", "interview_id": str(interview_id), "source": "greenhouse"}],
                ids=[f"jd_{interview_id}"],
            )
        except Exception as e:
            logger.warning("vector_store_unavailable", error=str(e))

        # Store in interview_plan
        current = await self._repo.get_by_id(interview_id)
        interview_plan = current.get("interview_plan") or {}
        await self._repo.update(interview_id, {
            "status": InterviewStatus.JOB_ANALYZED,
            "interview_plan": {**interview_plan, "_job_profile": job_profile, "_jd_text": text},
        })

        return {"status": "job_analyzed", "job_profile": job_profile}

    async def assign_candidate(self, interview_id: UUID, candidate_user_id: UUID) -> dict[str, Any]:
        """Assign a candidate user to an interview."""
        interview = await self._repo.get_by_id(interview_id)
        if interview is None:
            raise ValueError("Interview not found")

        await self._repo.update(interview_id, {
            "user_id": candidate_user_id,
        })

        logger.info("candidate_assigned", interview_id=str(interview_id), candidate_user_id=str(candidate_user_id))
        return {"status": "candidate_assigned", "candidate_user_id": str(candidate_user_id)}

    async def upload_candidate_resume(
        self, interview_id: UUID, file_content: bytes, filename: str, content_type: str
    ) -> dict[str, Any]:
        """Parse and store a candidate resume."""
        text = await self._parser.parse(file_content, filename, content_type)

        # Use CandidateAnalysisAgent for structured extraction
        from app.agents.candidate_analysis.agent import CandidateAnalysisAgent

        agent = CandidateAnalysisAgent(self._llm, self._obs)
        candidate_profile = await agent.analyze_resume(text)

        # Store candidate profile and update status
        current = await self._repo.get_by_id(interview_id)
        interview_plan = current.get("interview_plan") or {}
        await self._repo.update(interview_id, {
            "status": InterviewStatus.DOCUMENTS_UPLOADED,
            "interview_plan": {**interview_plan, "_candidate_profile": candidate_profile, "_resume_text": text},
        })

        # Store in vector store
        try:
            await self._vector.add_documents(
                collection=f"interview_{interview_id}",
                documents=[text],
                metadatas=[{"type": "resume", "interview_id": str(interview_id)}],
                ids=[f"resume_{interview_id}"],
            )
        except Exception as e:
            logger.warning("vector_store_unavailable", error=str(e))

        return {"status": "uploaded", "candidate_profile": candidate_profile}

    async def analyze(self, interview_id: UUID) -> dict[str, Any]:
        """Run skill gap analysis."""
        interview = await self._repo.get_by_id(interview_id)
        if interview is None:
            raise ValueError("Interview not found")

        await self._repo.update(interview_id, {"status": InterviewStatus.ANALYZING})

        # Get profiles from stored data
        plan_data = interview.get("interview_plan") or {}
        candidate_profile = plan_data.get("_candidate_profile", {})
        job_profile = plan_data.get("_job_profile", {})

        # Use SkillGapAgent for structured analysis with guardrails
        from app.agents.skill_gap.agent import SkillGapAgent

        agent = SkillGapAgent(self._llm, self._obs)
        skill_gap_data = await agent.analyze(candidate_profile, job_profile)

        await self._repo.update(interview_id, {
            "skill_gap_data": skill_gap_data,
            "status": InterviewStatus.ANALYSIS_READY,
        })

        # Check minimum match threshold - auto-reject if below
        configuration = plan_data.get("_configuration", {})
        minimum_match = configuration.get("minimum_match_percentage")
        overall_match = skill_gap_data.get("overall_match_score", 100)
        rejected = False

        if minimum_match is not None and overall_match < minimum_match:
            await self._repo.update(interview_id, {"status": InterviewStatus.FAILED})
            rejected = True
            logger.info(
                "candidate_auto_rejected",
                interview_id=str(interview_id),
                overall_match=overall_match,
                minimum_required=minimum_match,
            )

        return {
            "status": "rejected" if rejected else "analysis_ready",
            "rejected": rejected,
            "rejection_reason": f"Candidate match score ({overall_match}%) is below the minimum threshold ({minimum_match}%)." if rejected else None,
            "overall_match_score": overall_match,
            "minimum_match_percentage": minimum_match,
            "skill_gap_data": skill_gap_data,
            "candidate_profile": candidate_profile,
            "job_profile": job_profile,
        }

    async def generate_plan(self, interview_id: UUID, num_questions: int = 10) -> dict[str, Any]:
        """Generate personalized interview plan."""
        interview = await self._repo.get_by_id(interview_id)
        if interview is None:
            raise ValueError("Interview not found")

        # Block plan generation if candidate was rejected (below minimum match)
        current_status = InterviewStatus(interview.get("status", "draft"))
        if current_status == InterviewStatus.FAILED:
            raise ValueError("Cannot generate plan: candidate was rejected due to insufficient match score.")

        # Check minimum match threshold even if status wasn't set to FAILED yet
        plan_data = interview.get("interview_plan") or {}
        configuration = plan_data.get("_configuration", {})
        minimum_match = configuration.get("minimum_match_percentage")
        skill_gap_data = interview.get("skill_gap_data") or {}
        overall_match = skill_gap_data.get("overall_match_score")

        if minimum_match is not None and overall_match is not None and overall_match < minimum_match:
            await self._repo.update(interview_id, {"status": InterviewStatus.FAILED})
            raise ValueError(
                f"Cannot generate plan: candidate match score ({overall_match}%) "
                f"is below the minimum threshold ({minimum_match}%)."
            )

        # If already ready, return existing plan (idempotent)
        if current_status in (InterviewStatus.READY, InterviewStatus.IN_PROGRESS):
            return {"status": "ready", "interview_plan": interview.get("interview_plan", {})}

        # Validate state transition
        from app.domain.state_machine import InterviewStateMachine
        InterviewStateMachine.transition(current_status, InterviewStatus.PLANNING)

        await self._repo.update(interview_id, {"status": InterviewStatus.PLANNING})

        plan_data = interview.get("interview_plan") or {}
        candidate_profile = plan_data.get("_candidate_profile", {})
        job_profile = plan_data.get("_job_profile", {})
        skill_gap_data = interview.get("skill_gap_data", {})

        # Use stored num_questions if available (set during interview creation)
        stored_num = plan_data.get("_num_questions")
        if stored_num and num_questions == 10:
            num_questions = stored_num

        # Try enhanced planner first (uses question bank + taxonomy)
        interview_plan = None
        try:
            from app.agents.interview_planning.enhanced_planner import EnhancedInterviewPlanner
            from app.application.services.question_bank_service import QuestionBankService
            from app.infrastructure.database.session import async_session_factory

            # Get interview configuration if available
            configuration = plan_data.get("_configuration", {})

            async with async_session_factory() as session:
                qb_service = QuestionBankService(session, self._vector)
                enhanced_planner = EnhancedInterviewPlanner(
                    llm_provider=self._llm,
                    observability=self._obs,
                    vector_store=self._vector,
                    question_bank_service=qb_service,
                )
                interview_plan = await enhanced_planner.generate_enhanced_plan(
                    candidate_profile=candidate_profile,
                    job_profile=job_profile,
                    skill_gap_data=skill_gap_data,
                    configuration=configuration,
                    num_questions=num_questions,
                )
                await session.commit()
        except Exception as e:
            logger.warning("enhanced_planner_failed_falling_back", error=str(e))
            interview_plan = None

        # Fallback to base planner
        if not interview_plan:
            from app.agents.interview_planning.agent import InterviewPlanningAgent

            agent = InterviewPlanningAgent(self._llm, self._obs)
            interview_plan = await agent.generate_plan(
                candidate_profile=candidate_profile,
                job_profile=job_profile,
                skill_gap_data=skill_gap_data,
                num_questions=num_questions,
            )

        # Preserve internal data and add plan
        interview_plan["_candidate_profile"] = candidate_profile
        interview_plan["_job_profile"] = job_profile

        # Inject question templates (mandatory questions from templates table)
        try:
            from sqlalchemy import text as sql_text
            from app.infrastructure.database.session import async_session_factory as _sf

            position_title = job_profile.get("title", "")
            async with _sf() as tmpl_session:
                result = await tmpl_session.execute(
                    sql_text("""
                        SELECT id, question_text, category, difficulty, intent
                        FROM question_templates
                        WHERE active = true
                        AND (scope = 'global' OR (scope = 'position' AND position_title = :position_title))
                        ORDER BY category, created_at
                    """),
                    {"position_title": position_title},
                )
                template_rows = result.mappings().all()

            if template_rows:
                template_questions = []
                existing_questions = interview_plan.get("questions", [])
                for i, tmpl in enumerate(template_rows):
                    template_questions.append({
                        "question_id": f"tmpl_{i+1}",
                        "category": tmpl["category"],
                        "skill": tmpl["category"],
                        "difficulty": tmpl["difficulty"],
                        "question": tmpl["question_text"],
                        "intent": tmpl["intent"] or f"Mandatory {tmpl['category']} template question",
                        "expected_evidence": [],
                        "follow_up_strategy": "Ask one brief follow-up if answer is shallow, then move on.",
                        "source": "mandatory",
                    })
                # Prepend template questions before generated ones
                interview_plan["questions"] = template_questions + existing_questions
                interview_plan["total_questions"] = len(interview_plan["questions"])
                logger.info("templates_injected", count=len(template_questions), position=position_title)
        except Exception as e:
            logger.warning("template_injection_failed", error=str(e))

        await self._repo.update(interview_id, {
            "interview_plan": interview_plan,
            "status": InterviewStatus.READY,
        })

        # Save questions to DB
        questions = interview_plan.get("questions", [])
        if questions:
            await self._repo.save_questions(interview_id, questions)

        return {"status": "ready", "interview_plan": interview_plan}

    async def start_interview(self, interview_id: UUID) -> dict[str, Any]:
        """Start the interview session."""
        interview = await self._repo.get_by_id(interview_id)
        if interview is None:
            raise ValueError("Interview not found")

        # Block if candidate was rejected
        current_status = InterviewStatus(interview.get("status", "draft"))
        if current_status == InterviewStatus.FAILED:
            raise ValueError("Cannot start interview: candidate was rejected due to insufficient match score.")

        # Check minimum match threshold
        plan_data = interview.get("interview_plan") or {}
        configuration = plan_data.get("_configuration", {})
        minimum_match = configuration.get("minimum_match_percentage")
        skill_gap_data = interview.get("skill_gap_data") or {}
        overall_match = skill_gap_data.get("overall_match_score")

        if minimum_match is not None and overall_match is not None and overall_match < minimum_match:
            await self._repo.update(interview_id, {"status": InterviewStatus.FAILED})
            raise ValueError(
                f"Cannot start interview: candidate match score ({overall_match}%) "
                f"is below the minimum threshold ({minimum_match}%)."
            )

        # If already in progress, return current state (idempotent)
        current_status = InterviewStatus(interview.get("status", "draft"))
        if current_status == InterviewStatus.IN_PROGRESS:
            interview_plan = interview.get("interview_plan", {})
            questions = interview_plan.get("questions", [])
            interview_state = interview.get("interview_state", {})
            current_idx = interview_state.get("current_question_index", 0)
            current_question = questions[current_idx] if current_idx < len(questions) else None
            return {
                "status": "in_progress",
                "question": current_question,
                "progress": current_idx / len(questions) if questions else 0,
                "current_index": current_idx,
                "total_questions": len(questions),
            }

        # Validate state transition
        from app.domain.state_machine import InterviewStateMachine
        InterviewStateMachine.transition(current_status, InterviewStatus.IN_PROGRESS)

        interview_plan = interview.get("interview_plan", {})
        questions = interview_plan.get("questions", [])

        interview_state = {
            "current_question_index": 0,
            "total_questions": len(questions),
            "answers": [],
            "evaluated_skills": [],
            "current_difficulty": "medium",
        }

        await self._repo.update(interview_id, {
            "status": InterviewStatus.IN_PROGRESS,
            "interview_state": interview_state,
        })

        first_question = questions[0] if questions else None
        return {
            "status": "in_progress",
            "question": first_question,
            "progress": 0.0,
            "current_index": 0,
            "total_questions": len(questions),
        }

    async def submit_answer(
        self, interview_id: UUID, question_id: str, answer_text: str, duration_seconds: float
    ) -> dict[str, Any]:
        """Submit and evaluate an answer using the adaptive interview agent."""
        # Save answer
        await self._repo.save_answer(interview_id, {
            "question_id": question_id,
            "answer_text": answer_text,
            "duration_seconds": duration_seconds,
        })

        # Get interview context
        interview = await self._repo.get_by_id(interview_id)
        if interview is None:
            raise ValueError("Interview not found")

        interview_plan = interview.get("interview_plan", {})
        questions = interview_plan.get("questions", [])
        job_profile = interview_plan.get("_job_profile", {})
        interview_state = interview.get("interview_state", {})

        # Find the current question
        current_question = None
        for q in questions:
            if q.get("question_id") == question_id:
                current_question = q
                break

        # Use AdaptiveInterviewAgent for evaluation and decision
        from app.agents.interview.agent import AdaptiveInterviewAgent

        adaptive_agent = AdaptiveInterviewAgent(self._llm, self._obs)
        decision = await adaptive_agent.evaluate_and_decide(
            current_question=current_question or {"question": "Unknown", "question_id": question_id},
            answer_text=answer_text,
            interview_state=interview_state,
            job_profile=job_profile,
            planned_questions=questions,
        )

        # Also run the detailed evaluation for persistence
        from app.agents.evaluation.prompts import ANSWER_EVALUATION_PROMPT

        evaluation = await self._llm.generate_structured(
            prompt=ANSWER_EVALUATION_PROMPT.format(
                question=current_question or {"question": "Unknown"},
                answer=answer_text,
                job_profile=job_profile,
            ),
            response_schema=dict,
        )

        # Save evaluations
        for dim_eval in evaluation.get("evaluations", [evaluation]):
            await self._repo.save_evaluation(interview_id, {
                "question_id": question_id,
                "dimension": dim_eval.get("dimension", "technical_accuracy"),
                "score": dim_eval.get("score", 0),
                "reasoning": dim_eval.get("reasoning", ""),
                "evidence": dim_eval.get("evidence", []),
                "confidence": dim_eval.get("confidence", 0.5),
            })

        # Update interview state
        answers = interview_state.get("answers", [])
        answers.append({"question_id": question_id, "answer_text": answer_text})
        interview_state["answers"] = answers

        # Track evaluated skills
        if current_question:
            skill = current_question.get("skill", "")
            if skill and skill not in interview_state.get("evaluated_skills", []):
                evaluated = interview_state.get("evaluated_skills", [])
                evaluated.append(skill)
                interview_state["evaluated_skills"] = evaluated

        # Apply difficulty adjustment from adaptive decision
        if decision.difficulty_adjustment:
            interview_state["current_difficulty"] = decision.difficulty_adjustment

        # Store the adaptive decision
        interview_state["last_decision"] = {
            "action": decision.action,
            "reasoning": decision.reasoning,
            "custom_question": decision.custom_question,
        }

        # Track follow-up count: reset on move, increment on follow-up
        if decision.action in ("move_to_next_topic", "increase_difficulty", "decrease_difficulty", "end_interview"):
            interview_state["follow_up_count"] = 0
        elif decision.action == "ask_follow_up":
            interview_state["follow_up_count"] = interview_state.get("follow_up_count", 0) + 1

        await self._repo.update(interview_id, {"interview_state": interview_state})

        return {
            "status": "evaluated",
            "evaluation": evaluation,
            "decision": {
                "action": decision.action,
                "reasoning": decision.reasoning,
                "follow_up_question": decision.custom_question,
            },
        }

    async def get_next_question(self, interview_id: UUID) -> dict[str, Any]:
        """Get the next adaptive question based on the last decision."""
        interview = await self._repo.get_by_id(interview_id)
        if interview is None:
            raise ValueError("Interview not found")

        interview_state = interview.get("interview_state", {})
        interview_plan = interview.get("interview_plan", {})
        questions = interview_plan.get("questions", [])

        # Check if the last decision was a follow-up or clarification
        last_decision = interview_state.get("last_decision", {})
        last_action = last_decision.get("action", "move_to_next_topic")
        custom_question = last_decision.get("custom_question")

        # If the adaptive agent decided to ask a follow-up, return that
        if last_action in ("ask_follow_up", "clarify") and custom_question:
            current_idx = interview_state.get("current_question_index", 0)
            # Clear the decision so we don't repeat it
            interview_state["last_decision"] = {}
            await self._repo.update(interview_id, {"interview_state": interview_state})

            return {
                "question": {
                    "question_id": f"followup_{current_idx}",
                    "category": "follow_up",
                    "skill": questions[current_idx].get("skill", "General") if current_idx < len(questions) else "General",
                    "difficulty": interview_state.get("current_difficulty", "medium"),
                    "question": custom_question,
                    "intent": last_decision.get("reasoning", "Follow-up for deeper understanding"),
                },
                "is_complete": False,
                "progress": current_idx / len(questions) if questions else 0,
                "current_index": current_idx,
                "total_questions": len(questions),
                "is_follow_up": True,
            }

        # Otherwise, move to the next planned question
        current_idx = interview_state.get("current_question_index", 0) + 1

        if current_idx >= len(questions):
            return {
                "question": None,
                "is_complete": True,
                "progress": 1.0,
                "current_index": current_idx,
                "total_questions": len(questions),
            }

        # Update state
        interview_state["current_question_index"] = current_idx
        interview_state["last_decision"] = {}
        await self._repo.update(interview_id, {"interview_state": interview_state})

        return {
            "question": questions[current_idx],
            "is_complete": False,
            "progress": current_idx / len(questions),
            "current_index": current_idx,
            "total_questions": len(questions),
        }

    async def complete_interview(self, interview_id: UUID) -> dict[str, Any]:
        """Complete interview and generate report using the ReportingAgent."""
        await self._repo.update(interview_id, {"status": InterviewStatus.EVALUATING})

        interview = await self._repo.get_by_id(interview_id)
        if interview is None:
            raise ValueError("Interview not found")

        interview_plan = interview.get("interview_plan", {})
        candidate_profile = interview_plan.get("_candidate_profile", {})
        job_profile = interview_plan.get("_job_profile", {})
        interview_state = interview.get("interview_state", {})

        # Build transcript from interview answers
        transcript = []
        questions = interview_plan.get("questions", [])
        answers = interview_state.get("answers", [])
        for answer in answers:
            q_id = answer.get("question_id", "")
            question_text = ""
            for q in questions:
                if q.get("question_id") == q_id:
                    question_text = q.get("question", "")
                    break
            if question_text:
                transcript.append({"role": "interviewer", "text": question_text})
            transcript.append({"role": "candidate", "text": answer.get("answer_text", "")})

        # Run English evaluation and Report generation IN PARALLEL
        import asyncio
        from app.agents.english_evaluation.agent import EnglishCommunicationEvaluator
        from app.agents.reporting.agent import ReportingAgent

        english_evaluator = EnglishCommunicationEvaluator(self._llm, self._obs)
        reporting_agent = ReportingAgent(self._llm, self._obs)

        english_task = english_evaluator.evaluate(transcript, job_profile)
        report_task = reporting_agent.generate_report(
            candidate_profile=candidate_profile,
            job_profile=job_profile,
            skill_gap_data=interview.get("skill_gap_data", {}),
            interview_plan=interview_plan,
            interview_state=interview_state,
        )

        english_result, report = await asyncio.gather(english_task, report_task)

        # Merge English evaluation into the report
        report["english_evaluation"] = english_result.model_dump()
        report["communication_score"] = english_result.overall_score

        await self._repo.save_report(interview_id, report)
        await self._repo.update(interview_id, {"status": InterviewStatus.REPORT_READY})

        return {"status": "report_ready", "report": report}

    async def get_report(self, interview_id: UUID) -> dict[str, Any] | None:
        """Get the final interview report."""
        return await self._repo.get_report(interview_id)
