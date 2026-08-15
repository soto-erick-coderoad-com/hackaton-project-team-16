# How It Works — Technical Deep Dive

This document explains the technical architecture, data flow, and implementation details of the AI Technical Interview Agent platform.

---

## 1. System Architecture

The system follows **Clean Architecture** with clear separation between layers:

```
┌──────────────────────────────────────────────────────────────────┐
│                        API LAYER                                  │
│  HTTP Routes │ WebSocket │ Auth Middleware │ DTOs                 │
├──────────────────────────────────────────────────────────────────┤
│                    APPLICATION LAYER                              │
│  InterviewService │ Interfaces (Ports) │ Use Cases               │
├──────────────────────────────────────────────────────────────────┤
│                      AGENT LAYER                                  │
│  CandidateAnalysis │ SkillGap │ InterviewPlanning │ Adaptive     │
│  Evaluation │ EnglishEvaluator │ Reporting                       │
├──────────────────────────────────────────────────────────────────┤
│                     DOMAIN LAYER                                  │
│  Entities │ Enums │ State Machine │ Business Rules               │
├──────────────────────────────────────────────────────────────────┤
│                  INFRASTRUCTURE LAYER                             │
│  Gemini │ Deepgram │ ElevenLabs │ Greenhouse │ PostgreSQL        │
│  ChromaDB │ Langfuse │ PDF Parser                                │
└──────────────────────────────────────────────────────────────────┘
```

**Key principle:** The domain and application layers never depend on infrastructure. All external services are accessed through abstract interfaces (ports). This allows swapping Deepgram for another STT provider without touching business logic.

---

## 2. Authentication & Authorization

### JWT Token Flow

```
Client                          Backend
  │                               │
  │──── POST /auth/login ────────▶│
  │     {email, password}         │
  │                               │── Verify bcrypt hash
  │                               │── Generate JWT (HS256, 8h expiry)
  │◀──── {access_token, user} ───│
  │                               │
  │──── GET /interviews ─────────▶│
  │     Authorization: Bearer xxx │
  │                               │── Decode JWT
  │                               │── Check user exists + is_active
  │                               │── Verify role permissions
  │◀──── [interviews] ──────────│
```

### Role Enforcement

```python
# Every protected endpoint uses typed dependencies:
RequireAdmin = Annotated[CurrentUser, Depends(require_role(UserRole.ADMIN))]
RequireRecruiter = Annotated[CurrentUser, Depends(require_role(UserRole.ADMIN, UserRole.RECRUITER))]
RequireCandidate = Annotated[CurrentUser, Depends(require_role(UserRole.INTERVIEWED))]
```

### Candidate Ownership Validation

Every candidate endpoint verifies `interview.user_id == current_user.id`:

```python
async def _verify_candidate_ownership(interview_id, current_user, service):
    interview = await service.get_interview(interview_id)
    if str(current_user.id) != str(interview.get("user_id")):
        raise HTTPException(403, "You do not have access to this interview")
```

---

## 3. Interview State Machine

Interviews follow explicit state transitions. Invalid transitions are rejected:

```
DRAFT
  │
  ▼ (Recruiter provides JD)
JOB_ANALYZED
  │
  ▼ (Recruiter assigns candidate)
CANDIDATE_ASSIGNED
  │
  ▼ (Candidate uploads CV)
DOCUMENTS_UPLOADED
  │
  ▼ (AI analyzes CV vs JD)
ANALYZING ──▶ ANALYSIS_READY
                    │
                    ▼ (AI generates questions)
               PLANNING ──▶ READY
                              │
                              ▼ (Candidate starts)
                         IN_PROGRESS
                              │
                              ▼ (Interview ends)
                         COMPLETED
                              │
                              ▼ (AI evaluates)
                         EVALUATING ──▶ REPORT_READY
```

Implementation:

```python
VALID_TRANSITIONS = {
    InterviewStatus.DRAFT: [JOB_ANALYZED, DOCUMENTS_UPLOADED, FAILED],
    InterviewStatus.JOB_ANALYZED: [CANDIDATE_ASSIGNED, DOCUMENTS_UPLOADED, FAILED],
    # ... explicit map of all allowed transitions
}

class InterviewStateMachine:
    @staticmethod
    def transition(current, target):
        if target not in VALID_TRANSITIONS.get(current, []):
            raise ValueError(f"Invalid: {current} → {target}")
```

---

