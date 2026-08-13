"""Codebase RAG Indexer & Vector Search Service."""

import logging
import asyncio
import numpy as np
from pathlib import Path
from datetime import datetime, timezone
from sqlalchemy import select, delete

from jarvis.core.config import get_settings
from jarvis.db.models import CodebaseChunk, new_id
from jarvis.services.llm import LLMService

logger = logging.getLogger("jarvis.services.indexer")


class CodebaseIndexerService:
    def __init__(self, workspace_path: str = "d:\\jarvis") -> None:
        self.settings = get_settings()
        self.workspace = Path(workspace_path).expanduser().resolve()
        self.llm = LLMService()

    def chunk_text(self, text: str, chunk_size: int = 1200, overlap: int = 200) -> list[str]:
        """Split text into overlapping chunks of a target size."""
        if not text:
            return []
        if len(text) <= chunk_size:
            return [text]
        
        chunks = []
        start = 0
        while start < len(text):
            end = start + chunk_size
            chunks.append(text[start:end])
            start += chunk_size - overlap
        return chunks

    def _get_allowed_extensions(self) -> set[str]:
        ext_str = self.settings.codebase_rag_extensions or ""
        return {ext.strip().lower() for ext in ext_str.split(",") if ext.strip()}

    async def index_workspace(self, session) -> None:
        """Scan the workspace, update modified/new files, and prune deleted files."""
        if not self.settings.enable_codebase_rag:
            logger.info("Codebase RAG is disabled in configuration. Skipping indexing.")
            return

        if not self.workspace.is_dir():
            logger.warning("Workspace path %s is not a directory. Skipping indexing.", self.workspace)
            return

        logger.info("Scanning workspace for codebase indexing: %s", self.workspace)
        allowed_extensions = self._get_allowed_extensions()
        ignored_names = {
            ".git", ".venv", "node_modules", "dist", "build", 
            "__pycache__", ".pytest_cache", ".gemini", "artifacts"
        }

        # 1. Discover all active files in the filesystem
        active_files = {}  # absolute_path_str -> st_mtime
        for ext in allowed_extensions:
            glob_pattern = f"*{ext}" if ext.startswith(".") else f"*.{ext}"
            for path in self.workspace.rglob(glob_pattern):
                try:
                    if any(part in ignored_names for part in path.parts):
                        continue
                    if "brain" in path.parts or ".gemini" in str(path):
                        continue
                    if not path.is_file():
                        continue
                    active_files[str(path)] = path.stat().st_mtime
                except Exception:
                    continue

        # 2. Get existing index metadata from DB
        result = await session.execute(
            select(CodebaseChunk.file_path, CodebaseChunk.file_mtime)
            .group_by(CodebaseChunk.file_path)
        )
        db_files = {row[0]: row[1] for row in result.all()}

        # 3. Identify files to delete, modify, or add
        files_to_delete = [f for f in db_files if f not in active_files]
        files_to_index = []  
        
        for file_path, mtime in active_files.items():
            db_mtime = db_files.get(file_path)
            if db_mtime is None or abs(mtime - db_mtime) > 0.01:
                files_to_index.append((file_path, mtime))

        # 4. Prune deleted files
        if files_to_delete:
            logger.info("Pruning %d deleted files from RAG index", len(files_to_delete))
            for f in files_to_delete:
                await session.execute(delete(CodebaseChunk).where(CodebaseChunk.file_path == f))
            await session.flush()

        # 5. Index new/modified files
        if files_to_index:
            logger.info("Indexing %d new/modified files", len(files_to_index))
            for file_path, mtime in files_to_index:
                try:
                    await self._index_file(session, file_path, mtime)
                except Exception as e:
                    logger.warning("Failed to index file %s: %s", file_path, e)
            await session.flush()

    async def _index_file(self, session, file_path: str, mtime: float) -> None:
        """Deletes old chunks and creates new indexed chunks for a file."""
        p = Path(file_path)
        if not p.is_file():
            return

        try:
            content = p.read_text(encoding="utf-8", errors="ignore")
        except Exception as e:
            logger.warning("Could not read file %s: %s", file_path, e)
            return

        await session.execute(delete(CodebaseChunk).where(CodebaseChunk.file_path == file_path))

        chunks = self.chunk_text(content)
        if not chunks:
            return

        embeddings = []
        batch_size = 8
        for i in range(0, len(chunks), batch_size):
            batch = chunks[i:i + batch_size]
            try:
                batch_embeddings = await self.llm.generate_embeddings(batch)
                embeddings.extend(batch_embeddings)
            except Exception as e:
                logger.error("Failed to generate embeddings for batch in %s: %s", file_path, e)
                embeddings.extend([None] * len(batch))

        for idx, (chunk_text, emb_vector) in enumerate(zip(chunks, embeddings)):
            emb_bytes = None
            if emb_vector is not None:
                emb_bytes = np.array(emb_vector, dtype=np.float32).tobytes()

            db_chunk = CodebaseChunk(
                id=new_id(),
                file_path=file_path,
                chunk_index=idx,
                content=chunk_text,
                embedding=emb_bytes,
                file_mtime=mtime,
                created_at=datetime.now(timezone.utc)
            )
            session.add(db_chunk)

    async def delete_file_chunks(self, session, file_path: str) -> None:
        """Manually remove RAG chunks for a deleted file."""
        await session.execute(delete(CodebaseChunk).where(CodebaseChunk.file_path == file_path))
        await session.flush()

    async def search_codebase(self, session, query: str, top_k: int = 5) -> list[dict]:
        """Perform vectorized cosine similarity search across the codebase index."""
        if not self.settings.enable_codebase_rag:
            return []

        try:
            query_vector_list = await self.llm.generate_embeddings([query])
            if not query_vector_list:
                return []
            q_vec = np.array(query_vector_list[0], dtype=np.float32)
        except Exception as e:
            logger.error("Failed to generate embedding for query: %s", e)
            return []

        result = await session.execute(
            select(CodebaseChunk).where(CodebaseChunk.embedding != None)
        )
        db_chunks = result.scalars().all()
        if not db_chunks:
            return []

        valid_chunks = []
        c_vecs = []
        for chunk in db_chunks:
            vec = np.frombuffer(chunk.embedding, dtype=np.float32)
            if len(vec) == len(q_vec):
                c_vecs.append(vec)
                valid_chunks.append(chunk)

        if not c_vecs:
            return []

        matrix = np.vstack(c_vecs)
        norms_c = np.linalg.norm(matrix, axis=1)
        norm_q = np.linalg.norm(q_vec)

        norms_c[norms_c == 0.0] = 1e-10
        norm_q = norm_q if norm_q > 0.0 else 1e-10

        dot_products = np.dot(matrix, q_vec)
        similarities = dot_products / (norms_c * norm_q)

        top_k = min(top_k, len(valid_chunks))
        top_indices = np.argsort(similarities)[::-1][:top_k]

        results = []
        for idx in top_indices:
            similarity_score = float(similarities[idx])
            if similarity_score < 0.1:
                continue
            chunk = valid_chunks[idx]
            results.append({
                "file_path": chunk.file_path,
                "chunk_index": chunk.chunk_index,
                "content": chunk.content,
                "similarity": similarity_score
            })
        
        return results
