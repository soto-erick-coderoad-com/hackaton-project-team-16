"""ChromaDB vector store implementation for semantic retrieval during interviews."""

from __future__ import annotations

import re
from typing import Any

from app.application.interfaces import VectorStore
from app.core.config import Settings
from app.core.logging import get_logger

logger = get_logger(__name__)


def _sanitize_collection_name(name: str) -> str:
    """Sanitize collection name for ChromaDB compatibility.

    ChromaDB requires: 3-63 chars, starts/ends with alphanumeric,
    only contains alphanumeric, underscores, or hyphens.
    """
    # Replace non-alphanumeric (except - and _) with underscore
    sanitized = re.sub(r"[^a-zA-Z0-9_-]", "_", name)
    # Ensure starts with letter
    if sanitized and not sanitized[0].isalpha():
        sanitized = "col_" + sanitized
    # Truncate to 63 chars
    sanitized = sanitized[:63]
    # Ensure minimum length
    if len(sanitized) < 3:
        sanitized = sanitized + "_collection"
    return sanitized


class ChromaVectorStore(VectorStore):
    """ChromaDB-based vector store for semantic search.

    Used during interviews to retrieve relevant context from:
    - Resume content (for experience validation)
    - Job description (for requirement alignment)

    Gracefully degrades if ChromaDB is unavailable - the application
    continues to function without RAG context.
    """

    def __init__(self, settings: Settings):
        self._url = settings.chroma_url
        self._client = None
        self._available = False

    def _get_client(self):
        """Lazy initialization of ChromaDB client."""
        if self._client is None:
            try:
                import chromadb
                # Parse host and port from URL
                url = self._url.replace("http://", "").replace("https://", "")
                parts = url.split(":")
                host = parts[0] if parts else "localhost"
                port = int(parts[1]) if len(parts) > 1 else 8000

                self._client = chromadb.HttpClient(host=host, port=port)
                # Test connection
                self._client.heartbeat()
                self._available = True
                logger.info("chromadb_connected", host=host, port=port)
            except Exception as e:
                logger.warning("chromadb_connection_failed", error=str(e))
                self._available = False
                raise
        return self._client

    async def add_documents(
        self, collection: str, documents: list[str], metadatas: list[dict], ids: list[str]
    ) -> None:
        """Add documents to ChromaDB collection for later retrieval."""
        try:
            client = self._get_client()
            col_name = _sanitize_collection_name(collection)
            col = client.get_or_create_collection(name=col_name)
            col.upsert(documents=documents, metadatas=metadatas, ids=ids)
            logger.info(
                "chromadb_documents_added",
                collection=col_name,
                count=len(documents),
            )
        except Exception as e:
            logger.warning("chromadb_add_failed", collection=collection, error=str(e))

    async def search(
        self, collection: str, query: str, n_results: int = 5
    ) -> list[dict[str, Any]]:
        """Search for semantically similar documents.

        Used during interview to retrieve relevant resume/JD context
        for generating more targeted questions.
        """
        try:
            client = self._get_client()
            col_name = _sanitize_collection_name(collection)
            col = client.get_or_create_collection(name=col_name)
            results = col.query(query_texts=[query], n_results=n_results)

            documents = results.get("documents", [[]])[0]
            metadatas = results.get("metadatas", [[]])[0]
            distances = results.get("distances", [[]])[0]

            return [
                {
                    "document": doc,
                    "metadata": meta,
                    "distance": dist,
                }
                for doc, meta, dist in zip(documents, metadatas, distances)
            ]
        except Exception as e:
            logger.warning("chromadb_search_failed", collection=collection, error=str(e))
            return []

    async def delete(self, collection: str, ids: list[str]) -> None:
        """Delete documents from a collection."""
        try:
            client = self._get_client()
            col_name = _sanitize_collection_name(collection)
            col = client.get_or_create_collection(name=col_name)
            col.delete(ids=ids)
            logger.info("chromadb_documents_deleted", collection=col_name, count=len(ids))
        except Exception as e:
            logger.warning("chromadb_delete_failed", collection=collection, error=str(e))
