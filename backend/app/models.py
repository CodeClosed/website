"""Pydantic request and response schemas for the FastAPI endpoints."""

from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field, field_validator


class ChatMessage(BaseModel):
    """A single turn in the conversation history."""

    role: Literal["user", "assistant"]
    content: str = Field(..., min_length=1, max_length=2000)


class ChatRequest(BaseModel):
    """Request payload for POST /chat."""

    question: str = Field(..., min_length=1, max_length=1000)
    conversation_id: Optional[str] = Field(default=None, max_length=100)
    history: List[ChatMessage] = Field(default_factory=list, max_length=12)

    @field_validator("question")
    @classmethod
    def strip_and_validate_question(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Question must not be empty.")
        return cleaned


class SourceReference(BaseModel):
    """Traceable source reference returned with every answer."""

    id: str
    title: str
    category: str
    url: str
    snippet: str
    score: float
    retrieval_method: str
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ChatResponse(BaseModel):
    """Response payload for POST /chat."""

    answer: str
    conversation_id: str
    sources: List[SourceReference]
    urls: List[str]
    metadata: Dict[str, Any] = Field(default_factory=dict)


class IngestRequest(BaseModel):
    """Request payload for POST /ingest."""

    include_resume_pdf: bool = False
    reset_collection: bool = False


class IngestResponse(BaseModel):
    """Response payload for POST /ingest."""

    status: str
    records_loaded: int
    chunks_indexed: int
    pdf_chunks_indexed: int


class HealthResponse(BaseModel):
    """Response payload for GET /health."""

    status: str
    collection_count: int
    embedding_model: str
    gemini_configured: bool
    device: str = "cpu"
