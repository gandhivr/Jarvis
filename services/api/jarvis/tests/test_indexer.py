"""Unit and Integration Tests for Phase 8: Local Semantic RAG."""

import pytest
import numpy as np
from unittest.mock import AsyncMock, MagicMock, patch
from pathlib import Path
from datetime import datetime, timezone

from jarvis.services.indexer import CodebaseIndexerService
from jarvis.db.models import CodebaseChunk, new_id


class TestCodebaseChunking:
    """Test text splitting logic."""

    def test_chunk_text_small(self):
        indexer = CodebaseIndexerService()
        text = "Hello world"
        chunks = indexer.chunk_text(text, chunk_size=20, overlap=5)
        assert chunks == ["Hello world"]

    def test_chunk_text_splitting(self):
        indexer = CodebaseIndexerService()
        # chunk size 10, overlap 2
        text = "abcdefghijkl"
        # chunks:
        # 1. 0 to 10: "abcdefghij" (len 10)
        # 2. next starts at 10 - 2 = 8: "ijkl"
        chunks = indexer.chunk_text(text, chunk_size=10, overlap=2)
        assert len(chunks) == 2
        assert chunks[0] == "abcdefghij"
        assert chunks[1] == "ijkl"


@pytest.mark.asyncio
class TestWorkspaceIndexing:
    """Test workspace crawler and incremental indexing updates."""

    @patch("jarvis.services.indexer.LLMService")
    async def test_indexing_skips_when_disabled(self, mock_llm_class):
        indexer = CodebaseIndexerService()
        indexer.settings.enable_codebase_rag = False
        
        session = AsyncMock()
        await indexer.index_workspace(session)
        
        # Should not query database or call index files
        session.execute.assert_not_called()

    @patch("jarvis.services.indexer.LLMService")
    async def test_chunk_deletion(self, mock_llm_class):
        indexer = CodebaseIndexerService()
        indexer.settings.enable_codebase_rag = True
        
        session = AsyncMock()
        await indexer.delete_file_chunks(session, "D:\\jarvis\\test.py")
        
        # Ensure database delete operation was sent
        session.execute.assert_called_once()
        session.flush.assert_called_once()

    @patch("jarvis.services.indexer.LLMService")
    async def test_file_indexing_workflow(self, mock_llm_class):
        # Setup mocks
        mock_llm = mock_llm_class.return_value
        mock_llm.generate_embeddings = AsyncMock(return_value=[[0.1, 0.2, 0.3]])

        indexer = CodebaseIndexerService()
        indexer.settings.enable_codebase_rag = True

        session = AsyncMock()

        # Mock Path.read_text and Path.is_file
        with (
            patch("pathlib.Path.is_file", return_value=True),
            patch("pathlib.Path.read_text", return_value="print('hello')"),
        ):
            await indexer._index_file(session, "D:\\jarvis\\test.py", 123456.7)

        # Assertions
        # 1. Deletes old chunks first
        # 2. Inserts new chunk with serialized numpy bytes
        assert session.add.call_count == 1
        added_chunk = session.add.call_args[0][0]
        assert added_chunk.file_path == "D:\\jarvis\\test.py"
        assert added_chunk.content == "print('hello')"
        assert added_chunk.file_mtime == 123456.7
        
        # Verify embedding decoding matches float array
        embedding_floats = np.frombuffer(added_chunk.embedding, dtype=np.float32)
        assert np.allclose(embedding_floats, [0.1, 0.2, 0.3])


