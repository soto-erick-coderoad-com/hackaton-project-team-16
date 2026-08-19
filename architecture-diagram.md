# evalu8 — Architecture & Flow Diagrams

Use these Mermaid diagrams to generate professional visuals. Paste them into:
- https://mermaid.live (interactive editor, export as PNG/SVG)
- Or any Mermaid-compatible tool

---

## 1. High-Level System Architecture

```mermaid
graph TB
    subgraph Users["👤 Users"]
        R[Recruiter]
        C[Candidate]
        A[Admin]
    end

    subgraph Frontend["🖥️ Frontend — Next.js 14"]
        UI[React UI + TailwindCSS]
        WS[WebSocket Client]
        ORB[AI Orb + Progressive Text]
    end

    subgraph Backend["⚙️ Backend — FastAPI Python"]
        API[REST API Endpoints]
        ORC[Interview Orchestration Service]
        WSS[WebSocket Voice Server]
        
        subgraph Agents["🧠 8 AI Agents"]
            CA[Candidate Analysis]
            TX[Taxonomy Normalization]
            SG[Skill Gap Analysis]
            IP[Interview Planning]
            EP[Enhanced Planner]
            AI_INT[Adaptive Interview]
            EV[Evaluation]
            RP[Reporting]
        end
    end

    subgraph External["☁️ External Services"]
        LLM[LLM APIs<br/>Claude Haiku 4.5<br/>Gemini 2.5 Flash]
        STT[Deepgram Nova-2<br/>Speech-to-Text]
        TTS[ElevenLabs<br/>Text-to-Speech]
        LF[Langfuse<br/>Observability]
    end

    subgraph Data["💾 Data Layer"]
        PG[(PostgreSQL 16)]
        CH[(ChromaDB<br/>Vector Store)]
    end

    R --> UI
    C --> UI
    A --> UI
    UI --> API
    WS --> WSS
    ORB --> WS

    API --> ORC
    ORC --> Agents
    WSS --> AI_INT
    WSS --> STT
    WSS --> TTS

    Agents --> LLM
    Agents --> LF
    EP --> CH
    ORC --> PG
    ORC --> CH

    style Agents fill:#1e3a5f,stroke:#3b82f6,color:#fff
    style External fill:#1a1a2e,stroke:#6366f1,color:#fff
    style Frontend fill:#0f2027,stroke:#10b981,color:#fff
    style Data fill:#1a1a1a,stroke:#f59e0b,color:#fff
```

---

## 2. Interview Pipeline Flow (The 8-Agent Sequence)

```mermaid
flowchart TD
    START([Recruiter uploads JD + assigns candidate]) --> JD_PARSE

    subgraph Phase1["📄 Phase 1: Document Analysis"]
        JD_PARSE[/"Candidate Analysis Agent<br/>extracts JD requirements"/]
        CV_PARSE[/"Candidate Analysis Agent<br/>extracts CV profile"/]
        TAXONOMY[/"Taxonomy Agent<br/>normalizes terminology<br/>(K8s → Kubernetes)"/]
    end

    JD_PARSE --> CV_PARSE
    CV_PARSE --> TAXONOMY

    TAXONOMY --> SKILL_GAP

    subgraph Phase2["🔍 Phase 2: Skill Matching"]
        SKILL_GAP[/"Skill Gap Agent<br/>compares CV vs JD<br/>overall_match_score: 0-100"/]
        CHECK{Match ≥<br/>minimum %?}
    end

    SKILL_GAP --> CHECK
    CHECK -->|No| REJECTED([❌ Candidate Rejected<br/>Below minimum threshold])
    CHECK -->|Yes| PLAN

    subgraph Phase3["📋 Phase 3: Interview Planning"]
        PLAN[/"Enhanced Interview Planner"/]
        TEMPLATES[(Question Templates<br/>mandatory questions)]
        BANK[(Question Bank<br/>ChromaDB semantic search)]
        GENERATE[/"Generate new questions<br/>only for gaps"/]
        COMPOSE[/"Compose final set<br/>deduplicate + order"/]
    end

    TEMPLATES --> PLAN
    BANK --> PLAN
    PLAN --> GENERATE
    GENERATE --> COMPOSE

    COMPOSE --> INTERVIEW

    subgraph Phase4["🎙️ Phase 4: Voice Interview"]
        INTERVIEW[/"Adaptive Interview Agent<br/>real-time voice conversation"/]
        DECISION{Agent<br/>Decision}
        FOLLOW[Ask Follow-up<br/>max 1 per question]
        NEXT[Move to Next Topic]
        HARDER[Increase Difficulty]
        EASIER[Decrease Difficulty]
    end

    INTERVIEW --> DECISION
    DECISION -->|Strong answer| FOLLOW
    DECISION -->|Adequate / Can't answer| NEXT
    DECISION -->|Excellent| HARDER
    DECISION -->|Struggled| EASIER
    FOLLOW --> NEXT
    NEXT --> MORE{More<br/>questions?}
    HARDER --> MORE
    EASIER --> MORE
    MORE -->|Yes| INTERVIEW
    MORE -->|No| EVAL

    subgraph Phase5["📊 Phase 5: Assessment"]
        EVAL[/"Evaluation Agent<br/>6-dimension scoring per answer"/]
        ENG[/"English Evaluator<br/>5-dimension communication score"/]
        REPORT[/"Reporting Agent<br/>final structured report"/]
    end

    EVAL --> REPORT
    ENG --> REPORT

    REPORT --> DONE([✅ Report Ready<br/>Recruiter reviews])

    style Phase1 fill:#0d1b2a,stroke:#3b82f6
    style Phase2 fill:#0d1b2a,stroke:#f59e0b
    style Phase3 fill:#0d1b2a,stroke:#8b5cf6
    style Phase4 fill:#0d1b2a,stroke:#10b981
    style Phase5 fill:#0d1b2a,stroke:#ef4444
    style REJECTED fill:#450a0a,stroke:#ef4444,color:#fca5a5
    style DONE fill:#052e16,stroke:#10b981,color:#86efac
```

