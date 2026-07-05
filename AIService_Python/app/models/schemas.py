from pydantic import BaseModel, Field
from typing import Optional, List


# ─── Chat ────────────────────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    message: str = Field(..., description="User message")
    system_prompt: Optional[str] = Field(None, description="Optional system prompt")
    use_rag: bool = Field(False, description="Enable RAG (retrieval from Qdrant)")
    top_k: int = Field(3, ge=1, le=10, description="Number of docs to retrieve for RAG")


class ChatResponse(BaseModel):
    response: str
    model: str
    sources: Optional[List[str]] = None  # filled when use_rag=True


# ─── Embedding ───────────────────────────────────────────────────────────────

class EmbedRequest(BaseModel):
    text: str = Field(..., description="Text to embed")


class EmbedResponse(BaseModel):
    embedding: List[float]
    model: str
    dimension: int


# ─── Document ingest ─────────────────────────────────────────────────────────

class IngestRequest(BaseModel):
    documents: List[str] = Field(..., description="List of text chunks to ingest")
    metadata: Optional[List[dict]] = Field(None, description="Optional metadata per chunk")


class IngestResponse(BaseModel):
    ingested: int
    collection: str


# ─── Search ──────────────────────────────────────────────────────────────────

class SearchRequest(BaseModel):
    query: str = Field(..., description="Query text for semantic search")
    top_k: int = Field(5, ge=1, le=20)
    score_threshold: float = Field(0.0, ge=0.0, le=1.0)


class SearchResult(BaseModel):
    text: str
    score: float
    metadata: Optional[dict] = None


class SearchResponse(BaseModel):
    results: List[SearchResult]
    query: str
