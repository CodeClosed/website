"""ChromaDB vector store and sentence-aware text chunking utilities."""

import json
import re
from typing import Any, Dict, List, Optional

import chromadb

from app.rag.embeddings import CPUEmbedder


def chunk_text(text: str, chunk_size: int = 450, overlap: int = 80) -> List[str]:
    """Split text into overlapping chunks without breaking words mid-token."""
    cleaned = re.sub(r"\s+", " ", text).strip()
    if not cleaned:
        return []
    if len(cleaned) <= chunk_size:
        return [cleaned]

    chunks: List[str] = []
    start = 0
    length = len(cleaned)
    while start < length:
        end = min(start + chunk_size, length)
        if end < length:
            # Prefer breaking at a sentence boundary or whitespace near the end.
            boundary = max(
                cleaned.rfind(". ", start + int(chunk_size * 0.5), end),
                cleaned.rfind("; ", start + int(chunk_size * 0.5), end),
                cleaned.rfind(" ", start + int(chunk_size * 0.5), end),
            )
            if boundary > start:
                end = boundary + (1 if cleaned[boundary] == "." else 0)
        chunk = cleaned[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= length:
            break
        start = max(end - overlap, start + 1)
    return chunks


class PortfolioVectorStore:
    """Persistent ChromaDB store with deterministic chunk IDs to prevent duplicates."""

    def __init__(
        self,
        persist_dir: str,
        collection_name: str,
        embedder: CPUEmbedder,
    ) -> None:
        self.persist_dir = persist_dir
        self.collection_name = collection_name
        self.embedder = embedder
        self.client = chromadb.PersistentClient(path=persist_dir)
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def reset(self) -> None:
        """Delete and recreate the Chroma collection."""
        try:
            self.client.delete_collection(name=self.collection_name)
        except Exception:
            pass
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def count(self) -> int:
        """Return total number of indexed chunks."""
        return self.collection.count()

    def upsert_records(
        self,
        records: List[Dict[str, Any]],
        chunk_size: int = 450,
        overlap: int = 80,
    ) -> int:
        """Chunk and upsert structured records into ChromaDB without duplication."""
        ids: List[str] = []
        documents: List[str] = []
        metadatas: List[Dict[str, Any]] = []

        for record in records:
            record_id = str(record["id"])
            title = str(record.get("title", record_id))
            category = str(record.get("category", "general"))
            source_url = str(record.get("source_url", "https://vihaanvarshney.com/"))
            last_updated = str(record.get("last_updated", ""))
            raw_meta = record.get("metadata", {}) or {}
            content = str(record.get("content", "")).strip()
            if not content:
                continue

            chunks = chunk_text(content, chunk_size=chunk_size, overlap=overlap)
            total_chunks = len(chunks)
            for idx, chunk in enumerate(chunks):
                doc_text = f"{title} ({category}): {chunk}" if idx == 0 else f"{title}: {chunk}"
                ids.append(f"{record_id}__chunk_{idx}")
                documents.append(doc_text)
                meta_entry: Dict[str, Any] = {
                    "record_id": record_id,
                    "title": title,
                    "category": category,
                    "source_url": source_url,
                    "last_updated": last_updated,
                    "chunk_index": idx,
                    "total_chunks": total_chunks,
                    "metadata_json": json.dumps(raw_meta, ensure_ascii=False),
                }
                if isinstance(raw_meta.get("domain"), str):
                    meta_entry["domain"] = raw_meta["domain"]
                metadatas.append(meta_entry)

        if not ids:
            return 0

        embeddings = self.embedder.embed_documents(documents)
        self.collection.upsert(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas,
        )
        return len(ids)

    def query(
        self,
        query_text: str,
        n_results: int = 6,
        where: Optional[Dict[str, Any]] = None,
        query_embedding: Optional[List[float]] = None,
    ) -> List[Dict[str, Any]]:
        """Run a semantic vector search, optionally filtered by metadata."""
        total = self.count()
        if total == 0:
            return []

        k = min(n_results, total)
        embedding = query_embedding if query_embedding is not None else self.embedder.embed_query(query_text)
        kwargs: Dict[str, Any] = {
            "query_embeddings": [embedding],
            "n_results": k,
            "include": ["documents", "metadatas", "distances"],
        }
        if where:
            kwargs["where"] = where

        raw = self.collection.query(**kwargs)
        results: List[Dict[str, Any]] = []
        ids_list = raw.get("ids", [[]])[0]
        docs_list = raw.get("documents", [[]])[0]
        metas_list = raw.get("metadatas", [[]])[0]
        dists_list = raw.get("distances", [[]])[0]

        for chunk_id, doc, meta, dist in zip(ids_list, docs_list, metas_list, dists_list):
            similarity = max(0.0, 1.0 - float(dist))
            parsed_meta: Dict[str, Any] = {}
            if meta and isinstance(meta.get("metadata_json"), str):
                try:
                    parsed_meta = json.loads(meta["metadata_json"])
                except json.JSONDecodeError:
                    parsed_meta = {}
            results.append(
                {
                    "chunk_id": chunk_id,
                    "record_id": meta.get("record_id", chunk_id),
                    "title": meta.get("title", ""),
                    "category": meta.get("category", "general"),
                    "source_url": meta.get("source_url", "https://vihaanvarshney.com/"),
                    "content": doc,
                    "score": round(similarity, 4),
                    "metadata": parsed_meta,
                }
            )
        return results
