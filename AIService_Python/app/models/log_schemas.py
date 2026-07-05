from pydantic import BaseModel, Field
from typing import Optional, List


class LogIngestRequest(BaseModel):
    log_text: str = Field(..., description="Raw log content (multi-line)")
    source: Optional[str] = Field(None, description="Log source name (e.g. 'payment-service', 'queue-worker')")
    chunk_size: int = Field(10, ge=3, le=50, description="Lines per chunk")


class LogIngestResponse(BaseModel):
    chunks_ingested: int
    source: str
    collection: str


class LogAnalyzeRequest(BaseModel):
    query: str = Field(..., description="Question about the logs (e.g. 'insert queue bị lỗi gì?')")
    top_k: int = Field(5, ge=1, le=20, description="Number of log chunks to retrieve")
    score_threshold: float = Field(0.3, ge=0.0, le=1.0)


class LogAnalyzeInlineRequest(BaseModel):
    log_text: str = Field(..., description="Raw log to analyze directly (no ingest)")
    query: str = Field(..., description="What to look for in these logs")


class LogRelevantChunk(BaseModel):
    text: str
    score: float
    source: str


class LogAnalyzeResponse(BaseModel):
    analysis: str
    query: str
    relevant_logs: Optional[List[LogRelevantChunk]] = None
    chunks_found: Optional[int] = None
    mode: Optional[str] = None
