"""PDF document parser implementation."""

import io

from PyPDF2 import PdfReader

from app.application.interfaces import DocumentParser
from app.core.logging import get_logger

logger = get_logger(__name__)

SUPPORTED_TYPES = {"application/pdf"}


class PDFDocumentParser(DocumentParser):
    """PDF document parser using PyPDF2."""

    async def parse(self, file_content: bytes, filename: str, content_type: str) -> str:
        """Parse PDF content and return normalized text."""
        if not self.supports(content_type):
            raise ValueError(f"Unsupported file type: {content_type}. Only PDF is supported.")

        if len(file_content) == 0:
            raise ValueError("Empty document uploaded.")

        try:
            reader = PdfReader(io.BytesIO(file_content))
            text_parts = []

            for page_num, page in enumerate(reader.pages):
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text.strip())

            full_text = "\n\n".join(text_parts)

            if not full_text.strip():
                raise ValueError("No text content could be extracted from the PDF.")

            # Normalize whitespace
            from app.core.security import sanitize_text
            normalized = sanitize_text(full_text)
            logger.info(
                "pdf_parsed",
                filename=filename,
                pages=len(reader.pages),
                text_length=len(normalized),
            )
            return normalized

        except ValueError:
            raise
        except Exception as e:
            logger.error("pdf_parse_error", filename=filename, error=str(e))
            raise ValueError(f"Failed to process PDF: {str(e)}")

    def supports(self, content_type: str) -> bool:
        """Check if the content type is supported."""
        return content_type in SUPPORTED_TYPES