---

## 3. Real-Time Voice Interview Architecture

```mermaid
sequenceDiagram
    participant C as 🎤 Candidate
    participant F as 🖥️ Frontend
    participant WS as ⚡ WebSocket
    participant STT as 🔊 Deepgram STT
    participant AG as 🧠 Adaptive Agent
    participant TTS as 🗣️ ElevenLabs TTS
    participant DB as 💾 PostgreSQL

    Note over C,DB: Connection Phase
    F->>WS: Connect WebSocket
    F->>WS: {"type": "auth", "token": "jwt..."}
    WS->>WS: Validate JWT + verify ownership
    WS->>DB: Get interview + first question

    Note over C,DB: Interview Loop (repeats per question)
    WS->>TTS: Synthesize question text
    TTS-->>WS: Audio (base64 MP3)
    WS-->>F: {"type": "audio", "data": "..."}
    F->>C: 🔊 AI speaks question<br/>📝 Text appears word-by-word

    Note over C,F: Candidate responds
    C->>F: 🎤 Speaks answer
    F->>WS: {"type": "audio", "data": "base64 chunks"}
    F->>WS: {"type": "end_speech"}

    Note over WS,AG: Processing
    WS->>STT: Audio bytes
    STT-->>WS: Transcript text
    WS->>AG: Evaluate answer + decide
    AG->>AG: Score (0-100)<br/>Decision: follow_up / next / harder
    AG-->>WS: Decision + next question

    WS->>DB: Save answer + evaluation
    WS->>TTS: Synthesize next question
    TTS-->>WS: Audio
    WS-->>F: Response audio + text
    F->>C: 🔊 AI asks next question

    Note over C,DB: Completion
    WS->>DB: Status → completed
    WS-->>F: {"type": "interview_complete"}
    WS->>AG: Generate report (parallel)
    AG->>DB: Save report
```

---

## 4. Question Composition Pipeline

```mermaid
flowchart LR
    subgraph Sources["Question Sources"]
        T[/"🏷️ Templates<br/>(mandatory, always included)<br/>Soft Skills, Behavioral,<br/>Leadership, Cultural Fit"/]
        B[/"📚 Question Bank<br/>(ChromaDB vector search)<br/>similarity ≥ 0.60<br/>human-approved priority"/]
        G[/"🤖 AI Generated<br/>(only for remaining gaps)<br/>JD-driven: 60%<br/>CV-driven: 40%"/]
    end

    subgraph Compose["Composition Engine"]
        D[Deduplicate<br/>semantic similarity check]
        O[Order naturally<br/>intro → technical → gaps<br/>→ problem-solving → closing]
        V[Validate<br/>no discriminatory content<br/>duration 15-90 min]
    end

    subgraph Output["Final Interview Plan"]
        Q1[Q1: Template - Cultural Fit]
        Q2[Q2: Template - Behavioral]
        Q3[Q3: Bank - Technical]
        Q4[Q4: Generated - Skill Gap]
        Q5[Q5: Generated - Architecture]
        QN[...]
    end

    T --> D
    B --> D
    G --> D
    D --> O
    O --> V
    V --> Q1
    V --> Q2
    V --> Q3
    V --> Q4
    V --> Q5
    V --> QN

    style Sources fill:#1e293b,stroke:#6366f1
    style Compose fill:#1e293b,stroke:#f59e0b
    style Output fill:#1e293b,stroke:#10b981
```

