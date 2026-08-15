# AI Technical Interview Agent

Imagina que pudieras tener un entrevistador tecnico disponible 24/7 que conoce tu empresa, entiende cada CV, y hace preguntas inteligentes adaptadas a cada candidato. Eso es lo que hace esta plataforma.

---

## El Problema

Entrevistar candidatos tecnicos es caro y lento:

- Un ingeniero senior gasta 4-6 horas por candidato entre preparacion, entrevista y evaluacion
- Las preguntas genericas no revelan si el candidato realmente sabe lo que dice en su CV
- No hay consistencia entre entrevistadores
- Los reportes son subjetivos

## La Solucion

Un agente de IA que:

1. **Lee la descripcion del puesto** y entiende que skills se necesitan
2. **Lee el CV del candidato** y detecta que cosas necesitan verificarse
3. **Genera preguntas personalizadas** enfocadas en las areas dudosas
4. **Entrevista por voz en tiempo real** — el candidato habla y el AI escucha, piensa, y responde
5. **Se adapta** — si el candidato responde bien, profundiza. Si no sabe, cambia de tema.
6. **Genera un reporte** con evidencia concreta de lo que el candidato demostro (y lo que no)

---

## Como Funciona (Version Simple)

```
RECRUITER                          AI                              CANDIDATO
    │                               │                                  │
    │── Pega URL del puesto ──────▶│                                  │
    │                               │── Analiza el puesto              │
    │── Asigna candidato ─────────▶│                                  │
    │                               │                               ◀──│── Sube su CV
    │                               │── Compara CV vs Puesto           │
    │                               │── Detecta: "dice Kubernetes      │
    │                               │   pero no da detalles" 🤔       │
    │                               │── Genera preguntas               │
    │                               │                               ◀──│── Empieza entrevista
    │                               │                                  │
    │                               │── "Contame sobre tu              │
    │                               │    experiencia con K8s..."    ──▶│
    │                               │                               ◀──│── Responde por voz
    │                               │── Deepgram convierte voz a texto │
    │                               │── Gemini evalua la respuesta     │
    │                               │── "Hmm, quiero saber mas..."     │
    │                               │── ElevenLabs convierte a voz  ──▶│── Escucha la pregunta
    │                               │                                  │
    │                               │   ... (repite hasta terminar)    │
    │                               │                                  │
    │◀── Reporte final ────────────│                                  │
    │    Score: 82/100              │                                  │
    │    Kubernetes: Debil           │                                  │
    │    Playwright: Fuerte         │                                  │
    │    Recomendacion: MATCH       │                                  │
```

---

## Las Partes del Sistema

Piensalo como un equipo de trabajo donde cada uno tiene su rol:

| Quien | Que Hace | Tecnologia |
|-------|----------|-----------|
| Los Oidos | Escucha al candidato y convierte su voz a texto | Deepgram |
| El Cerebro | Piensa, evalua respuestas, decide que preguntar | Google Gemini |
| La Voz | Habla las preguntas en voz natural | ElevenLabs |
| La Memoria | Recuerda todo lo que se dijo y los scores | PostgreSQL |
| El Detective | Busca informacion relevante del CV/puesto | ChromaDB |
| El Auditor | Registra todo lo que hizo la IA (para transparencia) | Langfuse |

---

## Tres Tipos de Usuario

### Admin (el jefe de la plataforma)
- Crea cuentas para reclutadores y candidatos
- Ve estadisticas generales
- Puede ver todo

### Recruiter (el que contrata)
- Crea entrevistas
- Pega el link del puesto de Greenhouse
- Asigna candidatos
- Ve los reportes finales con scores y evidencia

### Candidato (el entrevistado)
- Ve la descripcion del puesto
- Sube su CV
- Hace la entrevista por voz con el AI
- **Nunca ve**: las preguntas futuras, los criterios de evaluacion, ni el reporte del recruiter

---

## Lo Que Lo Hace Diferente

### No es un chatbot

Un chatbot hace preguntas genericas. Este sistema:

- **Sabe que pide el puesto** (lee el job description completo)
- **Sabe que dice el candidato** (analiza el CV)
- **Detecta inconsistencias** ("dice que sabe Kubernetes pero no da detalles")
- **Pregunta sobre eso especificamente** ("Contame sobre la arquitectura K8s que diseñaste")
- **Evalua si la respuesta demuestra experiencia real** o conocimiento superficial

### Preguntas adaptivas