## 4. Greenhouse Job Description Ingestion

```
Recruiter pastes URL
        │
        ▼
GreenhouseJobDescriptionProvider
        │
        ├── Validate URL pattern (regex)
        ├── HTTP GET with user-agent
        ├── Parse HTML with BeautifulSoup + lxml
        ├── Extract title (h1, .app-title, <title>)
        ├── Extract sections by heading keywords:
        │     "responsibilities" → responsibilities[]
        │     "requirements" / "must have" → required_skills[]
        │     "preferred" / "nice to have" → preferred_skills[]
        ├── Extract full text content
        ├── Infer seniority from title
        │
        ▼
Normalized Job Description {title, raw_text, responsibilities, skills, seniority, ...}
        │
        ▼
CandidateAnalysisAgent.analyze_job_description(raw_text)
        │
        ▼
Structured Job Profile (via Gemini structured output)
        │
        ▼
Stored in interview_plan._job_profile + ChromaDB for RAG
```

Error handling covers: invalid URL, 404 (job removed), 403 (private), timeouts, empty content.

---

## 5. Skill Gap Analysis Pipeline

```
Job Profile                    Candidate Profile
{required_skills,              {skills, experience,
 preferred_skills,              projects, technologies}
 competencies}                         │
        │                              │
        └──────────┬───────────────────┘
                   │
                   ▼
          SkillGapAgent (Gemini)
                   │
                   ▼
    ┌──────────────────────────────────┐
    │  For each relevant skill:        │
    │                                  │
    │  STRONG_MATCH  — Clear evidence  │
    │  MATCH         — Adequate        │
    │  PARTIAL_MATCH — Some evidence   │
    │  NEEDS_VALIDATION — Mentioned    │
    │                     but unproven │
    │  MISSING       — Not in CV       │
    └──────────────────────────────────┘
                   │
                   ▼
    priority_validation_areas = [
      skills where classification == NEEDS_VALIDATION
      + required skills with PARTIAL_MATCH
    ]
```

The `NEEDS_VALIDATION` classification is the core differentiator. If a CV says "Worked with Kubernetes" but provides no depth, the system flags it and generates specific probing questions.

---

## 6. Interview Question Generation

The `InterviewPlanningAgent` generates N questions (configurable, default 10) using:

**Inputs:**
- Candidate profile (skills, experience, projects)
- Job requirements (must-haves, nice-to-haves, seniority)
- Skill gap analysis (what needs validation)
- Configured question count

**Question structure:**
```json
{
  "question_id": "q3",
  "category": "skill_gap_validation",
  "skill": "Kubernetes",
  "difficulty": "medium",
  "question": "Your CV mentions working with Kubernetes. Can you walk me through...",
  "intent": "Validate depth of Kubernetes knowledge",
  "expected_evidence": ["Container orchestration concepts", "Deployment strategies", ...],
  "follow_up_strategy": "If shallow, ask about specific kubectl commands..."
}
```

**Question distribution priority:**
1. Introduction (1 question)
2. NEEDS_VALIDATION skills (highest priority, most questions)
3. Technical fundamentals for matched skills
4. Problem solving scenarios
5. Experience validation (CV claim probing)
6. Closing (1 question)

---

## 7. Real-Time Voice Architecture

### WebSocket Protocol

```
Client (Browser)                    Backend (FastAPI WebSocket)
     │                                        │
     │── ws://host/api/v1/ws/voice/{id} ────▶│
     │                                        │── Accept connection
     │── {"type":"auth","token":"jwt"} ─────▶│── Verify JWT + ownership
     │                                        │
     │◀── {"type":"session_start",           │── Fetch interview
     │      "question":"...",                 │── Start interview if needed
     │      "total_questions": 3} ───────────│
     │                                        │
     │◀── {"type":"audio","data":"base64"} ──│── ElevenLabs TTS synthesize
     │     (AI speaks the question)           │
     │                                        │
     │── {"type":"audio","data":"base64"} ──▶│── Buffer audio chunks
     │── {"type":"audio","data":"base64"} ──▶│
     │── {"type":"end_speech"} ─────────────▶│── Deepgram STT transcribe
     │                                        │
     │◀── {"type":"transcript",              │
     │      "text":"...", "role":"candidate"}─│
     │                                        │── AdaptiveInterviewAgent
     │                                        │   evaluate + decide next
     │                                        │
     │◀── {"type":"response",                │
     │      "text":"follow-up question"} ────│
     │                                        │
     │◀── {"type":"audio","data":"base64"} ──│── ElevenLabs TTS
     │     (AI speaks follow-up)              │
     │                                        │
     │◀── {"type":"listening"} ──────────────│── Ready for next answer
     │                                        │
     │    ... loop until complete ...         │
     │                                        │
     │◀── {"type":"interview_complete"} ─────│
```

