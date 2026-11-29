"""FastAPI application for Vihaan AI — Personal Portfolio RAG Assistant."""

from collections import defaultdict, deque
from contextlib import asynccontextmanager
import time
import uuid
from typing import Any, Deque, Dict, List, Optional

from fastapi import Depends, FastAPI, Header, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware

from app.config import Settings, get_settings
from app.models import (
    ChatMessage,
    ChatRequest,
    ChatResponse,
    HealthResponse,
    IngestRequest,
    IngestResponse,
    SourceReference,
)
from app.rag.embeddings import get_embedder
from app.rag.generator import AnswerGenerator
from app.rag.ingest import load_knowledge_base_records, run_ingestion
from app.rag.retriever import HybridRetriever
from app.rag.store import PortfolioVectorStore


class SlidingWindowRateLimiter:
    """Simple thread-safe-enough async sliding-window IP rate limiter."""

    def __init__(self, max_requests: int, window_seconds: int) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: Dict[str, Deque[float]] = defaultdict(deque)

    def check(self, client_key: str) -> Optional[int]:
        """Record a hit and return retry-after seconds if rate limit is exceeded."""
        now = time.monotonic()
        cutoff = now - self.window_seconds
        bucket = self._hits[client_key]
        while bucket and bucket[0] < cutoff:
            bucket.popleft()
        if len(bucket) >= self.max_requests:
            retry_after = max(1, int(self.window_seconds - (now - bucket[0])))
            return retry_after
        bucket.append(now)
        return None


def _extract_urls(docs: List[Dict[str, Any]]) -> List[str]:
    """Collect unique clickable URLs from retrieved documents and their metadata."""
    seen: set[str] = set()
    urls: List[str] = []

    def _add(candidate: Any) -> None:
        if isinstance(candidate, str) and candidate.startswith(("http://", "https://")):
            if candidate not in seen:
                seen.add(candidate)
                urls.append(candidate)

    for doc in docs:
        _add(doc.get("source_url"))
        meta = doc.get("metadata") or {}
        for key in ("github_url", "live_url", "pypi_url", "verified_url", "download_url", "profile_url", "github", "linkedin", "portfolio", "pypi", "company_url"):
            _add(meta.get(key))
    return urls


