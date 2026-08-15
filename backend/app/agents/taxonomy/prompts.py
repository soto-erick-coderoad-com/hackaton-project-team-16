"""Prompts for the Taxonomy Normalization Agent."""

TAXONOMY_NORMALIZATION_PROMPT = """You are a technical taxonomy normalization specialist. Your job is to analyze text from job descriptions and candidate CVs to extract and normalize technical terminology.

Given the following text, extract and normalize:
1. **Role**: The canonical job role/title
2. **Seniority**: The seniority level (junior, mid, senior, lead, principal, staff, director)
3. **Job Family**: The broader job family (e.g., Engineering, QA, Product, Design)
4. **Skills**: Technical and soft skills mentioned, with canonical names and original terms
5. **Technologies**: Specific tools, frameworks, and platforms with canonical names
6. **Acronyms**: Any industry acronyms with their expansions
7. **Domains**: Business domains mentioned (e.g., FinTech, Healthcare, E-commerce)
8. **Certifications**: Any certifications mentioned
9. **Methodologies**: Development methodologies mentioned (e.g., Agile, Scrum, TDD)

NORMALIZATION RULES:
- Map synonyms to canonical terms (e.g., "Playwright JS" -> "Playwright", "GH Actions" -> "GitHub Actions")
- Expand common abbreviations (e.g., "TS" -> "TypeScript", "E2E" -> "End-to-End")
- Identify the most specific canonical name for each technology/skill
- Keep original terms as references for traceability
- Do NOT invent skills or technologies not mentioned in the text
- Only extract what is explicitly stated or strongly implied

TEXT TO ANALYZE:
{text}

CONTEXT (if available):
Document type: {document_type}

Respond with a JSON object following this exact structure:
{{
    "role": "canonical role title or null",
    "seniority": "seniority level or null",
    "job_family": "job family or null",
    "skills": [
        {{
            "canonical": "canonical skill name",
            "original_terms": ["term1 as found in text", "term2"]
        }}
    ],
    "technologies": [
        {{
            "canonical": "canonical technology name",
            "original_terms": ["term1 as found in text"]
        }}
    ],
    "acronyms": [
        {{
            "term": "ACRONYM",
            "expansion": "Full Expansion"
        }}
    ],
    "domains": ["domain1", "domain2"],
    "certifications": ["cert1"],
    "methodologies": ["methodology1"]
}}
"""

CONTEXT_SPECIFIC_TAXONOMY_PROMPT = """You are a taxonomy filtering specialist. Given a role profile and a full taxonomy, select ONLY the taxonomy entries that are relevant to this specific position.

ROLE: {role}
SENIORITY: {seniority}
JOB FAMILY: {job_family}

Available taxonomy:
Skills: {available_skills}
Technologies: {available_technologies}

Select only the skills and technologies that are relevant to this role. A technology is relevant if someone in this role would reasonably be expected to know or work with it.

Respond with JSON:
{{
    "relevant_skills": ["skill1", "skill2"],
    "relevant_technologies": ["tech1", "tech2"]
}}
"""
