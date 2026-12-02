"""
rag.py
------
Core Retrieval-Augmented Generation pipeline.

Responsibilities:
  * Maintain a FAISS index of embedded legal-document chunks.
  * Persist/reload the index + metadata to/from disk (vectorstore/).
  * Given a user query, retrieve the top-K most relevant chunks along
    with their source document name, so answers can always be traced
    back to a source (this is what prevents hallucination in chatbot.py -
    Gemini is only ever shown retrieved context, never asked to answer
    "from memory").
"""

import json
import pickle
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import List

import faiss
import numpy as np

from config import settings
from embeddings import EmbeddingModel
from utils.logger import logger


@dataclass
class RetrievedChunk:
    text: str
    source: str
    chunk_id: int
    score: float


class LegalVectorStore:
    """FAISS-backed vector store for the legal knowledge base."""

    INDEX_FILE = "faiss.index"
    METADATA_FILE = "metadata.pkl"

    def __init__(self):
        self.embedder = EmbeddingModel()
        self.index: faiss.Index | None = None
        self.metadata: List[dict] = []  # parallel list: {"text":..., "source":...}
        self._load_if_exists()

    # ------------------------------------------------------------------ #
    # Persistence
    # ------------------------------------------------------------------ #
    def _index_path(self) -> Path:
        return settings.vectorstore_path / self.INDEX_FILE

    def _metadata_path(self) -> Path:
        return settings.vectorstore_path / self.METADATA_FILE

    def _load_if_exists(self) -> None:
        settings.vectorstore_path.mkdir(parents=True, exist_ok=True)
        if self._index_path().exists() and self._metadata_path().exists():
            logger.info("Loading existing FAISS index from disk")
            self.index = faiss.read_index(str(self._index_path()))
            with open(self._metadata_path(), "rb") as f:
                self.metadata = pickle.load(f)
            logger.info(f"Loaded {len(self.metadata)} chunks into vector store")
        else:
            logger.warning(
                "No existing vector store found. Run `python ingest.py` "
                "before starting the server."
            )

    def save(self) -> None:
        settings.vectorstore_path.mkdir(parents=True, exist_ok=True)
        faiss.write_index(self.index, str(self._index_path()))
        with open(self._metadata_path(), "wb") as f:
            pickle.dump(self.metadata, f)
        logger.info(f"Vector store saved ({len(self.metadata)} chunks)")

    # ------------------------------------------------------------------ #
    # Building the index
    # ------------------------------------------------------------------ #
    def build_from_chunks(self, chunks: List[str], sources: List[str]) -> None:
        """Rebuild the index from scratch given aligned chunk/source lists."""
        if len(chunks) != len(sources):
            raise ValueError("chunks and sources must be the same length")

        logger.info(f"Embedding {len(chunks)} chunks...")
        vectors = self.embedder.embed_texts(chunks)

        self.index = faiss.IndexFlatIP(self.embedder.dimension)  # cosine via normalized dot product
        self.index.add(vectors)

        self.metadata = [
            {"text": chunk, "source": source} for chunk, source in zip(chunks, sources)
        ]
        self.save()

    # ------------------------------------------------------------------ #
    # Retrieval
    # ------------------------------------------------------------------ #
    def search(self, query: str, top_k: int | None = None) -> List[RetrievedChunk]:
        if self.index is None or not self.metadata:
            logger.error("Vector store is empty. Did you run ingest.py?")
            return []

        top_k = top_k or settings.top_k_results
        query_vec = self.embedder.embed_query(query)
        scores, indices = self.index.search(query_vec, top_k)

        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx == -1:
                continue
            meta = self.metadata[idx]
            results.append(
                RetrievedChunk(
                    text=meta["text"],
                    source=meta["source"],
                    chunk_id=int(idx),
                    score=float(score),
                )
            )
        return results


# Module-level singleton so FastAPI routes share one loaded index/model.
_vector_store: LegalVectorStore | None = None


def get_vector_store() -> LegalVectorStore:
    global _vector_store
    if _vector_store is None:
        _vector_store = LegalVectorStore()
    return _vector_store
