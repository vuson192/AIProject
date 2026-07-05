import logging
from fastapi import APIRouter, Depends, UploadFile, File, Form, Query
from typing import Optional

from app.dependencies import get_log_analyzer
from app.models.log_schemas import (
    LogIngestRequest,
    LogIngestResponse,
    LogAnalyzeRequest,
    LogAnalyzeInlineRequest,
    LogAnalyzeResponse,
)
from app.services.log_analyzer_service import LogAnalyzerService, LOG_COLLECTION

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/logs", tags=["Log Analysis"])


# ─── Upload file log ──────────────────────────────────────────────────────────

@router.post("/upload", response_model=LogIngestResponse)
async def upload_log_file(
    file: UploadFile = File(..., description="Log file (.log, .txt, .csv)"),
    source: Optional[str] = Form(None, description="Tên service / nguồn log"),
    chunk_size: int = Form(10, description="Số dòng mỗi chunk"),
    analyzer: LogAnalyzerService = Depends(get_log_analyzer),
):
    """
    Upload file log trực tiếp.
    Hệ thống tự đọc file → chunk → embed → lưu Qdrant.
    Sau đó dùng /logs/analyze để hỏi.

    Supported: .log, .txt, .csv, bất kì text file nào.
    """
    content = await file.read()

    # Try decode utf-8, fallback latin-1
    try:
        log_text = content.decode("utf-8")
    except UnicodeDecodeError:
        log_text = content.decode("latin-1")

    log_source = source or file.filename or "uploaded_file"
    logger.info("Uploaded log file: %s (%d bytes)", file.filename, len(content))

    count = await analyzer.ingest_logs(
        log_text=log_text,
        source=log_source,
        chunk_size=chunk_size,
    )

    return LogIngestResponse(
        chunks_ingested=count,
        source=log_source,
        collection=LOG_COLLECTION,
    )


# ─── Upload + analyze ngay (combo) ───────────────────────────────────────────

@router.post("/upload-and-analyze", response_model=LogAnalyzeResponse)
async def upload_and_analyze(
    file: UploadFile = File(..., description="Log file"),
    query: str = Form(..., description="Câu hỏi về log (vd: 'insert queue lỗi gì?')"),
    top_k: int = Form(5, description="Số chunks liên quan cần lấy"),
    source: Optional[str] = Form(None),
    chunk_size: int = Form(10),
    analyzer: LogAnalyzerService = Depends(get_log_analyzer),
):
    """
    Upload file log + hỏi luôn trong 1 request.
    Flow: upload → ingest → search → AI phân tích → trả kết quả.
    """
    content = await file.read()
    try:
        log_text = content.decode("utf-8")
    except UnicodeDecodeError:
        log_text = content.decode("latin-1")

    log_source = source or file.filename or "uploaded_file"
    logger.info("Upload + Analyze: %s, query='%s'", file.filename, query)

    # Step 1: Ingest
    await analyzer.ingest_logs(
        log_text=log_text,
        source=log_source,
        chunk_size=chunk_size,
    )

    # Step 2: Analyze
    result = await analyzer.analyze(
        query=query,
        top_k=top_k,
    )

    return LogAnalyzeResponse(**result)


# ─── Ingest (JSON body - backward compatible) ────────────────────────────────

@router.post("/ingest", response_model=LogIngestResponse)
async def ingest_logs(
    request: LogIngestRequest,
    analyzer: LogAnalyzerService = Depends(get_log_analyzer),
):
    """
    Nhập log text qua JSON body: chunk → embed → lưu Qdrant.
    Sau đó dùng /logs/analyze để query.
    """
    count = await analyzer.ingest_logs(
        log_text=request.log_text,
        source=request.source,
        chunk_size=request.chunk_size,
    )
    return LogIngestResponse(
        chunks_ingested=count,
        source=request.source or "unknown",
        collection=LOG_COLLECTION,
    )


# ─── Analyze (query logs đã ingest) ──────────────────────────────────────────

@router.post("/analyze", response_model=LogAnalyzeResponse)
async def analyze_logs(
    request: LogAnalyzeRequest,
    analyzer: LogAnalyzerService = Depends(get_log_analyzer),
):
    """
    Phân tích log đã ingest: search Qdrant → lấy chunks liên quan → AI phân tích.

    Ví dụ query:
    - "insert queue bị lỗi gì?"
    - "có timeout nào liên quan database không?"
    - "liệt kê tất cả exception xảy ra"
    """
    result = await analyzer.analyze(
        query=request.query,
        top_k=request.top_k,
        score_threshold=request.score_threshold,
    )
    return LogAnalyzeResponse(**result)


# ─── Analyze inline (không cần ingest) ───────────────────────────────────────

@router.post("/analyze-inline", response_model=LogAnalyzeResponse)
async def analyze_logs_inline(
    request: LogAnalyzeInlineRequest,
    analyzer: LogAnalyzerService = Depends(get_log_analyzer),
):
    """
    Phân tích log ngay (không cần ingest trước).
    Paste log trực tiếp + đặt câu hỏi → AI trả lời.
    Phù hợp cho log ngắn hoặc troubleshoot nhanh.
    """
    result = await analyzer.analyze_inline(
        log_text=request.log_text,
        query=request.query,
    )
    return LogAnalyzeResponse(**result)
