"""WebSocket-based real-time voice interview endpoint.

Architecture:
    Candidate microphone
        → Frontend captures audio chunks
        → WebSocket sends audio to backend
        → Deepgram STT transcribes
        → Adaptive Interview Agent evaluates + decides next question
        → ElevenLabs TTS synthesizes response
        → WebSocket sends audio back to frontend
        → Candidate hears AI interviewer

This is the core real-time voice interview flow.
"""

from __future__ import annotations

import asyncio
import base64
import json
import time
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect, status

from app.api.deps import (
    get_interview_repository,
    get_llm_provider,
    get_observability_provider,
    get_stt_provider,
    get_tts_provider,
    get_vector_store,
)
from app.application.interfaces import (
    InterviewRepository,
    LLMProvider,
    ObservabilityProvider,
    SpeechToTextProvider,
    TextToSpeechProvider,
    VectorStore,
)
from app.core.auth import decode_access_token
from app.core.config import get_settings
from app.core.logging import get_logger
from app.domain.enums import InterviewStatus, UserRole

logger = get_logger(__name__)

router = APIRouter(tags=["voice-ws"])


class VoiceInterviewSession:
    """Manages the state of a real-time voice interview WebSocket session.

    Responsibilities:
    - Authenticate the candidate
    - Verify interview ownership
    - Process audio through Deepgram STT
    - Run the Adaptive Interview Agent
    - Generate TTS audio via ElevenLabs
    - Stream responses back to the client
    """

    def __init__(
        self,
        websocket: WebSocket,
        interview_id: UUID,
        stt: SpeechToTextProvider,
        tts: TextToSpeechProvider,
        llm: LLMProvider,
        repo: InterviewRepository,
        observability: ObservabilityProvider,
    ):
        self.ws = websocket
        self.interview_id = interview_id
        self.stt = stt
        self.tts = tts
        self.llm = llm
        self.repo = repo
        self.obs = observability
        self.is_active = False
        self.audio_buffer = bytearray()
        self.last_audio_time = 0.0
        self.silence_threshold = 2.0  # seconds of silence before processing

    async def authenticate(self, token: str) -> dict[str, Any] | None:
        """Validate JWT token and return user info."""
        try:
            payload = decode_access_token(token)
            return payload
        except Exception:
            return None

    async def verify_ownership(self, user_id: str) -> bool:
        """Verify the candidate owns this interview."""
        interview = await self.repo.get_by_id(self.interview_id)
        if interview is None:
            return False
        return str(interview.get("user_id")) == user_id

    async def send_message(self, msg_type: str, data: dict[str, Any]) -> None:
        """Send a JSON message to the client."""
        await self.ws.send_json({"type": msg_type, **data})

    async def send_audio(self, audio_bytes: bytes) -> None:
        """Send audio data to the client as base64."""
        audio_b64 = base64.b64encode(audio_bytes).decode("utf-8")
        await self.ws.send_json({
            "type": "audio",
            "data": audio_b64,
            "format": "audio/mpeg",
        })

    async def process_candidate_audio(self) -> str | None:
        """Process accumulated audio buffer through Deepgram STT."""
        if not self.audio_buffer:
            return None

        audio_data = bytes(self.audio_buffer)
        self.audio_buffer.clear()

        if len(audio_data) < 500:  # Too short to be meaningful speech
            return None

        try:
            transcript = await self.stt.transcribe(audio_data, "audio/webm;codecs=opus")
            return transcript if transcript.strip() else None
        except Exception as e:
            logger.error("stt_error", error=str(e))
            await self.send_message("error", {"message": "Transcription failed"})
            return None

    async def generate_response(self, transcript: str, interview: dict) -> dict[str, Any]:
        """Run the Adaptive Interview Agent to evaluate and decide next action."""
        from app.agents.interview.agent import AdaptiveInterviewAgent

        interview_plan = interview.get("interview_plan") or {}
        interview_state = interview.get("interview_state") or {}
        job_profile = interview_plan.get("_job_profile", {})
        questions = interview_plan.get("questions", [])

        current_idx = interview_state.get("current_question_index", 0)
        current_question = questions[current_idx] if current_idx < len(questions) else None

        if not current_question:
            return {
                "text": "Thank you for completing the interview. We appreciate your time.",
                "is_complete": True,
                "action": "end_interview",
            }

        agent = AdaptiveInterviewAgent(self.llm, self.obs)
        decision = await agent.evaluate_and_decide(
            current_question=current_question,
            answer_text=transcript,
            interview_state=interview_state,
            job_profile=job_profile,
            planned_questions=questions,
        )

        # Get response text — either a follow-up or the next question
        response_text = ""
        is_complete = False

        # Handle action as either enum or plain string
        action_value = decision.action.value if hasattr(decision.action, 'value') else str(decision.action)

        if action_value == "end_interview":
            response_text = "Thank you for your detailed answers. That concludes our interview. We appreciate your time."
            is_complete = True
        elif decision.custom_question:
            # Strip any leading commentary/validation the LLM may have added
            response_text = self._strip_commentary(decision.custom_question)
        elif action_value in ("move_to_next_topic", "increase_difficulty", "decrease_difficulty"):
            next_idx = current_idx + 1
            if next_idx < len(questions):
                response_text = questions[next_idx].get("question", "")
            else:
                response_text = "That covers all the areas I wanted to discuss. Thank you for your time."
                is_complete = True
        else:
            response_text = self._strip_commentary(decision.custom_question) if decision.custom_question else "Could you elaborate on that?"

        return {
            "text": response_text,
            "is_complete": is_complete,
            "action": action_value,
            "decision": decision,
        }

    @staticmethod
    def _strip_commentary(text: str) -> str:
        """Remove any leading validation/commentary before the actual question.

        The LLM sometimes prepends things like "That's a good example." or
        "Interesting approach." before the follow-up question. Strip those.
        """
        import re

        # Common commentary patterns the LLM adds before questions
        commentary_patterns = [
            r"^(That's|That is)\s+(a\s+)?(good|great|excellent|interesting|solid|nice|fair|decent)[\w\s,]*\.\s*",
            r"^(Good|Great|Excellent|Interesting|Nice|Solid)\s+(answer|point|example|response|explanation)[\w\s,]*\.\s*",
            r"^(I see|I understand|Understood|Got it|Okay|OK|Alright|Right)[\w\s,]*\.\s*",
            r"^(Thank you|Thanks)\s+(for\s+)?(that|sharing|explaining)[\w\s,]*\.\s*",
            r"^Let me\s+(dig|dive|go)\s+deeper[:\.\s]*",
        ]

        result = text
        for pattern in commentary_patterns:
            result = re.sub(pattern, "", result, flags=re.IGNORECASE)

        return result.strip() or text

    async def save_answer_and_advance(self, transcript: str, response: dict) -> None:
        """Persist the answer and update interview state."""
        interview = await self.repo.get_by_id(self.interview_id)
        if interview is None:
            return

        interview_state = interview.get("interview_state") or {}
        interview_plan = interview.get("interview_plan") or {}
        questions = interview_plan.get("questions", [])
        current_idx = interview_state.get("current_question_index", 0)

        current_question = questions[current_idx] if current_idx < len(questions) else None
        question_id = current_question.get("question_id", f"q_{current_idx}") if current_question else "unknown"

        # Save answer
        await self.repo.save_answer(self.interview_id, {
            "question_id": question_id,
            "answer_text": transcript,
            "duration_seconds": 0.0,
        })

        # Advance state if moving to next question
        action = response.get("action", "")
        if action in ("move_to_next_topic", "increase_difficulty", "decrease_difficulty", "end_interview"):
            interview_state["current_question_index"] = current_idx + 1
            interview_state["follow_up_count"] = 0  # Reset follow-up counter for new question
            answers = interview_state.get("answers", [])
            answers.append({"question_id": question_id, "answer_text": transcript})
            interview_state["answers"] = answers
        elif action == "ask_follow_up":
            # Increment follow-up counter for current question
            interview_state["follow_up_count"] = interview_state.get("follow_up_count", 0) + 1

        # Update status if complete
        if response.get("is_complete"):
            await self.repo.update(self.interview_id, {
                "interview_state": interview_state,
                "status": InterviewStatus.COMPLETED,
            })
        else:
            await self.repo.update(self.interview_id, {
                "interview_state": interview_state,
            })


