"""Ingestion pipeline for structured JSON knowledge base and optional Resume PDF."""

import json
from pathlib import Path
from typing import Any, Dict, List, Tuple

import pymupdf

from app.rag.store import PortfolioVectorStore


def load_knowledge_base_records(kb_path: str) -> List[Dict[str, Any]]:
    """Load and validate structured records from knowledge_base.json."""
    path = Path(kb_path)
    if not path.exists():
        raise FileNotFoundError(f"Knowledge base file not found: {path}")
    with path.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    records = payload.get("records", [])
    if not isinstance(records, list):
        raise ValueError("Invalid knowledge base format: 'records' must be a list.")
    return records


def extract_resume_pdf_record(pdf_path: str) -> List[Dict[str, Any]]:
    """Extract text from Resume.pdf on CPU using PyMuPDF if available."""
    path = Path(pdf_path)
    if not path.exists():
        return []

    doc = pymupdf.open(str(path))
    pages_text: List[str] = []
    for page in doc:
        text = page.get_text("text").strip()
        if text:
            pages_text.append(text)
    doc.close()

    full_text = "\n".join(pages_text).strip()
    if not full_text:
        return []

    return [
        {
            "id": "resume-pdf-extracted",
            "category": "resume",
            "title": "Resume.pdf Full Text",
            "content": full_text,
            "metadata": {"format": "PDF", "source": "Resume.pdf", "pages": len(pages_text)},
            "source_url": "https://vihaanvarshney.com/Resume.pdf",
            "last_updated": "2026-11-28T00:00:00Z",
        }
    ]


def run_ingestion(
    store: PortfolioVectorStore,
    kb_path: str,
    resume_pdf_path: str = "",
    include_resume_pdf: bool = False,
    reset_collection: bool = False,
    chunk_size: int = 450,
    overlap: int = 80,
) -> Tuple[int, int, int]:
    """Ingest JSON knowledge base (and optionally Resume.pdf) into ChromaDB."""
    if reset_collection:
        store.reset()

    records = load_knowledge_base_records(kb_path)
    chunks_indexed = store.upsert_records(records, chunk_size=chunk_size, overlap=overlap)

    pdf_chunks_indexed = 0
    if include_resume_pdf and resume_pdf_path:
        pdf_records = extract_resume_pdf_record(resume_pdf_path)
        if pdf_records:
            pdf_chunks_indexed = store.upsert_records(
                pdf_records, chunk_size=chunk_size, overlap=overlap
            )

    return len(records), chunks_indexed, pdf_chunks_indexed
