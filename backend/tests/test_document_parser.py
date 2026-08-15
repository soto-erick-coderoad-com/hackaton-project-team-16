"""Tests for document parser."""

import pytest

from app.infrastructure.document.pdf_parser import PDFDocumentParser


@pytest.fixture
def parser():
    return PDFDocumentParser()


def test_supports_pdf(parser):
    assert parser.supports("application/pdf") is True


def test_does_not_support_docx(parser):
    assert parser.supports("application/vnd.openxmlformats-officedocument.wordprocessingml.document") is False


@pytest.mark.asyncio
async def test_rejects_empty_document(parser):
    with pytest.raises(ValueError, match="Empty document"):
        await parser.parse(b"", "test.pdf", "application/pdf")


@pytest.mark.asyncio
async def test_rejects_unsupported_type(parser):
    with pytest.raises(ValueError, match="Unsupported file type"):
        await parser.parse(b"content", "test.docx", "application/msword")