def create_app(custom_settings: Optional[Settings] = None) -> FastAPI:
    """Application factory for production and testing."""
    settings = custom_settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        embedder = get_embedder(settings.embedding_model)
        store = PortfolioVectorStore(
            persist_dir=settings.chroma_persist_dir,
            collection_name=settings.chroma_collection_name,
            embedder=embedder,
        )
        records = load_knowledge_base_records(settings.knowledge_base_path)
        if store.count() == 0:
            run_ingestion(
                store=store,
                kb_path=settings.knowledge_base_path,
                resume_pdf_path=settings.resume_pdf_path,
                include_resume_pdf=False,
                reset_collection=False,
                chunk_size=settings.chunk_size,
                overlap=settings.chunk_overlap,
            )

        app.state.settings = settings
        app.state.embedder = embedder
        app.state.store = store
        app.state.records = records
        app.state.retriever = HybridRetriever(store=store, records=records)
        app.state.generator = AnswerGenerator(
            api_key=settings.gemini_api_key,
            model_name=settings.gemini_model,
        )
        app.state.rate_limiter = SlidingWindowRateLimiter(
            max_requests=settings.rate_limit_requests,
            window_seconds=settings.rate_limit_window_seconds,
        )
        app.state.conversations: Dict[str, List[ChatMessage]] = {}
        yield

    app = FastAPI(
        title="Vihaan AI — Portfolio RAG Assistant",
        description="CPU-only hybrid RAG backend powered by all-MiniLM-L6-v2, ChromaDB, and Google Gemini.",
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.parsed_cors_origins(),
        allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$",
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type", "X-API-Key"],
    )

    def verify_admin_key(x_api_key: Optional[str] = Header(default=None)) -> None:
        configured_key = app.state.settings.admin_api_key
        if configured_key and x_api_key != configured_key:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or missing X-API-Key header.",
            )

    @app.get("/health", response_model=HealthResponse, tags=["System"])
    def health_check() -> HealthResponse:
        """Return service health, vector store count, and CPU configuration."""
        return HealthResponse(
            status="ok",
            collection_count=app.state.store.count(),
            embedding_model=app.state.settings.embedding_model,
            gemini_configured=bool(app.state.settings.gemini_api_key),
            device="cpu",
        )

    @app.get("/sources", tags=["Knowledge Base"])
    def list_sources() -> Dict[str, Any]:
        """Return all verified knowledge base source records."""
        sources = [
            {
                "id": rec["id"],
                "category": rec["category"],
                "title": rec["title"],
                "source_url": rec["source_url"],
                "last_updated": rec["last_updated"],
            }
            for rec in app.state.records
        ]
        return {
            "count": len(sources),
            "indexed_chunks": app.state.store.count(),
            "sources": sources,
        }

    @app.post(
        "/ingest",
        response_model=IngestResponse,
        dependencies=[Depends(verify_admin_key)],
        tags=["Knowledge Base"],
    )
    def ingest_knowledge_base(payload: IngestRequest) -> IngestResponse:
        """Re-ingest structured JSON records (and optionally Resume.pdf) into ChromaDB."""
        records_loaded, chunks_indexed, pdf_chunks_indexed = run_ingestion(
            store=app.state.store,
            kb_path=app.state.settings.knowledge_base_path,
            resume_pdf_path=app.state.settings.resume_pdf_path,
            include_resume_pdf=payload.include_resume_pdf,
            reset_collection=payload.reset_collection,
            chunk_size=app.state.settings.chunk_size,
            overlap=app.state.settings.chunk_overlap,
        )
        fresh_records = load_knowledge_base_records(app.state.settings.knowledge_base_path)
        app.state.records = fresh_records
        app.state.retriever.refresh_records(fresh_records)
        return IngestResponse(
            status="ok",
            records_loaded=records_loaded,
            chunks_indexed=chunks_indexed,
            pdf_chunks_indexed=pdf_chunks_indexed,
        )

    @app.post("/chat", response_model=ChatResponse, tags=["Chat"])
    def chat(request: Request, payload: ChatRequest) -> ChatResponse:
        """Answer a visitor question using hybrid RAG + Gemini."""
        client_ip = request.client.host if request.client else "unknown"
        retry_after = app.state.rate_limiter.check(client_ip)
        if retry_after is not None:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded. Please wait before sending another message.",
                headers={"Retry-After": str(retry_after)},
            )

        start_time = time.perf_counter()
        conversation_id = payload.conversation_id or f"conv_{uuid.uuid4().hex[:12]}"

        effective_history: List[ChatMessage] = (
            list(payload.history)
            if payload.history
            else list(app.state.conversations.get(conversation_id, []))
        )

        # Enrich follow-up queries with last user turn if short/pronoun-heavy
        retrieval_query = payload.question
        if effective_history and len(payload.question.split()) <= 8:
            last_user_turns = [m.content for m in effective_history if m.role == "user"]
            if last_user_turns:
                retrieval_query = f"{last_user_turns[-1]} {payload.question}"

        retrieved_docs = app.state.retriever.retrieve(
            retrieval_query,
            top_k=app.state.settings.top_k_results,
        )

        try:
            answer = app.state.generator.generate(
                question=payload.question,
                retrieved_docs=retrieved_docs,
                history=effective_history,
            )
        except RuntimeError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=str(exc),
            ) from exc
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Upstream LLM generation failed. Please try again shortly.",
            ) from exc

        elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)

        # Persist bounded session history
        updated_history = (
            effective_history
            + [
                ChatMessage(role="user", content=payload.question),
                ChatMessage(role="assistant", content=answer),
            ]
        )[-12:]
        app.state.conversations[conversation_id] = updated_history

        sources = [
            SourceReference(
                id=doc["record_id"],
                title=doc["title"],
                category=doc["category"],
                url=doc["source_url"],
                snippet=doc["content"][:220] + ("..." if len(doc["content"]) > 220 else ""),
                score=doc["score"],
                retrieval_method=doc["retrieval_method"],
                metadata=doc.get("metadata", {}),
            )
            for doc in retrieved_docs
        ]

        return ChatResponse(
            answer=answer,
            conversation_id=conversation_id,
            sources=sources,
            urls=_extract_urls(retrieved_docs),
            metadata={
                "latency_ms": elapsed_ms,
                "retrieved_count": len(sources),
                "model": app.state.settings.gemini_model,
            },
        )

    return app


app = create_app()
