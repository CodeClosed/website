"""CPU-only Sentence Transformer embedding helper."""

from functools import lru_cache
from typing import List

from sentence_transformers import SentenceTransformer


class CPUEmbedder:
    """Wrapper around SentenceTransformer pinned strictly to CPU execution."""

    def __init__(self, model_name: str = "all-MiniLM-L6-v2") -> None:
        self.model_name = model_name
        self.device = "cpu"
        self.model = SentenceTransformer(model_name, device="cpu")

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        """Embed a batch of document chunks on CPU."""
        if not texts:
            return []
        vectors = self.model.encode(
            texts,
            batch_size=32,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )
        return vectors.tolist()

    def embed_query(self, query: str) -> List[float]:
        """Embed a single user query on CPU."""
        vector = self.model.encode(
            query,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )
        return vector.tolist()


@lru_cache(maxsize=2)
def get_embedder(model_name: str = "all-MiniLM-L6-v2") -> CPUEmbedder:
    """Return a cached CPU embedder instance."""
    return CPUEmbedder(model_name=model_name)
