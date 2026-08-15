# API Documentation

Base URL: `http://localhost:8000/api/v1`

## Health

### GET /health
Check service health and configuration status.

**Response:**
```json
{
  "status": "ok",
  "environment": "development",
  "services": {
    "gemini": "mock_mode",
    "elevenlabs": "mock_mode",
    "langfuse": "local_logging"
  }
}
```

## Interviews

### POST /interviews
Create a new interview.

**Request:**
```json
{ "title": "Senior QA Engineer - Alex Rodriguez" }
```

### GET /interviews
List all interviews.

### GET /interviews/{id}
Get interview details including profiles and analysis.

### POST /interviews/{id}/job-description
Upload job description PDF.
- Content-Type: multipart/form-data
- Field: `file`

### POST /interviews/{id}/candidate-resume
Upload candidate resume PDF.
- Content-Type: multipart/form-data
- Field: `file`

### POST /interviews/{id}/analyze
Run candidate and skill gap analysis.

### GET /interviews/{id}/analysis
Get analysis results.

### POST /interviews/{id}/generate-plan
Generate personalized interview plan.

### GET /interviews/{id}/plan
Get the interview plan.

### POST /interviews/{id}/start
Start the interview session. Returns first question.

### POST /interviews/{id}/answers
Submit a candidate answer.

**Request:**
```json
{
  "question_id": "q1",
  "answer_text": "My answer...",
  "duration_seconds": 45.2
}
```

### POST /interviews/{id}/next-question
Get the next adaptive question.

### POST /interviews/{id}/complete
Complete interview and generate report.

### GET /interviews/{id}/report
Get the final assessment report.

## Error Responses

All errors follow this format:
```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Human-readable description"
  }
}
```

Error codes:
- `VALIDATION_ERROR` - Invalid input
- `DOCUMENT_PROCESSING_FAILED` - PDF parsing failure
- `FILE_TOO_LARGE` - Upload exceeds limit
- `INTERNAL_ERROR` - Unexpected server error