### Audio Flow

```
Candidate Microphone
    │
    ▼ (MediaRecorder API, audio/webm;codecs=opus)
Browser captures chunks (1s intervals)
    │
    ▼ (User clicks stop)
Blob assembled → ArrayBuffer → Base64
    │
    ▼ (WebSocket message)
Backend receives base64 audio
    │
    ▼ (Deepgram REST API)
POST https://api.deepgram.com/v1/listen
  Content-Type: audio/webm
  Model: nova-2
  Language: en
    │
    ▼
Transcript text
    │
    ▼ (Gemini + AdaptiveInterviewAgent)
Evaluate answer + Decide next action
    │
    ▼
Response text (follow-up or next question)
    │
    ▼ (ElevenLabs REST API)
POST https://api.elevenlabs.io/v1/text-to-speech/{voice_id}
  Model: eleven_multilingual_v2
  Voice: Daniel (Steady Broadcaster)
    │
    ▼
MP3 audio bytes → Base64
    │
    ▼ (WebSocket message)
Browser receives → Audio element plays
    │
    ▼ (onended callback)
Auto-start recording for next answer
```

---

## 8. Adaptive Interview Agent

The `AdaptiveInterviewAgent` is the core intelligence. After each answer, it decides:

| Action | When |
|--------|------|
| `ASK_FOLLOW_UP` | Answer was interesting but needs deeper probing |
| `MOVE_TO_NEXT_TOPIC` | Answer was adequate, move on |
| `VALIDATE_SKILL` | Need to verify a specific claim |
| `INCREASE_DIFFICULTY` | Candidate is strong, challenge further |
| `DECREASE_DIFFICULTY` | Candidate is struggling |
| `CLARIFY` | Answer was unclear |
| `END_INTERVIEW` | Coverage is sufficient |

**Decision inputs:**
- Current question + expected evidence
- Candidate's answer text
- Full interview state (previous answers, evaluated skills)
- Job requirements
- Remaining planned questions
- Skill validation status

This means the interview is NOT a fixed list — it's a dynamic conversation guided by AI judgment.

---

## 9. Evaluation Pipeline

After interview completion, three evaluation stages run:

### Stage 1: Technical Evaluation (per-answer)

Each answer is evaluated across dimensions:
- Technical accuracy (0-100)
- Depth of knowledge (0-100)
- Problem solving (0-100)
- Communication (0-100)
- Relevance (0-100)
- Experience validation (0-100)

### Stage 2: English Communication Evaluation

Dedicated `EnglishCommunicationEvaluator` analyzes the full transcript:

| Dimension | Weight | What It Measures |
|-----------|--------|-----------------|
| Clarity | 25% | Can they express complex ideas clearly? |
| Technical Vocabulary | 25% | Appropriate use of technical terms? |
| Comprehension | 25% | Do they understand what's being asked? |
| Fluency | 15% | Natural flow, appropriate elaboration? |
| Grammar | 10% | Only grammar that affects understanding |

**Explicitly NOT evaluated:** accent, pronunciation, native language influence, cultural speech patterns.

### Stage 3: Report Generation

The `ReportingAgent` aggregates all evidence into a structured report:

```json
{
  "candidate_name": "Erick Soto",
  "position": "Lead QA Automation Engineer",
  "overall_match_score": 82,
  "technical_score": 85,
  "problem_solving_score": 78,
  "communication_score": 86,
  "skill_evaluations": [
    {"skill": "Playwright", "score": 92, "demonstrated": true, "evidence": [...]},
    {"skill": "Kubernetes", "score": 55, "demonstrated": false, "evidence": [...]}
  ],
  "strengths": ["Strong automation architecture knowledge", ...],
  "knowledge_gaps": ["Limited Kubernetes production experience", ...],
  "recommendation": "match",
  "disclaimer": "AI-generated assessment for decision support..."
}
```

---

## 10. Provider Abstraction Pattern

Every external service is accessed through an interface:

