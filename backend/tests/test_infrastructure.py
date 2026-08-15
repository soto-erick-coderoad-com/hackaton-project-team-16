"""Tests for infrastructure implementations."""

import pytest
from unittest.mock import MagicMock, patch

from app.infrastructure.vector_store.chroma_provider import _sanitize_collection_name, ChromaVectorStore
from app.infrastructure.observability.local_provider import LocalObservabilityProvider


class TestCollectionNameSanitization:
    """Test ChromaDB collection name sanitization."""

    def test_uuid_based_name(self):
        result = _sanitize_collection_name("interview_550e8400-e29b-41d4-a716-446655440000")
        assert result.isascii()
        assert len(result) >= 3
        assert len(result) <= 63
        assert result[0].isalpha()

    def test_short_name(self):
        result = _sanitize_collection_name("ab")
        assert len(result) >= 3

    def test_special_characters(self):
        result = _sanitize_collection_name("my collection! @#$")
        assert all(c.isalnum() or c in ("_", "-") for c in result)

    def test_starts_with_number(self):
        result = _sanitize_collection_name("123abc")
        assert result[0].isalpha()

    def test_long_name_truncated(self):
        long_name = "a" * 100
        result = _sanitize_collection_name(long_name)
        assert len(result) <= 63


class TestLocalObservabilityProvider:
    """Test local observability fallback."""

    def test_trace_returns_dict(self):
        provider = LocalObservabilityProvider()
        result = provider.trace("test_trace", {"key": "value"})
        assert result["name"] == "test_trace"

    def test_span_returns_dict(self):
        provider = LocalObservabilityProvider()
        result = provider.span("test_span", trace_id="abc123")
        assert result["name"] == "test_span"
        assert result["trace_id"] == "abc123"

    def test_log_generation_does_not_raise(self):
        provider = LocalObservabilityProvider()
        # Should not raise
        provider.log_generation(
            name="test",
            model="gemini",
            input_data={"prompt": "hello"},
            output_data={"response": "world"},
            metadata={"agent": "TestAgent"},
        )


class TestChromaVectorStore:
    """Test ChromaDB vector store with mocked client."""

    @pytest.mark.asyncio
    async def test_search_returns_empty_on_connection_failure(self):
        """Search should return empty list when ChromaDB is unavailable."""
        from app.core.config import Settings
        settings = MagicMock(spec=Settings)
        settings.chroma_url = "http://nonexistent:9999"

        store = ChromaVectorStore(settings)
        result = await store.search("test_collection", "query")
        assert result == []

    @pytest.mark.asyncio
    async def test_add_documents_graceful_on_failure(self):
        """Adding documents should not raise when ChromaDB is unavailable."""
        from app.core.config import Settings
        settings = MagicMock(spec=Settings)
        settings.chroma_url = "http://nonexistent:9999"

        store = ChromaVectorStore(settings)
        # Should not raise
        await store.add_documents(
            collection="test",
            documents=["doc1"],
            metadatas=[{"type": "test"}],
            ids=["id1"],
        )