@router.websocket("/ws/voice/{interview_id}")
async def voice_interview_websocket(
    websocket: WebSocket,
    interview_id: UUID,
):
    """WebSocket endpoint for real-time voice interview.

    Protocol:
    1. Client connects and sends: {"type": "auth", "token": "<jwt>"}
    2. Server responds: {"type": "session_start", "question": "..."}
    3. Client sends audio: {"type": "audio", "data": "<base64 audio>"}
    4. Client signals end of speech: {"type": "end_speech"}
    5. Server responds with: {"type": "transcript", "text": "..."} then {"type": "audio", "data": "..."}
    6. Loop until interview complete
    7. Server sends: {"type": "interview_complete"}
    """
    await websocket.accept()

    settings = get_settings()

    # Initialize providers
    from app.api.deps import get_stt_provider, get_tts_provider, get_llm_provider, get_observability_provider
    stt = get_stt_provider(settings)
    tts = get_tts_provider(settings)
    llm = get_llm_provider(settings)
    obs = get_observability_provider(settings)

    # Get repository (we need a DB session for this)
    from app.infrastructure.database.session import async_session_factory
    from app.infrastructure.repositories.interview_repository import SQLAlchemyInterviewRepository

    async with async_session_factory() as db_session:
        repo = SQLAlchemyInterviewRepository(db_session)

        session = VoiceInterviewSession(
            websocket=websocket,
            interview_id=interview_id,
            stt=stt,
            tts=tts,
            llm=llm,
            repo=repo,
            observability=obs,
        )

        try:
            # Step 1: Wait for authentication message
            auth_msg = await asyncio.wait_for(websocket.receive_json(), timeout=10.0)

            if auth_msg.get("type") != "auth" or not auth_msg.get("token"):
                await session.send_message("error", {"message": "Authentication required"})
                await websocket.close(code=4001)
                return

            user = await session.authenticate(auth_msg["token"])
            if user is None:
                await session.send_message("error", {"message": "Invalid token"})
                await websocket.close(code=4001)
                return

            # Verify candidate role and ownership
            if user.get("role") != UserRole.INTERVIEWED.value:
                await session.send_message("error", {"message": "Only candidates can use voice interviews"})
                await websocket.close(code=4003)
                return

            if not await session.verify_ownership(user["sub"]):
                await session.send_message("error", {"message": "Access denied to this interview"})
                await websocket.close(code=4003)
                return

            # Step 2: Get interview and send first question
            interview = await repo.get_by_id(interview_id)
            if interview is None:
                await session.send_message("error", {"message": "Interview not found"})
                await websocket.close(code=4004)
                return

            interview_status = interview.get("status")
            if interview_status not in (InterviewStatus.READY.value, InterviewStatus.IN_PROGRESS.value, "ready", "in_progress"):
                await session.send_message("error", {"message": f"Interview is not ready for voice session. Current status: {interview_status}. The interview needs CV upload, analysis, and plan generation first."})
                await websocket.close(code=4005)
                return

            # Start the interview if not already in progress
            if interview_status in (InterviewStatus.READY.value, "ready"):
                from app.application.services.interview_service import InterviewService
                from app.infrastructure.document.pdf_parser import PDFDocumentParser
                from app.infrastructure.vector_store.chroma_provider import ChromaVectorStore

                service = InterviewService(
                    repository=repo,
                    llm_provider=llm,
                    document_parser=PDFDocumentParser(),
                    observability=obs,
                    vector_store=ChromaVectorStore(settings),
                )
                await service.start_interview(interview_id)
                interview = await repo.get_by_id(interview_id)

            # Get current question
            interview_plan = interview.get("interview_plan") or {}
            interview_state = interview.get("interview_state") or {}
            questions = interview_plan.get("questions", [])
            current_idx = interview_state.get("current_question_index", 0)

            # Get voice preference from interview configuration
            voice_id = None
            try:
                config = interview_plan.get("_configuration", {})
                voice_gender = config.get("voice_gender", "")
                if voice_gender and hasattr(tts, "get_voice_id_for_gender"):
                    voice_id = tts.get_voice_id_for_gender(voice_gender)
            except Exception:
                pass

            if current_idx >= len(questions):
                await session.send_message("interview_complete", {"message": "Interview already completed"})
                await websocket.close()
                return

            first_question = questions[current_idx].get("question", "")
            session.is_active = True

            # Send welcome + first question
            welcome_text = f"Hello! Thank you for joining. Let's begin the interview. {first_question}"
            await session.send_message("session_start", {
                "question": first_question,
                "progress": current_idx / len(questions),
                "total_questions": len(questions),
            })

            # Synthesize and send the first question as audio
            try:
                audio = await tts.synthesize(welcome_text, voice_id)
                if audio:
                    await session.send_audio(audio)
            except Exception as e:
                logger.warning("tts_first_question_failed", error=str(e))

            await session.send_message("listening", {"message": "Your turn to speak"})

            # Step 3: Main interaction loop
            while session.is_active:
                try:
                    msg = await asyncio.wait_for(websocket.receive_json(), timeout=120.0)
                except asyncio.TimeoutError:
                    await session.send_message("timeout", {"message": "Session timed out due to inactivity"})
                    break

                msg_type = msg.get("type", "")

                if msg_type == "audio":
                    # Accumulate audio data
                    audio_b64 = msg.get("data", "")
                    if audio_b64:
                        audio_bytes = base64.b64decode(audio_b64)
                        session.audio_buffer.extend(audio_bytes)
                        session.last_audio_time = time.time()

                elif msg_type == "end_speech":
                    # Candidate finished speaking — process the audio
                    await session.send_message("processing", {"message": "Processing your answer..."})

                    # Transcribe
                    transcript = await session.process_candidate_audio()

                    if not transcript:
                        await session.send_message("listening", {"message": "I didn't catch that. Could you repeat?"})
                        continue

                    # Send transcript back for display
                    await session.send_message("transcript", {"text": transcript, "role": "candidate"})

                    # Refresh interview state
                    interview = await repo.get_by_id(interview_id)

                    # Generate AI response (with retry on transient failures)
                    try:
                        response = await session.generate_response(transcript, interview)
                    except Exception as e:
                        logger.warning("ai_response_failed_retrying", error=str(e))
                        # Retry once after a short delay
                        try:
                            await asyncio.sleep(2)
                            interview = await repo.get_by_id(interview_id)
                            response = await session.generate_response(transcript, interview)
                        except Exception as e2:
                            logger.error("ai_response_failed", error=str(e2))
                            await session.send_message("error", {
                                "message": "I'm having trouble processing. Let me try that again — could you repeat your answer?"
                            })
                            await session.send_message("listening", {"message": "Your turn to speak"})
                            continue

                    response_text = response["text"]

                    # Save answer and advance state
                    await session.save_answer_and_advance(transcript, response)
                    await db_session.commit()

                    # Send response text
                    await session.send_message("response", {
                        "text": response_text,
                        "is_complete": response.get("is_complete", False),
                        "action": response.get("action", ""),
                    })

                    if response.get("is_complete"):
                        # Synthesize final message
                        try:
                            audio = await tts.synthesize(response_text, voice_id)
                            if audio:
                                await session.send_audio(audio)
                        except Exception:
                            pass

                        await session.send_message("interview_complete", {
                            "message": "Interview completed. Thank you!",
                        })
                        session.is_active = False

                        # Auto-trigger report generation in background
                        try:
                            from app.application.services.interview_service import InterviewService
                            from app.infrastructure.document.pdf_parser import PDFDocumentParser
                            from app.infrastructure.vector_store.chroma_provider import ChromaVectorStore

                            service = InterviewService(repo, llm, PDFDocumentParser(), obs, ChromaVectorStore(settings))
                            await service.complete_interview(interview_id)
                            await db_session.commit()
                        except Exception as e:
                            logger.warning("auto_report_generation_failed", error=str(e))
                            await repo.update(interview_id, {"status": InterviewStatus.COMPLETED})
                            await db_session.commit()
                    else:
                        # Synthesize response audio
                        try:
                            audio = await tts.synthesize(response_text, voice_id)
                            if audio:
                                await session.send_audio(audio)
                        except Exception as e:
                            logger.warning("tts_response_failed", error=str(e))

                        # Get updated progress
                        updated_interview = await repo.get_by_id(interview_id)
                        updated_state = updated_interview.get("interview_state") or {} if updated_interview else {}
                        new_idx = updated_state.get("current_question_index", current_idx)

                        await session.send_message("listening", {
                            "message": "Your turn to speak",
                            "progress": new_idx / len(questions) if questions else 0,
                            "current_index": new_idx,
                        })

                elif msg_type == "end_interview":
                    # Candidate manually ends the interview
                    await session.send_message("interview_complete", {
                        "message": "Interview ended. Generating your evaluation report...",
                    })
                    # Trigger full report generation
                    try:
                        from app.application.services.interview_service import InterviewService
                        from app.infrastructure.document.pdf_parser import PDFDocumentParser
                        from app.infrastructure.vector_store.chroma_provider import ChromaVectorStore

                        service = InterviewService(repo, llm, PDFDocumentParser(), obs, ChromaVectorStore(settings))
                        await service.complete_interview(interview_id)
                        await db_session.commit()
                    except Exception as e:
                        logger.warning("report_generation_on_end_failed", error=str(e))
                        await repo.update(interview_id, {"status": InterviewStatus.COMPLETED})
                        await db_session.commit()
                    session.is_active = False

                elif msg_type == "ping":
                    await session.send_message("pong", {})

        except WebSocketDisconnect:
            logger.info("voice_ws_disconnected", interview_id=str(interview_id))
        except asyncio.TimeoutError:
            logger.warning("voice_ws_auth_timeout", interview_id=str(interview_id))
        except Exception as e:
            logger.error("voice_ws_error", interview_id=str(interview_id), error=str(e))
            try:
                await session.send_message("error", {"message": "An unexpected error occurred"})
            except Exception:
                pass
        finally:
            try:
                await websocket.close()
            except Exception:
                pass
