"""Tests for file validation security."""

import pytest

from app.core.security import validate_file_upload, sanitize_text


class TestFileValidation:
    def test_rejects_empty_file(self):
        with pytest.raises(ValueError, match="Empty file"):
            validate_file_upload(b"", "test.pdf", "application/pdf")

    def test_rejects_wrong_content_type(self):
        with pytest.raises(ValueError, match="Unsupported file type"):
            validate_file_upload(b"%PDF-content", "test.docx", "application/msword")

    def test_rejects_non_pdf_content(self):
        with pytest.raises(ValueError, match="does not appear to be a valid PDF"):
            validate_file_upload(b"not a pdf file", "test.pdf", "application/pdf")

    def test_rejects_wrong_extension(self):
        with pytest.raises(ValueError, match="Only .pdf files"):
            validate_file_upload(b"%PDF-1.4 content", "test.exe", "application/pdf")

    def test_accepts_valid_pdf(self):
        # Should not raise
        validate_file_upload(b"%PDF-1.4 valid content", "resume.pdf", "application/pdf")

    def test_rejects_oversized_file(self):
        # Create a file larger than the default 10MB limit
        large_content = b"%PDF" + b"x" * (11 * 1024 * 1024)
        with pytest.raises(ValueError, match="exceeds maximum size"):
            validate_file_upload(large_content, "big.pdf", "application/pdf")


class TestSanitizeText:
    def test_removes_null_bytes(self):
        result = sanitize_text("hello\x00world")
        assert "\x00" not in result
        assert "hello" in result

    def test_strips_empty_lines(self):
        result = sanitize_text("line1\n\n\n\nline2")
        assert result == "line1\nline2"

    def test_truncates_long_text(self):
        long_text = "a" * 200_000
        result = sanitize_text(long_text)
        assert len(result) == 100_000

    def test_handles_empty_string(self):
        assert sanitize_text("") == ""

    def test_handles_none_like_empty(self):
        assert sanitize_text("") == ""
