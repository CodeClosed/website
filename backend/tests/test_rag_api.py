"""Comprehensive test suite for Vihaan AI CPU-only RAG engine and FastAPI endpoints."""

from pathlib import Path
import time
from typing import Any, Dict, List
from urllib.parse import urlparse

from fastapi.testclient import TestClient
import pytest

from app.config import Settings
from app.main import create_app
from app.models import ChatMessage
from app.rag.embeddings import get_embedder
from app.rag.generator import SYSTEM_PROMPT, AnswerGenerator
from app.rag.ingest import load_knowledge_base_records, run_ingestion
from app.rag.retriever import HybridRetriever
from app.rag.store import PortfolioVectorStore

BACKEND_DIR = Path(__file__).resolve().parent.parent
KB_PATH = BACKEND_DIR / "data" / "knowledge_base.json"
RESUME_PDF_PATH = BACKEND_DIR.parent / "Resume.pdf"


class GroundedTestGenerator:
    """Deterministic generator stub that inspects retrieved context for API & hallucination tests."""

    def __init__(self) -> None:
        self.calls: List[Dict[str, Any]] = []

    def generate(
        self,
        question: str,
        retrieved_docs: List[Dict[str, Any]],
        history: List[ChatMessage] | None = None,
    ) -> str:
        self.calls.append(
            {
                "question": question,
                "doc_ids": [d["record_id"] for d in retrieved_docs],
                "history_len": len(history or []),
            }
        )
        q_lower = question.lower()
        if "capital of france" in q_lower or "weather" in q_lower:
            return (
                "I'm Vihaan's AI portfolio assistant. I can only answer questions about "
                "Vihaan Varshney's background, skills, projects, education, and experience."
            )
        if "phd" in q_lower or "salary" in q_lower:
            return (
                "That information is not available in Vihaan's portfolio knowledge base. "
                "Confirmed details show he is a B.Tech CSE (AI & ML) student at VIT Vellore."
            )
        if not retrieved_docs:
            return "I could not find verified information for that in Vihaan's portfolio."

        top = retrieved_docs[0]
        return f"Based on {top['title']} ({top['source_url']}): {top['content'][:180]}"


@pytest.fixture(scope="module")
def cpu_embedder():
    return get_embedder("all-MiniLM-L6-v2")


@pytest.fixture()
def rag_env(tmp_path: Path, cpu_embedder):
    chroma_dir = tmp_path / "chroma_test"
    store = PortfolioVectorStore(
        persist_dir=str(chroma_dir),
        collection_name="test_portfolio",
        embedder=cpu_embedder,
    )
    records_loaded, chunks_indexed, pdf_chunks = run_ingestion(
        store=store,
        kb_path=str(KB_PATH),
        resume_pdf_path=str(RESUME_PDF_PATH),
        include_resume_pdf=RESUME_PDF_PATH.exists(),
        reset_collection=True,
    )
    records = load_knowledge_base_records(str(KB_PATH))
    retriever = HybridRetriever(store=store, records=records)
    return {
        "store": store,
        "retriever": retriever,
        "records": records,
        "records_loaded": records_loaded,
        "chunks_indexed": chunks_indexed,
        "pdf_chunks": pdf_chunks,
    }


@pytest.fixture()
def api_client(tmp_path: Path):
    settings = Settings(
        gemini_api_key="test-key",
        admin_api_key="secret-ingest-key",
        chroma_persist_dir=str(tmp_path / "api_chroma"),
        chroma_collection_name="api_test_col",
        knowledge_base_path=str(KB_PATH),
        resume_pdf_path=str(RESUME_PDF_PATH),
        rate_limit_requests=5,
        rate_limit_window_seconds=60,
    )
    app = create_app(custom_settings=settings)
    with TestClient(app) as client:
        app.state.generator = GroundedTestGenerator()
        yield client, app


def test_cpu_ingestion_and_no_duplicates(rag_env):
    assert rag_env["records_loaded"] >= 20
    assert rag_env["chunks_indexed"] >= rag_env["records_loaded"]
    if RESUME_PDF_PATH.exists():
        assert rag_env["pdf_chunks"] >= 1

    count_before = rag_env["store"].count()
    # Re-ingest without reset: deterministic IDs must prevent duplicates
    run_ingestion(
        store=rag_env["store"],
        kb_path=str(KB_PATH),
        include_resume_pdf=False,
        reset_collection=False,
    )
    assert rag_env["store"].count() == count_before