Si preguntas algo y el candidato responde excelente → la IA sube la dificultad.
Si el candidato no sabe → la IA cambia de tema sin perder tiempo.
Si la respuesta es ambigua → la IA pide que elabore.

### Seguridad de las preguntas

El candidato **nunca** ve las preguntas que vienen. Solo recibe una pregunta a la vez. No puede ver:
- Que skills se estan evaluando
- Que espera la IA como "buena respuesta"
- Su score durante la entrevista
- El reporte final

---

## Como Levantar el Proyecto

### Necesitas

- Python 3.9 o mas nuevo
- Node.js 18 o mas nuevo
- PostgreSQL (base de datos)
- Cuentas en: Google AI (Gemini), Deepgram, ElevenLabs

### Pasos

**1. Base de datos:**
```bash
createdb interview_agent
```

**2. Backend (la logica del servidor):**
```bash
cd backend
python -m venv venv
./venv/bin/pip install -r requirements.txt
# Edita .env con tus API keys
./venv/bin/alembic upgrade head
./venv/bin/uvicorn app.main:app --port 8000 --reload
```

**3. Frontend (la interfaz web):**
```bash
cd frontend
npm install
npx next dev --port 3000
```

**4. Crear usuario admin:**
```bash
curl -X POST http://localhost:8000/api/v1/auth/seed-admin
# Te da: admin@interviewai.com / admin123
```

**5. Abrir:** http://localhost:3000

---

## Demo Paso a Paso

1. Entra como admin → crea un recruiter y un candidato
2. Entra como recruiter → crea entrevista → pega URL de Greenhouse → asigna al candidato
3. Entra como candidato → ve el puesto → sube CV → espera que la IA prepare las preguntas
4. Click "Start Voice Interview" → habla tus respuestas → la IA te pregunta en voz
5. Termina la entrevista → entra como recruiter → ve el reporte con scores y evidencia

---

## Estructura del Proyecto

```
hackaton-project/
│
├── backend/          ← El servidor (Python/FastAPI)
│   ├── app/
│   │   ├── agents/       ← Los "cerebros" de IA (7 agentes especializados)
│   │   ├── api/          ← Los endpoints (URLs que el frontend llama)
│   │   ├── core/         ← Configuracion, autenticacion, seguridad
│   │   ├── domain/       ← Reglas de negocio, estados de la entrevista
│   │   └── infrastructure/ ← Conexiones a servicios externos
│   └── tests/        ← 109 tests automatizados
│
├── frontend/         ← La interfaz web (Next.js/React)
│   └── src/
│       ├── app/          ← Las paginas (login, admin, recruiter, candidato)
│       ├── components/   ← Piezas reutilizables de UI
│       └── lib/          ← Logica compartida (API calls, auth)
│
├── README.md         ← Este archivo
├── HOW_IT_WORKS.md   ← Explicacion tecnica detallada
├── ARCHITECTURE.md   ← Diagrama de arquitectura
└── .env.example      ← Template de configuracion
```

---

## Variables de Entorno Importantes

```env
GEMINI_API_KEY=          # Para que la IA piense (obligatorio)
DEEPGRAM_API_KEY=        # Para que escuche voz (opcional - tiene mock)
ELEVENLABS_API_KEY=      # Para que hable (opcional - tiene mock)
DATABASE_URL=            # Conexion a PostgreSQL
```

Si no tienes Deepgram o ElevenLabs, el sistema funciona igual pero con providers "mock" (simulados). La logica es identica, solo cambia de donde viene el audio.

---

## Nota sobre IA Responsable

- Esto es una **herramienta de apoyo**, no reemplaza al humano que decide
- La evaluacion de ingles **no penaliza** acento, pronunciacion ni idioma nativo
- Solo evalua skills relevantes al puesto
- Todos los reportes incluyen un disclaimer
- La decision final de contratar siempre es humana

---

## Tecnologias

| Para que | Que usamos |
|----------|-----------|
| Interfaz web | Next.js 14 + React + TailwindCSS |
| Servidor | FastAPI (Python) |
| IA / Razonamiento | Google Gemini 2.5 Flash |
| Voz → Texto | Deepgram Nova-2 |
| Texto → Voz | ElevenLabs |
| Base de datos | PostgreSQL |
| Busqueda semantica | ChromaDB |
| Observabilidad | Langfuse |
| Autenticacion | JWT + bcrypt |
| Job descriptions | Greenhouse (web scraping) |

---

*Proyecto para el Agentic AI Hackathon 2026*