---

## 5. Scoring & Report Structure

```mermaid
graph TB
    subgraph PerAnswer["Per-Answer Scoring (6 Dimensions)"]
        TA[Technical Accuracy<br/>0-100]
        DK[Depth of Knowledge<br/>0-100]
        PS[Problem Solving<br/>0-100]
        CM[Communication<br/>0-100]
        RL[Relevance<br/>0-100]
        EV[Experience Validation<br/>0-100]
    end

    subgraph English["English Communication (5 Weighted)"]
        CL[Clarity — 25%]
        TV[Tech Vocabulary — 25%]
        CO[Comprehension — 25%]
        FL[Fluency — 15%]
        GR[Grammar — 10%]
    end

    subgraph Report["📊 Final Report"]
        OMS[Overall Match Score<br/>0-100]
        TS[Technical Score<br/>0-100]
        PSS[Problem Solving Score<br/>0-100]
        CSS[Communication Score<br/>0-100]
        SKL[Per-Skill Evidence<br/>with confidence 0-1.0]
        STR[Strengths]
        GAP[Knowledge Gaps]
        REC{Recommendation}
    end

    PerAnswer --> OMS
    PerAnswer --> TS
    PerAnswer --> PSS
    English --> CSS
    PerAnswer --> SKL

    REC -->|≥80| SM[🟢 Strong Match]
    REC -->|60-79| M[🔵 Match]
    REC -->|40-59| FV[🟡 Further Validation]
    REC -->|<40| NR[🔴 Not Recommended]

    style PerAnswer fill:#1e293b,stroke:#3b82f6
    style English fill:#1e293b,stroke:#8b5cf6
    style Report fill:#0f172a,stroke:#10b981
```

---

## 6. User Journey Map

```mermaid
journey
    title Recruiter + Candidate Journey
    section Recruiter Setup
      Create interview: 5: Recruiter
      Paste Greenhouse URL: 5: Recruiter
      System extracts JD: 5: System
      Add candidate by email: 5: Recruiter
      Configure (questions, min match, voice): 4: Recruiter
    section Candidate Experience
      Receives credentials: 3: Candidate
      Logs in: 4: Candidate
      Views job description: 4: Candidate
      Uploads CV: 4: Candidate
      System analyzes match: 5: System
      Match check (pass/fail): 5: System
    section Voice Interview
      Clicks Start Interview: 5: Candidate
      Hears AI question (orb animates): 5: Candidate
      Speaks answer: 4: Candidate
      AI adapts difficulty: 5: System
      Repeats for all questions: 4: Candidate
      Interview completes: 5: System
    section Report
      Report auto-generated: 5: System
      Recruiter reviews scores: 5: Recruiter
      Evidence-based decision: 5: Recruiter
```

---

## How to Generate Visuals

### Option 1: Mermaid Live Editor (fastest)
1. Go to https://mermaid.live
2. Paste any diagram code above
3. Export as PNG or SVG (use dark theme for presentation)

### Option 2: VS Code
1. Install "Mermaid Markdown" extension
2. Open this file → diagrams render inline

### Option 3: CLI
```bash
npm install -g @mermaid-js/mermaid-cli
mmdc -i architecture-diagram.md -o diagram.png -t dark
```

---

## Presentation Tips

For the hackathon presentation, use these diagrams in this order:

1. **Slide: Architecture** → Use Diagram 1 (High-Level System Architecture)
2. **Slide: How It Works** → Use Diagram 2 (8-Agent Pipeline Flow)
3. **Slide: Voice Interview** → Use Diagram 3 (Real-Time Sequence)
4. **Slide: Question Intelligence** → Use Diagram 4 (Composition Pipeline)
5. **Slide: Scoring** → Use Diagram 5 (Report Structure)

The diagrams are designed to be self-explanatory for reviewers who haven't seen the system before.