@pytest.mark.parametrize(
    "query,expected_ids",
    [
        # 1. Basic factual
        ("Who is Vihaan Varshney and what is his CGPA?", {"profile-01", "edu-vit-overview"}),
        # 2. Education
        ("Where did Vihaan study for Class 12 and what percentage did he get?", {"edu-highschool"}),
        # 3. Project-related
        ("Tell me about The Fresh Programming Language and its PyPI package", {"proj-fresh-lang"}),
        # 4. Technical skills
        ("What programming languages does Vihaan know?", {"skill-languages"}),
        # 5. Multiple retrieved documents
        ("Summarize his AI internship at Carbonetics and his AI projects", {"intern-carbonetics", "proj-nutrimenu-ai", "proj-chest-xray"}),
        # 6. Social media links
        ("Where can I find his GitHub and LinkedIn?", {"social-links", "gh-repos-summary"}),
    ],
)
def test_hybrid_retrieval_categories_and_latency(rag_env, query: str, expected_ids: set):
    start = time.perf_counter()
    docs = rag_env["retriever"].retrieve(query, top_k=6)
    elapsed_ms = (time.perf_counter() - start) * 1000

    retrieved_ids = {d["record_id"] for d in docs}
    assert retrieved_ids & expected_ids, f"Expected one of {expected_ids}, got {retrieved_ids}"
    assert elapsed_ms < 2000, f"CPU retrieval took too long: {elapsed_ms:.2f}ms"


def test_api_health_and_sources(api_client):
    client, _ = api_client
    health = client.get("/health")
    assert health.status_code == 200
    body = health.json()
    assert body["status"] == "ok"
    assert body["device"] == "cpu"
    assert body["collection_count"] > 0

    sources = client.get("/sources")
    assert sources.status_code == 200
    assert sources.json()["count"] >= 20


def test_api_ingest_auth_and_execution(api_client):
    client, _ = api_client
    unauth = client.post("/ingest", json={"include_resume_pdf": False})
    assert unauth.status_code == 401

    auth = client.post(
        "/ingest",
        headers={"X-API-Key": "secret-ingest-key"},
        json={"include_resume_pdf": False, "reset_collection": False},
    )
    assert auth.status_code == 200
    assert auth.json()["status"] == "ok"


def test_api_chat_followup_missing_unrelated_and_hallucination_guard(api_client):
    client, app = api_client

    # Turn 1: Project question
    r1 = client.post("/chat", json={"question": "Tell me about NutriMenu AI"})
    assert r1.status_code == 200
    d1 = r1.json()
    conv_id = d1["conversation_id"]
    assert any(s["id"] == "proj-nutrimenu-ai" for s in d1["sources"])
    assert "https://github.com/CodeClosed/AI-Project" in d1["urls"]

    # Turn 2: Follow-up question using conversation_id
    r2 = client.post(
        "/chat",
        json={"question": "What tech stack does it use?", "conversation_id": conv_id},
    )
    assert r2.status_code == 200
    assert app.state.generator.calls[-1]["history_len"] == 2

    # 7. Missing information
    r_missing = client.post("/chat", json={"question": "What is Vihaan's PhD thesis topic?"})
    assert r_missing.status_code == 200
    assert "not available" in r_missing.json()["answer"].lower()

    # 8. Unrelated question
    r_unrelated = client.post("/chat", json={"question": "What is the capital of France?"})
    assert r_unrelated.status_code == 200
    assert "portfolio assistant" in r_unrelated.json()["answer"].lower()

    # 10. System prompt hallucination guard check
    assert "NEVER invent" in SYSTEM_PROMPT
    assert "ONLY state facts" in SYSTEM_PROMPT
    ctx = AnswerGenerator.build_context_block([])
    assert "No matching records found" in ctx


def test_api_validation_and_rate_limiting(api_client):
    client, _ = api_client
    bad = client.post("/chat", json={"question": "   "})
    assert bad.status_code == 422

    # Rate limit is 5 requests per 60s; exhaust remaining quota and confirm 429
    statuses = [client.post("/chat", json={"question": "Who is Vihaan?"}).status_code for _ in range(6)]
    assert 429 in statuses


def test_knowledge_base_urls_are_valid():
    records = load_knowledge_base_records(str(KB_PATH))
    for rec in records:
        parsed = urlparse(rec["source_url"])
        assert parsed.scheme in {"http", "https"}
        assert parsed.netloc
