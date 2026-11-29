"""CPU-only ONNX all-MiniLM-L6-v2 embedding helper (lightweight, zero PyTorch)."""

from functools import lru_cache
from typing import List

from chromadb.utils.embedding_functions import ONNXMiniLM_L6_V2


class CPUEmbedder:
    """Wrapper around ChromaDB's CPU ONNX all-MiniLM-L6-v2 embedding function."""

    def __init__(self, model_name: str = "all-MiniLM-L6-v2") -> None:
        self.model_name = model_name
        self.device = "cpu"
        self.ef = ONNXMiniLM_L6_V2()

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        """Embed a batch of document chunks on CPU."""
        if not texts:
            return []
        vectors = self.ef(texts)
        return [list(map(float, vec)) for vec in vectors]

    def embed_query(self, query: str) -> List[float]:
        """Embed a single user query on CPU."""
        vectors = self.ef([query])
        return list(map(float, vectors[0]))


@lru_cache(maxsize=2)
def get_embedder(model_name: str = "all-MiniLM-L6-v2") -> CPUEmbedder:
    """Return a cached CPU embedder instance."""
    return CPUEmbedder(model_name=model_name)
