# evalu8 — AI-Powered Technical Interview Platform

An agentic AI platform that automates the entire technical interview lifecycle: from parsing job descriptions and candidate resumes, to conducting adaptive voice interviews in real-time, to generating structured evidence-based assessment reports.

---

## Table of Contents

1. [What This Project Does](#what-this-project-does)
2. [The Problem We Solve](#the-problem-we-solve)
3. [How It Works — End to End](#how-it-works--end-to-end)
4. [The 8-Agent Pipeline](#the-8-agent-pipeline)
5. [Architecture Overview](#architecture-overview)
6. [Tech Stack](#tech-stack)
7. [User Roles & Flows](#user-roles--flows)
8. [Key Features](#key-features)
9. [Project Structure](#project-structure)
10. [Setup & Installation](#setup--installation)
11. [Environment Variables](#environment-variables)
12. [Running the Application](#running-the-application)
13. [Database Migrations](#database-migrations)
14. [Interview State Machine](#interview-state-machine)
15. [Question Templates](#question-templates)
16. [Question Bank & Vector Search](#question-bank--vector-search)
17. [Voice Interview Protocol](#voice-interview-protocol)
18. [Evaluation & Scoring System](#evaluation--scoring-system)
19. [Report Generation](#report-generation)
20. [Configuration Options](#configuration-options)
21. [Responsible AI Guardrails](#responsible-ai-guardrails)
22. [API Reference](#api-reference)
23. [Known Limitations](#known-limitations)
24. [What's Next](#whats-next)

---

## What This Project Does

evalu8 is an AI interviewer that works 24/7. It:

1. **Reads a job description** (from a Greenhouse URL or PDF upload) and extracts structured requirements
2. **Reads a candidate's CV** (PDF upload) and extracts their skills, experience, and achievements
3. **Performs a skill gap analysis** — compares the candidate against the job requirements and identifies what needs validation
4. **Generates personalized interview questions** — focused on the candidate's specific gaps, not generic questions
5. **Conducts a real-time voice interview** — the candidate speaks, the AI listens (Deepgram), thinks (Claude/Gemini), and responds (ElevenLabs)
6. **Adapts in real-time** — strong answers trigger harder follow-ups, weak answers move to the next topic, "I don't know" skips immediately
7. **Generates an evidence-based report** — per-skill scores (0-100), strengths, gaps, and a hiring recommendation

The recruiter's only manual actions are: upload the JD and assign the candidate. Everything else is automated.

---

## The Problem We Solve

Technical interviews are expensive, slow, and inconsistent:

| Problem | Impact |
|---------|--------|
| A senior engineer spends 4-6 hours per candidate (prep + interview + evaluation) | Engineering time wasted on repetitive screening |
| Generic questions ("tell me about a challenge") don't reveal actual skills | Candidates pass without demonstrating real depth |
| Different interviewers have different standards | Inconsistent pass/fail bars across the team |
| Reports are subjective paragraphs | No structured data to compare candidates |
| Scheduling coordination takes days | Slow pipeline, candidates drop off |

**evalu8 solves all of these** by providing a consistent, available 24/7, evidence-based interviewer that adapts to each candidate.

---

## How It Works — End to End

```
RECRUITER                           AI SYSTEM                          CANDIDATE
    |                                   |                                  |
    |-- Pastes Greenhouse URL -------->|                                  |
    |                                   |-- CandidateAnalysisAgent         |
    |                                   |   extracts job requirements      |
    |                                   |                                  |
    |-- Assigns candidate by email --->|                                  |
    |                                   |-- Creates candidate account      |
    |                                   |                                  |
    |                                   |                               <--|-- Candidate logs in
    |                                   |                               <--|-- Uploads CV (PDF)
    |                                   |                                  |
    |                                   |-- CandidateAnalysisAgent         |
    |                                   |   extracts candidate profile     |
    |                                   |-- TaxonomyAgent normalizes       |
    |                                   |   terminology (K8s->Kubernetes)  |
    |                                   |-- SkillGapAgent compares         |
    |                                   |   CV vs JD (match score: 78%)   |
    |                                   |                                  |
    |                                   |-- If match < minimum% ---------> REJECTED
    |                                   |                                  |
    |                                   |-- InterviewPlanningAgent         |
    |                                   |   generates 10 questions         |
    |                                   |   (templates + bank + generated) |
    |                                   |                                  |
    |                                   |                               <--|-- Clicks "Start Interview"
    |                                   |                                  |
    |                                   |-- Speaks question via TTS ------>|-- Hears question
    |                                   |                               <--|-- Answers by voice
    |                                   |-- Deepgram transcribes           |
    |                                   |-- AdaptiveAgent evaluates        |
    |                                   |-- Decides: follow-up? next?      |
    |                                   |   harder? move on?               |
    |                                   |-- Speaks next question --------->|
    |                                   |                                  |
    |                                   |   (repeats for all questions)    |
    |                                   |                                  |
    |                                   |-- EvaluationAgent scores         |
    |                                   |   each answer (6 dimensions)     |
    |                                   |-- EnglishEvaluator assesses      |
    |                                   |   communication (5 dimensions)   |
    |                                   |-- ReportingAgent generates       |
    |                                   |   final structured report        |
    |                                   |                                  |
    |<-- Report Ready notification ----|                                  |
    |                                   |                                  |
    |-- Views report with scores,       |                                  |
    |   evidence, recommendation        |                                  |
```

---

## The 8-Agent Pipeline

Each agent has a specific responsibility, validated Pydantic output schemas, and responsible AI guardrails:

### 1. Candidate Analysis Agent
- **Input**: Raw PDF text (CV or JD)
- **Output**: Structured JSON profile (skills, frameworks, tools, certifications, years of experience)
- **Guardrail**: Never fabricates information not explicitly stated in the document

### 2. Taxonomy Normalization Agent
- **Input**: Raw text from JD or CV
- **Output**: Normalized terminology with canonical names, synonyms, acronym expansions
- **Purpose**: Ensures "K8s", "Kubernetes", "k8s cluster" all map to the same canonical skill
- **Guardrail**: Only extracts what's explicitly stated; truncates to 8,000 chars for token efficiency

### 3. Skill Gap Analysis Agent
- **Input**: Candidate profile + Job profile
- **Output**: Per-skill classification (strong_match / match / partial_match / needs_validation / missing) + overall match score (0-100)
- **Guardrail**: If a skill is listed on the candidate's CV but the LLM marks it "missing", the system auto-corrects to "needs_validation" — preventing false negatives

### 4. Interview Planning Agent
- **Input**: Candidate profile + Job profile + Skill gap data + num_questions (configurable 3-20)
- **Output**: Ordered list of questions with category, difficulty, intent, expected evidence, follow-up strategy
- **Categories**: introduction → technical_fundamentals → skill_gap_validation → problem_solving → architecture_design → closing
- **Guardrail**: Filters questions about protected characteristics (age, gender, religion, etc.); enforces 15-90 minute duration

### 5. Enhanced Interview Planner
- **Purpose**: Advanced orchestrator that composes questions from multiple sources
- **Pipeline**:
  1. Fetch mandatory questions from Templates table (global + position-specific)
  2. Retrieve high-quality existing questions from ChromaDB vector store (similarity ≥ 0.60)
  3. Generate new questions only for remaining gaps
- **Configurable**: JD-driven vs CV-driven question percentages (default 60/40)
- **Stores**: Successful new questions back into the question bank for future reuse

### 6. Adaptive Interview Agent
- **Input**: Current question + candidate's answer + interview state
- **Output**: Decision (one of 6 actions) + optional follow-up question
- **Actions**:
  - `ASK_FOLLOW_UP` — probe deeper on one specific point (max 1 follow-up per question)
  - `MOVE_TO_NEXT_TOPIC` — adequate answer or candidate can't answer, move on
  - `INCREASE_DIFFICULTY` — excellent answer, challenge further
  - `DECREASE_DIFFICULTY` — struggled, simplify
  - `CLARIFY` — completely off-topic, ask again
  - `END_INTERVIEW` — all topics covered
- **Difficulty levels**: easy → medium → hard → expert
- **Guardrails**:
  - Never validates or comments on answer quality ("That's a good example..." is stripped)
  - Never reveals expected answers or hints
  - Never teaches — evaluates only
  - Max 1 follow-up per question, then forced to move on

### 7. Evaluation Agent
- **Input**: Question + Answer + Job context
- **Output**: 6-dimension scoring
- **Dimensions** (each scored 0-100 with confidence 0-1.0):
  - Technical Accuracy
  - Depth of Knowledge
  - Problem Solving
  - Communication
  - Relevance
  - Experience Validation
- **Guardrail**: All scores clamped to 0-100, confidence to 0-1.0

### 8. Reporting Agent
- **Input**: All data (profiles, skill gaps, Q&A, evaluations)
- **Output**: Final assessment with overall_match_score, technical_score, problem_solving_score, communication_score, per-skill evidence, strengths, gaps, recommendation
- **Recommendations**: `strong_match` / `match` / `further_validation` / `not_recommended`
- **Always includes**: "AI-generated assessment for decision support. Final hiring decisions should be made by qualified human reviewers."

### Bonus: English Communication Evaluator
- **Input**: Full interview transcript
- **Output**: Weighted score across 5 dimensions
- **Dimensions**: Clarity (25%), Technical Vocabulary (25%), Comprehension (25%), Fluency (15%), Grammar (10%)
- **Guardrail**: Explicitly does NOT penalize accents, pronunciation, non-native speech patterns, or cultural expressions

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                        FRONTEND (Next.js 14)                     │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌───────────────────┐  │
│  │  Admin   │ │Recruiter │ │Candidate │ │ Voice Interview   │  │
│  │Dashboard │ │  Panel   │ │  Portal  │ │ (WebSocket + Orb) │  │
│  └──────────┘ └──────────┘ └──────────┘ └───────────────────┘  │
└─────────────────────────┬───────────────────────────────────────┘
                          │ REST API + WebSocket
┌─────────────────────────┴───────────────────────────────────────┐
│                      BACKEND (FastAPI / Python 3.12)              │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │              Interview Orchestration Service              │    │
│  │  create → analyze → plan → start → answer → complete     │    │
│  └─────────────┬───────────────────────────────┬───────────┘    │
│                │                               │                 │
│  ┌─────────────┴──────────┐  ┌────────────────┴──────────┐     │
│  │      8 AI Agents        │  │    Voice Pipeline          │     │
│  │  - CandidateAnalysis    │  │  Deepgram STT → Agent →   │     │
│  │  - Taxonomy             │  │  ElevenLabs TTS            │     │
│  │  - SkillGap             │  └───────────────────────────┘     │
│  │  - InterviewPlanning    │                                     │
│  │  - EnhancedPlanner      │                                     │
│  │  - AdaptiveInterview    │                                     │
│  │  - Evaluation           │                                     │
│  │  - Reporting            │                                     │
│  └─────────────────────────┘                                     │
└────────┬────────────┬───────────────┬──────────────┬────────────┘
         │            │               │              │
    ┌────┴────┐ ┌─────┴─────┐  ┌─────┴─────┐ ┌─────┴─────┐
    │PostgreSQL│ │  ChromaDB  │  │  Langfuse  │ │ LLM APIs  │
    │   16     │ │(Vector DB) │  │(Tracing)   │ │Claude/    │
    │          │ │            │  │            │ │Gemini     │
    └──────────┘ └────────────┘  └────────────┘ └───────────┘
```

### Real-Time Voice Architecture

```
Candidate Microphone
    → Frontend captures audio chunks
    → WebSocket sends base64 audio
    → Deepgram Nova-2 transcribes (STT)
    → Adaptive Interview Agent evaluates + decides
    → ElevenLabs synthesizes response (TTS)
    → WebSocket sends audio back
    → Candidate hears AI response
    → Frontend shows progressive text (word-by-word, synced with audio)
```

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | Next.js 14, React 18, TypeScript, TailwindCSS |
| UI Components | Radix UI, Lucide icons, class-variance-authority |
| State Management | TanStack React Query v5 |
| Voice Client | Custom WebSocket + Web Audio API |
| Backend | FastAPI (Python 3.12), Uvicorn |
| Database | PostgreSQL 16 (async via SQLAlchemy + asyncpg) |
| Migrations | Alembic |
| Vector Store | ChromaDB (semantic question retrieval) |
| Primary LLM | Anthropic Claude Haiku 4.5 |
| Fallback LLM | Google Gemini 2.5 Flash |
| Speech-to-Text | Deepgram Nova-2 |
| Text-to-Speech | ElevenLabs (male/female voice selection) |
| Observability | Langfuse (every LLM call traced) |
| Authentication | JWT (HS256) + bcrypt password hashing |
| Job Descriptions | Greenhouse ATS web scraping |
| Containerization | Docker + Docker Compose |

---

## User Roles & Flows

### Admin
- Creates recruiter and candidate accounts
- Views all interviews across the system
- Manages taxonomy (skill/technology normalization rules)
- Access to all system features

### Recruiter
- Creates interviews (positions)
- Pastes Greenhouse URL or uploads JD as PDF
- Assigns candidates by email (auto-creates their account with password `interview2024`)
- Configures interview settings (num questions, min match %, voice gender, show/hide text)
- Creates question templates (mandatory questions for all or specific positions)
- Views final reports with scores and hiring recommendations
- Can reset or delete interviews

### Candidate
- Logs in with email + password (provided by recruiter or `interview2024` default)
- Views job description for their assigned interview
- Uploads their CV (PDF)
- Starts the voice interview when ready
- Speaks answers using their microphone
- Hears AI questions through speakers
- Cannot see: future questions, evaluation criteria, scores, or the final report
- If below minimum match threshold: sees "Application Not Proceeding" (cannot start interview)

---

## Key Features

### Adaptive Voice Interview
- Real-time voice conversation with AI
- Animated orb UI (blue/teal sphere) that pulses when AI speaks
- Progressive text captions appear word-by-word synchronized with audio
- Auto-starts recording after AI finishes speaking
- Max 2 exchanges per question (original + 1 follow-up), then moves on
- 120-second inactivity timeout

### Minimum Match Threshold
- Recruiter sets minimum match percentage (e.g., 80%)
- If skill gap analysis scores below threshold, candidate is auto-rejected
- Interview plan cannot be generated; voice interview cannot start
- Candidate sees rejection screen

### Question Templates
- Admin/Recruiter creates reusable mandatory questions
- Categories: Soft Skills, Behavioral, Leadership, Company Culture, Communication, etc.
- Scope: "All positions" (global) or "Specific position" (only matching job titles)
- Templates are automatically prepended to every interview plan

### Question Bank with Semantic Search
- Every generated question stored with metadata (profile, technology, seniority, category)
- ChromaDB enables semantic similarity search
- Enhanced planner queries bank before generating new questions
- Human feedback loop (approve/reject questions)
- Approved questions get priority in future interviews

### Copy-Protected Question Display
- Configurable per interview: show question text or audio-only
- When shown: CSS prevents text selection, copy, cut, and right-click
- When hidden: candidate only hears the question via audio

### Voice Gender Selection
- Recruiter chooses male or female AI interviewer voice
- ElevenLabs voice IDs mapped per gender preference

### Responsible AI
- No scoring based on protected characteristics
- English evaluation does NOT penalize accents or pronunciation
- All reports include human-review disclaimer
- Skill gap agent cannot mark CV-listed skills as "missing"
- Interview questions filtered for discriminatory content
- Agent never validates/confirms answers to candidates

---

## Project Structure

```
hackaton-project-team-16/
│
├── backend/                          # Python/FastAPI server
│   ├── app/
│   │   ├── agents/                   # The 8 AI agents
│   │   │   ├── candidate_analysis/   # CV/JD parsing
│   │   │   ├── taxonomy/             # Terminology normalization
│   │   │   ├── skill_gap/            # Match scoring
│   │   │   ├── interview_planning/   # Question generation
│   │   │   │   └── enhanced_planner.py  # Multi-source composition
│   │   │   ├── interview/            # Real-time adaptive decisions
│   │   │   ├── evaluation/           # Multi-dimensional scoring
│   │   │   ├── english_evaluation/   # Communication assessment
│   │   │   └── reporting/            # Final report generation
│   │   │
│   │   ├── api/
│   │   │   └── routes/               # All API endpoints
│   │   │       ├── auth.py           # Login, registration
│   │   │       ├── admin.py          # Admin user management
│   │   │       ├── interviews.py     # Interview CRUD + workflow
│   │   │       ├── candidate.py      # Candidate-facing endpoints
│   │   │       ├── voice_ws.py       # WebSocket voice interview
│   │   │       ├── voice.py          # REST voice session mgmt
│   │   │       ├── templates.py      # Question templates CRUD
│   │   │       ├── question_bank.py  # Question bank management
│   │   │       ├── taxonomy.py       # Taxonomy endpoints
│   │   │       ├── interview_config.py  # Per-interview settings
│   │   │       └── applications.py   # Application tracking
│   │   │
│   │   ├── application/
│   │   │   ├── interfaces.py         # Abstract interfaces (ports)
│   │   │   └── services/
│   │   │       ├── interview_service.py  # Main orchestrator
│   │   │       ├── question_bank_service.py
│   │   │       └── application_service.py
│   │   │
│   │   ├── core/
│   │   │   ├── config.py             # Settings from env vars
│   │   │   ├── auth.py               # JWT encode/decode, password hashing
│   │   │   ├── security.py           # File upload validation
│   │   │   └── logging.py            # Structured logging
│   │   │
│   │   ├── domain/
│   │   │   ├── enums.py              # All enumerations
│   │   │   └── state_machine.py      # Interview status transitions
│   │   │
│   │   └── infrastructure/
│   │       ├── database/
│   │       │   ├── models.py         # SQLAlchemy ORM models
│   │       │   └── session.py        # Async session factory
│   │       ├── repositories/         # Data access layer
│   │       ├── llm/                  # LLM provider (multi-provider routing)
│   │       ├── vector_store/         # ChromaDB integration
│   │       ├── stt/                  # Deepgram speech-to-text
│   │       ├── tts/                  # ElevenLabs text-to-speech
│   │       ├── document/             # PDF parser
│   │       ├── observability/        # Langfuse tracing
│   │       └── job_description/      # Greenhouse scraper
│   │
│   ├── alembic/
│   │   └── versions/                 # Database migrations
│   │       ├── 001_initial_schema.py
│   │       ├── 002_add_auth_fields.py
│   │       ├── 003_question_bank_taxonomy_applications.py
│   │       └── 004_question_templates.py
│   │
│   ├── requirements.txt
│   ├── Dockerfile
│   ├── alembic.ini
│   └── .env                          # API keys (not committed)
│
├── frontend/                         # Next.js React application
│   └── src/
│       ├── app/                      # Pages (file-based routing)
│       │   ├── login/                # Authentication
│       │   ├── admin/                # Admin dashboard + user mgmt
│       │   ├── interviews/           # Recruiter interview management
│       │   │   ├── new/              # Create interview
│       │   │   ├── [id]/             # Interview detail + config + report
│       │   │   ├── templates/        # Question templates management
│       │   │   └── question-bank/    # Question bank viewer
│       │   └── candidate/            # Candidate portal
│       │       └── interview/[id]/
│       │           └── session/      # Voice interview (orb + mic)
│       │
│       ├── components/
│       │   ├── layout/AppShell.tsx   # Navigation + role-based routing
│       │   ├── ui/                   # Shared UI components
│       │   └── voice/                # Voice interview components
│       │       ├── AIOrb.tsx         # Animated AI avatar sphere
│       │       └── ProgressiveText.tsx  # Word-by-word text reveal
│       │
│       ├── contexts/AuthContext.tsx   # Auth state management
│       └── lib/
│           ├── api.ts                # Backend API client
│           └── auth.ts               # Token storage
│
├── docker-compose.yml                # Full stack containerized
└── README.md                         # This file
```

---

## Setup & Installation

### Prerequisites

- Python 3.9+ (3.12 recommended)
- Node.js 18+
- PostgreSQL 16 (or use Docker)
- API keys for: Anthropic (Claude), Google AI (Gemini), Deepgram, ElevenLabs

### Option A: Docker Compose (recommended)

```bash
# Clone the repository
git clone <repo-url>
cd hackaton-project-team-16

# Create .env file with your API keys (see Environment Variables section)
cp backend/.env.example backend/.env
# Edit backend/.env with your keys

# Start everything
docker-compose up
```

This starts:
- PostgreSQL on port 5432
- ChromaDB on port 8100
- Backend (FastAPI) on port 8000
- Frontend (Next.js) on port 3000

### Option B: Local Development

**1. Database:**
```bash
createdb interview_agent
```

**2. Backend:**
```bash
cd backend
python -m venv venv
./venv/bin/pip install -r requirements.txt

# Edit .env with your API keys
cp .env.example .env

# Run database migrations
./venv/bin/alembic upgrade head

# Start the server
./venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

**3. Frontend:**
```bash
cd frontend
npm install
npx next dev --port 3000
```

**4. Seed admin user:**
```bash
curl -X POST http://localhost:8000/api/v1/auth/seed-admin
```
Returns: `admin@interviewai.com` / `admin123`

**5. Open:** http://localhost:3000

---

## Environment Variables

Create `backend/.env` with:

```env
# --- Required ---
ANTHROPIC_API_KEY=sk-ant-...          # Primary LLM (Claude Haiku 4.5)
GEMINI_API_KEY=AIza...                # Fallback LLM (Gemini 2.5 Flash)
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/interview_agent
DATABASE_URL_SYNC=postgresql://postgres:postgres@localhost:5432/interview_agent

# --- Voice (optional — system works with mock providers if missing) ---
DEEPGRAM_API_KEY=...                  # Speech-to-Text
ELEVENLABS_API_KEY=...                # Text-to-Speech
ELEVENLABS_AGENT_ID=...               # Conversational AI agent ID
ELEVENLABS_VOICE_ID_FEMALE=...        # Female voice ID
ELEVENLABS_VOICE_ID_MALE=...          # Male voice ID

# --- Observability (optional) ---
LANGFUSE_PUBLIC_KEY=pk-lf-...         # LLM call tracing
LANGFUSE_SECRET_KEY=sk-lf-...
LANGFUSE_HOST=https://us.cloud.langfuse.com

# --- Vector Store ---
CHROMA_URL=http://localhost:8100      # ChromaDB URL

# --- Security ---
SECRET_KEY=your-secret-key-change-in-production
ENVIRONMENT=development

# --- Other ---
GREENHOUSE_BASE_URL=https://boards-api.greenhouse.io/v1
BACKEND_CORS_ORIGINS=http://localhost:3000
```

**If Deepgram or ElevenLabs keys are missing**, the system uses mock providers — the interview pipeline works identically but without actual audio I/O. This is useful for development and testing.

---

## Running the Application

After setup, access:

| URL | What |
|-----|------|
| http://localhost:3000 | Frontend application |
| http://localhost:8000 | Backend API |
| http://localhost:8000/docs | Swagger API documentation |
| http://localhost:8100 | ChromaDB admin (if running) |

### First-time setup:

1. Go to http://localhost:3000/login
2. Login as `admin@interviewai.com` / `admin123`
3. Go to Users → Create a recruiter account
4. Logout → Login as the recruiter
5. Go to Interviews → New Interview
6. Paste a Greenhouse job URL or upload a JD PDF
7. Add a candidate by email (they get password `interview2024`)
8. The candidate logs in, uploads CV, and starts the voice interview

---

## Database Migrations

```bash
cd backend

# Apply all migrations
./venv/bin/alembic upgrade head

# Check current version
./venv/bin/alembic current

# Create a new migration
./venv/bin/alembic revision -m "description"
```

Current migrations:
- `001` — Initial schema (users, interviews, candidates)
- `002` — Auth fields (hashed passwords, roles)
- `003` — Question bank, taxonomy, applications, interview config
- `004` — Question templates

---

## Interview State Machine

An interview progresses through these states:

```
draft → job_analyzed → candidate_assigned → documents_uploaded
                                                    ↓
                                               analyzing
                                                    ↓
                                            analysis_ready
                                              ↓         ↓
                                          planning    failed (below min match)
                                              ↓
                                            ready
                                              ↓
                                          in_progress
                                              ↓
                                           completed
                                              ↓
                                          evaluating
                                              ↓
                                         report_ready
```

Only valid transitions are allowed. The `failed` state is terminal — the candidate cannot proceed.

---

## Question Templates

Templates are mandatory questions that get included in every interview (or specific positions):

| Field | Description |
|-------|-------------|
| `question_text` | The actual question |
| `category` | soft_skills, behavioral, leadership, company_culture, communication, problem_solving, general |
| `scope` | `global` (all interviews) or `position` (only matching job title) |
| `position_title` | Required when scope is "position" |
| `difficulty` | easy, medium, hard |
| `intent` | What you're trying to learn |

Templates are injected at the beginning of the interview plan, before AI-generated technical questions.

**API:** `GET/POST/PUT/DELETE /api/v1/templates`

---

## Question Bank & Vector Search

The Enhanced Interview Planner follows this pipeline:

1. **Fetch mandatory templates** — always included
2. **Search ChromaDB** — semantic similarity ≥ 0.60 for matching existing questions
3. **Generate only gaps** — new questions created only for uncovered topics
4. **Compose** — deduplicate, order naturally, balance JD/CV percentages
5. **Store** — new questions saved back to bank for future reuse

Questions can receive human feedback via the Question Bank page, and approved questions get higher retrieval priority.

---

## Voice Interview Protocol

The WebSocket protocol (`/api/v1/ws/voice/{interview_id}`):

```
1. Client connects
2. Client sends: {"type": "auth", "token": "<jwt>"}
3. Server validates, sends first question + TTS audio
4. Server sends: {"type": "session_start", "question": "...", "total_questions": 10}
5. Server sends: {"type": "audio", "data": "<base64>", "format": "audio/mpeg"}
6. Server sends: {"type": "listening", "message": "Your turn"}
7. Client records audio
8. Client sends: {"type": "audio", "data": "<base64 audio chunk>"}
9. Client sends: {"type": "end_speech"}
10. Server sends: {"type": "processing"}
11. Server transcribes → evaluates → decides → synthesizes
12. Server sends: {"type": "response", "text": "next question"}
13. Server sends: {"type": "audio", "data": "<base64>"}
14. Repeat 6-13 until all questions answered
15. Server sends: {"type": "interview_complete"}
16. Report is auto-generated (English eval + Reporting agent run in parallel)
```

**Timeouts:** 120s inactivity, 10s auth. Audio chunks < 500 bytes are ignored.

---

## Evaluation & Scoring System

### Per-Answer Evaluation (6 dimensions)
| Dimension | What it measures |
|-----------|-----------------|
| Technical Accuracy | Is the answer technically correct? |
| Depth of Knowledge | Deep understanding vs. surface-level? |
| Problem Solving | Demonstrates problem-solving approach? |
| Communication | Clear, structured, articulate? |
| Relevance | Actually answers the question asked? |
| Experience Validation | Validates real experience vs. theoretical? |

### English Communication (5 weighted dimensions)
| Dimension | Weight | What it measures |
|-----------|--------|-----------------|
| Clarity | 25% | Can they express complex ideas clearly? |
| Technical Vocabulary | 25% | Appropriate use of technical terms? |
| Comprehension | 25% | Do they understand the questions? |
| Fluency | 15% | Natural flow of communication? |
| Grammar | 10% | Only grammar that affects understanding |

### Final Report Scores
- `overall_match_score` (0-100)
- `technical_score` (0-100)
- `problem_solving_score` (0-100)
- `communication_score` (0-100)
- Per-skill evaluations with confidence scores
- Hiring recommendation: `strong_match` / `match` / `further_validation` / `not_recommended`

---

## Report Generation

After the interview completes, two LLM calls run **in parallel**:

1. **English Communication Evaluator** — analyzes the full transcript
2. **Reporting Agent** — aggregates all evidence into the final assessment

Total generation time: ~15-20 seconds (depending on LLM provider latency).

The report is auto-triggered when:
- All questions are answered (natural completion)
- Candidate clicks "End Interview"
- Recruiter manually triggers it

---

## Configuration Options

Per-interview settings (via `/interviews/{id}/config` page):

| Setting | Default | Description |
|---------|---------|-------------|
| `num_questions` | 10 | Number of interview questions (3-20) |
| `minimum_match_percentage` | none | Auto-reject below this score |
| `show_question_text` | true | Show/hide question text on candidate screen |
| `voice_gender` | female | AI voice gender (male/female) |
| `jd_question_percentage` | 60 | % of questions from job description |
| `cv_question_percentage` | 40 | % of questions from candidate CV |
| `use_mandatory_questions` | true | Include template/bank mandatory questions |
| `reuse_approved_questions` | true | Search question bank before generating |

---

## Responsible AI Guardrails

Built into every agent:

| Guardrail | Where | What it does |
|-----------|-------|--------------|
| No fabrication | CandidateAnalysis | Never invents skills not in the document |
| No false negatives | SkillGap | CV-listed skills can't be marked "missing" |
| No discrimination | InterviewPlanning | Filters questions about protected characteristics |
| No answer hints | AdaptiveInterview | Never confirms, validates, or teaches during interview |
| No accent bias | EnglishEvaluation | Explicitly ignores pronunciation and speech patterns |
| Score clamping | Evaluation/Report | All scores bounded 0-100, confidence 0-1.0 |
| Human disclaimer | Report | "Final hiring decisions should be made by qualified human reviewers" |
| Evidence-only | Report | Cannot assert anything not backed by interview evidence |

---

## API Reference

### Authentication
| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/auth/login` | Login (returns JWT) |
| POST | `/api/v1/auth/register` | Register new user |
| POST | `/api/v1/auth/seed-admin` | Create initial admin |

### Interviews
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/interviews` | List interviews |
| POST | `/api/v1/interviews` | Create interview |
| GET | `/api/v1/interviews/{id}` | Get interview detail |
| PATCH | `/api/v1/interviews/{id}` | Update title/settings |
| DELETE | `/api/v1/interviews/{id}` | Delete interview + all data |
| POST | `/api/v1/interviews/{id}/job-description` | Upload JD (PDF) |
| POST | `/api/v1/interviews/{id}/job-description-url` | Fetch JD from URL |
| POST | `/api/v1/interviews/{id}/assign-candidate` | Assign candidate by email |
| POST | `/api/v1/interviews/{id}/candidate-resume` | Upload CV (PDF) |
| POST | `/api/v1/interviews/{id}/analyze` | Run skill gap analysis |
| POST | `/api/v1/interviews/{id}/generate-plan` | Generate interview plan |
| POST | `/api/v1/interviews/{id}/start` | Start interview |
| POST | `/api/v1/interviews/{id}/submit-answer` | Submit answer |
| GET | `/api/v1/interviews/{id}/next-question` | Get next question |
| POST | `/api/v1/interviews/{id}/complete` | Complete + generate report |
| GET | `/api/v1/interviews/{id}/report` | Get final report |
| POST | `/api/v1/interviews/{id}/reset` | Reset interview status |

### Templates
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/templates` | List templates (filterable) |
| POST | `/api/v1/templates` | Create template |
| PUT | `/api/v1/templates/{id}` | Update template |
| DELETE | `/api/v1/templates/{id}` | Delete (soft) template |
| GET | `/api/v1/templates/for-interview` | Get templates for a position |

### Voice
| Method | Path | Description |
|--------|------|-------------|
| WS | `/api/v1/ws/voice/{id}` | WebSocket voice interview |

### Candidate
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/candidate/interviews` | List candidate's interviews |
| GET | `/api/v1/candidate/interviews/{id}/job` | Get job description |
| POST | `/api/v1/candidate/interviews/{id}/upload-cv` | Upload CV |
| POST | `/api/v1/candidate/interviews/{id}/start` | Start interview |

---

## Known Limitations

- **Voice services optional** — works with mock providers (no audio) if Deepgram/ElevenLabs keys missing
- **PDF only** for CV uploads (max 10MB)
- **Greenhouse only** for ATS URL scraping (Lever, Workday not supported)
- **English only** — interviews conducted in English; multi-language is roadmap
- **LLM dependent** — all intelligence requires provider availability (traced via Langfuse)
- **Default candidate password** — `interview2024` (not production-hardened)
- **SECRET_KEY placeholder** — needs rotation for production
- **Taxonomy truncation** — documents truncated to 8,000 chars for token limits
- **Max 5 mandatory questions** from question bank per interview
- **WebSocket timeout** — 120s inactivity disconnects
- **Audio minimum** — chunks under 500 bytes ignored as too short

---

## What's Next

To move from prototype to production:

1. **Pilot deployment** — 2-3 real hiring teams to validate scoring vs. human interviewer outcomes
2. **Cloud hosting** — Google Cloud Run for backend + managed PostgreSQL
3. **Expanded ATS** — Lever, Workday, Ashby webhook integrations
4. **Multi-language** — Spanish interviews first (LATAM market), then Portuguese
5. **Analytics dashboard** — Hiring funnel metrics, per-question effectiveness, LLM cost tracking
6. **Email notifications** — Candidate receives interview link via email (not manual password sharing)
7. **Production security** — Secret rotation, rate limiting, SOC 2 prep
8. **Interviewer personality** — Configurable tone (formal/conversational)
9. **Video recording** — Optional session recording for compliance
10. **Batch processing** — Upload 50 CVs, auto-screen against a position

---

## License

Hackathon project — Agentic AI Hackathon 2026.

**Team:** Erick Soto, Claudia Roman
