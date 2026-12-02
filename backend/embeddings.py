"""
embeddings.py
-------------
Wraps a local Sentence-Transformers model to turn text into dense vectors
for semantic search. Running embeddings locally (instead of via the Gemini
API) means ingestion and retrieval work fully offline and incur no API cost
- only the final answer generation step calls Gemini.
"""

from typing import List

import numpy as np
from sentence_transformers import SentenceTransformer

from config import settings
from utils.logger import logger


class EmbeddingModel:
    """Singleton-style wrapper so the (relatively large) model loads once."""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            logger.info(f"Loading embedding model: {settings.embedding_model}")
            cls._instance.model = SentenceTransformer(settings.embedding_model)
            cls._instance.dimension = cls._instance.model.get_sentence_embedding_dimension()
        return cls._instance

    def embed_texts(self, texts: List[str]) -> np.ndarray:
        """Embed a batch of texts. Returns a (N, dim) float32 numpy array."""
        if not texts:
            return np.empty((0, self.dimension), dtype="float32")
        vectors = self.model.encode(
            texts,
            convert_to_numpy=True,
            show_progress_bar=False,
            normalize_embeddings=True,  # cosine similarity via dot product
        )
        return vectors.astype("float32")

    def embed_query(self, query: str) -> np.ndarray:
        """Embed a single query string. Returns a (1, dim) float32 array."""
        return self.embed_texts([query])