@pytest.mark.asyncio
class TestVectorSimilaritySearch:
    """Test NumPy-based vectorized cosine similarity search."""

    @patch("jarvis.services.indexer.LLMService")
    async def test_search_similarity_math(self, mock_llm_class):
        mock_llm = mock_llm_class.return_value
        # Query embedding vector: [1.0, 0.0]
        mock_llm.generate_embeddings = AsyncMock(return_value=[[1.0, 0.0]])

        indexer = CodebaseIndexerService()
        indexer.settings.enable_codebase_rag = True

        # Create mock database chunks
        # Chunk 1 vector: [1.0, 0.0] (perfect match, cosine = 1.0)
        c1 = CodebaseChunk(
            id=new_id(),
            file_path="D:\\jarvis\\a.py",
            chunk_index=0,
            content="match content",
            embedding=np.array([1.0, 0.0], dtype=np.float32).tobytes(),
            file_mtime=1.0
        )
        # Chunk 2 vector: [0.0, 1.0] (orthogonal, cosine = 0.0)
        c2 = CodebaseChunk(
            id=new_id(),
            file_path="D:\\jarvis\\b.py",
            chunk_index=0,
            content="other content",
            embedding=np.array([0.0, 1.0], dtype=np.float32).tobytes(),
            file_mtime=1.0
        )

        # Mock database session execution returning these chunks
        session = AsyncMock()
        scalar_result = MagicMock()
        scalar_result.scalars.return_value.all.return_value = [c1, c2]
        session.execute = AsyncMock(return_value=scalar_result)

        # Perform search
        hits = await indexer.search_codebase(session, "test query", top_k=2)

        # Assertions
        # Perfect match should be returned first with similarity close to 1.0
        # Orthogonal match should be filtered out (similarity = 0.0 < 0.1 threshold)
        assert len(hits) == 1
        assert hits[0]["file_path"] == "D:\\jarvis\\a.py"
        assert hits[0]["content"] == "match content"
        assert abs(hits[0]["similarity"] - 1.0) < 1e-5


@pytest.mark.asyncio
class TestOrchestratorRagIntegration:
    """Test process_coderag_query endpoint execution."""

    def _make_orchestrator(self):
        from jarvis.services.orchestrator import ConversationOrchestrator

        with (
            patch("jarvis.services.orchestrator.AutomationService"),
            patch("jarvis.services.orchestrator.LLMService"),
            patch("jarvis.services.orchestrator.MemoryService"),
            patch("jarvis.services.orchestrator.CoderService"),
            patch("jarvis.services.orchestrator.MultiAgentService"),
            patch("jarvis.services.orchestrator.ExternalCalendarService"),
            patch("jarvis.services.vision.VisionService"),
        ):
            svc = ConversationOrchestrator.__new__(ConversationOrchestrator)
            return svc

    async def test_process_coderag_query_empty(self):
        svc = self._make_orchestrator()
        session = AsyncMock()

        # Mock indexer search to return no hits
        mock_indexer = MagicMock()
        mock_indexer.search_codebase = AsyncMock(return_value=[])

        with patch("jarvis.services.indexer.CodebaseIndexerService", return_value=mock_indexer):
            res = await svc.process_coderag_query(session, "query")

        assert res["ok"] is True
        assert res["action"] == "search_codebase_rag"
        assert len(res["hits"]) == 0
        assert "no matching code snippets" in res["summary"].lower()

    async def test_process_coderag_query_hits(self):
        svc = self._make_orchestrator()
        session = AsyncMock()

        # Mock indexer search to return 1 hit
        mock_indexer = MagicMock()
        mock_indexer.workspace = Path("D:\\jarvis")
        mock_indexer.search_codebase = AsyncMock(return_value=[
            {
                "file_path": "D:\\jarvis\\services\\api\\test.py",
                "chunk_index": 0,
                "content": "def test(): pass",
                "similarity": 0.85
            }
        ])

        with patch("jarvis.services.indexer.CodebaseIndexerService", return_value=mock_indexer):
            res = await svc.process_coderag_query(session, "query")

        assert res["ok"] is True
        assert len(res["hits"]) == 1
        assert res["hits"][0]["similarity"] == 0.85
        assert "test.py" in res["summary"]
        assert "def test(): pass" in res["summary"]
