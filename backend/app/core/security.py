"""Security utilities and file validation."""

from __future__ import annotations

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)

# PDF magic bytes
PDF_MAGIC_BYTES = b"%PDF"

# Allowed content types for upload
ALLOWED_CONTENT_TYPES = {"application/pdf"}


def validate_file_upload(
    content: bytes,
    filename: str,
    content_type: str | None,
) -> None:
    """Validate an uploaded file for security and compatibility.

    Raises ValueError if validation fails.
    """
    settings = get_settings()

    # Check empty file
    if len(content) == 0:
        raise ValueError("Empty file uploaded.")

    # Check file size
    if len(content) > settings.max_upload_size_bytes:
        raise ValueError(
            f"File exceeds maximum size of {settings.max_upload_size_mb}MB."
        )

    # Check content type
    if content_type and content_type not in ALLOWED_CONTENT_TYPES:
        raise ValueError(
            f"Unsupported file type: {content_type}. Only PDF files are accepted."
        )

    # Verify PDF magic bytes (content sniffing defense)
    if not content[:4].startswith(PDF_MAGIC_BYTES):
        raise ValueError(
            "File does not appear to be a valid PDF. "
            "Please upload a valid PDF document."
        )

    # Check filename extension
    if filename and not filename.lower().endswith(".pdf"):
        raise ValueError("Only .pdf files are accepted.")

    logger.info(
        "file_validation_passed",
        filename=filename,
        content_type=content_type,
        size_bytes=len(content),
    )


def sanitize_text(text: str) -> str:
    """Basic sanitization of extracted document text.

    Removes potentially dangerous content while preserving useful text.
    """
    if not text:
        return ""

    # Remove null bytes
    sanitized = text.replace("\x00", "")

    # Remove excessive whitespace but preserve structure
    lines = sanitized.split("\n")
    cleaned_lines = [line.strip() for line in lines if line.strip()]
    sanitized = "\n".join(cleaned_lines)

    # Limit text length to prevent abuse (100KB of text is plenty for a resume/JD)
    max_length = 100_000
    if len(sanitized) > max_length:
        sanitized = sanitized[:max_length]
        logger.warning("text_truncated", original_length=len(text), truncated_to=max_length)

    return sanitized