```python
class SpeechToTextProvider(ABC):
    @abstractmethod
    async def transcribe(self, audio_data: bytes, mime_type: str) -> str: ...

    @abstractmethod
    async def create_streaming_session(self, config: dict) -> Any: ...
```

Implementations:
- `DeepgramSpeechToTextProvider` — Real Deepgram API
- `MockSpeechToTextProvider` — Returns simulated transcripts for development

The `deps.py` file selects the implementation based on configuration:

```python
def get_stt_provider(settings):
    if settings.stt_provider == "deepgram" and settings.has_deepgram:
        return DeepgramSpeechToTextProvider(settings)
    else:
        return MockSpeechToTextProvider()
```

This pattern applies to: LLM, STT, TTS, Voice Session, Job Description, Vector Store, Observability, Document Parser.

---

## 11. Candidate Security Model

### What candidates CAN access:
- Their own interview only (ownership check on every request)
- Job description (safe read-only subset — no internal metadata)
- Current question only (one at a time)
- Their own transcript

### What candidates CANNOT access:
- Future questions
- Interview plan
- Evaluation criteria / expected evidence
- Skill priorities
- Internal AI reasoning
- Scores during interview
- Recruiter report
- Other candidates' interviews
- Follow-up strategies

### Implementation:

```python
# Candidate endpoint returns ONLY safe fields:
return {
    "question_id": q.get("question_id"),
    "question": q.get("question"),
    "category": q.get("category"),
    # NO: intent, expected_evidence, follow_up_strategy, skill priority
}
```

---

## 12. Database Schema

Key tables:

| Table | Purpose |
|-------|---------|
| `users` | Auth (email, bcrypt hash, role, is_active) |
| `interviews` | Core entity (status, JSON blobs for plan/state/gaps) |
| `interview_questions` | Generated questions with metadata |
| `interview_answers` | Candidate responses with timestamps |
| `evaluations` | Per-answer dimension scores |
| `interview_reports` | Final structured assessments |

The `interviews` table uses JSON columns for flexible schema:
- `interview_plan` — Contains `_job_profile`, `_candidate_profile`, `questions[]`, `_num_questions`
- `interview_state` — Current question index, answers, evaluated skills, difficulty
- `skill_gap_data` — Full skill classification results

---

## 13. Observability (Langfuse)

Every AI operation is traced:

```
Interview Trace
├── Job Analysis (generation)
├── Candidate Analysis (generation)
├── Skill Gap Analysis (generation)
├── Interview Planning (generation)
├── Question 1
│   ├── Deepgram STT (span)
│   ├── Answer Evaluation (generation)
│   └── Adaptive Decision (generation)
├── Question 2
│   ├── Deepgram STT (span)
│   ├── Answer Evaluation (generation)
│   └── Adaptive Decision (generation)
├── English Evaluation (generation)
└── Report Generation (generation)
```

Each generation logs: model, input tokens, output tokens, latency, prompt version.

---

## 14. Error Handling Strategy

| Failure | Handling |
|---------|----------|
| Gemini 503 | Retry once after 2s, then ask candidate to repeat |
| Deepgram failure | Return error message, keep WebSocket alive |
| ElevenLabs failure | Skip audio, send text-only response |
| WebSocket disconnect | Log, allow reconnection |
| Invalid state transition | Return clear error with allowed transitions |
| File upload invalid | Validate MIME, magic bytes, size before processing |
| Greenhouse URL invalid | User-friendly error messages per failure type |

No internal stack traces are ever exposed to users.

---

## 15. Development Without API Keys

The system runs fully without any external API keys using mock providers:

- `MockLLMProvider` — Returns structured mock responses
- `MockSpeechToTextProvider` — Simulates transcription based on audio length
- `MockTextToSpeechProvider` — Returns silent WAV audio
- `MockJobDescriptionProvider` — Returns a sample QA Engineer JD

Business logic is identical in mock mode — only the external call is simulated.

---

## 16. Testing Strategy

109 tests covering:

- Agent guardrails (score clamping, discriminatory question filtering)
- Interview planning (unique IDs, duration bounds, question count)
- Adaptive interview decisions (difficulty adjustments, action selection)
- Infrastructure resilience (ChromaDB sanitization, graceful failures)
- Document parsing (PDF validation, magic bytes)
- Service orchestration (state transitions, create/analyze/plan/complete flow)

Run: `cd backend && ./venv/bin/python -m pytest tests/ -q`
