# Architecture — AI Technical Interview Agent

## System Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                         FRONTEND (Next.js)                       │
│  ┌──────────┐  ┌──────────────┐  ┌────────────────────────────┐│
│  │  Admin   │  │  Recruiter   │  │       Candidate            ││
│  │Dashboard │  │  Dashboard   │  │  Voice Interview Session   ││
│  └──────────┘  └──────────────┘  └────────────────────────────┘│
└─────────────────────────────────────────────────────────────────┘
          │                │                      │
          │ REST API       │ REST API             │ WebSocket
          ▼                ▼                      ▼
┌─────────────────────────────────────────────────────────────────┐
│                      BACKEND (FastAPI)                           │
│                                                                 │
│  ┌─── API Layer ───────────────────────────────────────────┐   │
│  │ auth.py │ admin.py │ interviews.py │ candidate.py │ ws  │   │
│  └─────────────────────────────────────────────────────────┘   │
│                           │                                     │
│  ┌─── Application Layer ──────────────────────────────────┐    │
│  │ InterviewService  │  Interfaces (ports)                 │    │
│  └─────────────────────────────────────────────────────────┘   │
│                           │                                     │
│  ┌─── Agent Layer ────────────────────────────────────────┐    │
│  │ CandidateAnalysis │ SkillGap │ InterviewPlanning       │    │
│  │ AdaptiveInterview │ Evaluation │ EnglishEvaluator      │    │
│  │ Reporting                                               │    │
│  └─────────────────────────────────────────────────────────┘   │
│                           │                                     │
│  ┌─── Infrastructure Layer ───────────────────────────────┐    │
│  │ Gemini │ Deepgram │ ElevenLabs │ Greenhouse            │    │
│  │ ChromaDB │ Langfuse │ PostgreSQL                        │    │
│  └─────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

## Core Separation

| Layer | Responsibility |
|-------|---------------|
| **Deepgram** | HEARING — Speech-to-Text |
| **ElevenLabs** | SPEAKING — Text-to-Speech |
| **Gemini + Google ADK** | THINKING — AI reasoning |
| **Interview Agents** | INTERVIEW INTELLIGENCE — adaptive logic |
| **Langfuse** | OBSERVABILITY — tracing |
| **Flowise / n8n** | OPTIONAL voice orchestration |

## Three User Roles

| Role | Capabilities |
|------|-------------|
| **Admin** | User management, system stats, view all interviews |
| **Recruiter** | Create interviews, paste Greenhouse URL, assign candidates, view reports |
| **Candidate** | Upload CV, read JD, start voice interview, answer questions |

## Interview Flow

```
Recruiter creates interview
    → Recruiter pastes Greenhouse URL
    → System fetches & analyzes JD
    → Recruiter assigns candidate (by email)
    → Candidate logs in
    → Candidate uploads CV
    → System analyzes CV + JD
    → System identifies NEEDS_VALIDATION areas
    → System generates personalized interview plan
    → Candidate starts real-time voice session
        → Deepgram transcribes candidate speech
        → Adaptive Interview Agent evaluates + decides next question
        → ElevenLabs synthesizes AI response
    → Interview completes
    → Technical Evaluation runs
    → English Communication Evaluation runs
    → Final Report generated
    → Recruiter reviews evidence-based report
```

## Backend Structure

```
backend/
  app/
    api/                    # HTTP/WS layer
      routes/
        auth.py             # Login, register, seed
        admin.py            # User CRUD, stats
        interviews.py       # Recruiter interview management
        candidate.py        # Candidate-only endpoints
        voice.py            # Legacy voice sessions
        voice_ws.py         # WebSocket real-time voice
        health.py           # Health check
      auth_deps.py          # JWT extraction, role guards
      deps.py               # Dependency injection
    application/            # Use cases & ports
      interfaces.py         # All provider abstractions
      services/
        interview_service.py  # Main orchestrator
    agents/                 # AI agents (Gemini + ADK)
      candidate_analysis/
      skill_gap/
      interview_planning/
      interview/            # Adaptive interview
      evaluation/
      english_evaluation/   # English communication
      reporting/
    core/                   # Config, auth, security
    domain/                 # Enums, entities, state machine
    infrastructure/         # External integrations
      ai/                   # Gemini provider
      voice/                # Deepgram STT, ElevenLabs TTS, mocks
      jobs/                 # Greenhouse provider
      vector_store/         # ChromaDB
      observability/        # Langfuse
      database/             # PostgreSQL, SQLAlchemy models
      document/             # PDF parser
      repositories/         # Data access
    schemas/                # Pydantic API schemas
```

## Frontend Structure

```
frontend/src/
  app/
    login/              # Auth page
    admin/              # Admin dashboard + user management
    interviews/         # Recruiter dashboard
      new/              # Create interview wizard
      [id]/             # Interview detail
        session/        # Legacy text interview
        report/         # Report view
    candidate/          # Candidate dashboard
      interview/[id]/
        session/        # Real-time voice interview
  components/
    layout/AppShell.tsx # Role-aware navigation
    ui/                 # Radix UI primitives
  contexts/
    AuthContext.tsx     # Auth state + login/logout
  lib/
    api.ts             # Backend API client (with auth)
    auth.ts            # Token management
```

## Security Model

- JWT-based authentication (HS256, 8h expiry)
- Role-based authorization enforced on backend
- Candidate ownership validation (cannot access other interviews)
- Candidates NEVER receive: future questions, evaluation criteria, skill priorities, internal AI reasoning, recruiter reports
- File uploads validated: MIME type, extension, magic bytes, size
- Secrets never exposed to frontend

## Provider Abstractions

All external services are accessed through interfaces:

- `LLMProvider` → GeminiLLMProvider / MockLLMProvider
- `SpeechToTextProvider` → DeepgramSpeechToTextProvider / MockSpeechToTextProvider
- `TextToSpeechProvider` → ElevenLabsTextToSpeechProvider / MockTextToSpeechProvider
- `JobDescriptionProvider` → GreenhouseJobDescriptionProvider / MockJobDescriptionProvider
- `VectorStore` → ChromaVectorStore
- `ObservabilityProvider` → LangfuseObservabilityProvider / LocalObservabilityProvider
- `InterviewRepository` → SQLAlchemyInterviewRepository

This allows running the full application locally without any external API keys using mock providers.

## Interview State Machine

```
DRAFT → JOB_ANALYZED → CANDIDATE_ASSIGNED → DOCUMENTS_UPLOADED
→ ANALYZING → ANALYSIS_READY → PLANNING → READY
→ IN_PROGRESS → COMPLETED → EVALUATING → REPORT_READY
```

Invalid transitions are rejected by `InterviewStateMachine`.

## Skill Classification

| Level | Meaning |
|-------|---------|
| STRONG_MATCH | Clear evidence of strong skill |
| MATCH | Adequate evidence |
| PARTIAL_MATCH | Some evidence, incomplete |
| NEEDS_VALIDATION | Mentioned but unverified — HIGH priority in interview |
| MISSING | Not present in CV |

## Environment Variables

See `.env.example` for the complete list.
