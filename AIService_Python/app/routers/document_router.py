import logging
from fastapi import APIRouter, Depends

from app.dependencies import get_ollama, get_qdrant
from app.models.schemas import (
    IngestRequest,
    IngestResponse,
    SearchRequest,
    SearchResponse,
    SearchResult,
)
from app.services.ollama_service import OllamaService
from app.services.qdrant_service import QdrantService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/documents", tags=["Documents"])


@router.post("/ingest", response_model=IngestResponse)
async def ingest_documents(
    request: IngestRequest,
    ollama: OllamaService = Depends(get_ollama),
    qdrant: QdrantService = Depends(get_qdrant),
):
    """
    Embed documents and store them in Qdrant.
    Each item in 'documents' is treated as one chunk.
    """
    logger.info("Ingesting %d documents", len(request.documents))

    embeddings = await ollama.embed_batch(request.documents)
    count = await qdrant.upsert_documents(
        texts=request.documents,
        embeddings=embeddings,
        metadata=request.metadata,
    )

    return IngestResponse(ingested=count, collection=qdrant.collection)


@router.post("/search", response_model=SearchResponse)
async def search_documents(
    request: SearchRequest,
    ollama: OllamaService = Depends(get_ollama),
    qdrant: QdrantService = Depends(get_qdrant),
):
    """
    Semantic search: embed query then find similar documents in Qdrant.
    """
    query_embedding = await ollama.embed(request.query)
    results = await qdrant.search(
        query_vector=query_embedding,
        top_k=request.top_k,
        score_threshold=request.score_threshold,
    )

    return SearchResponse(
        query=request.query,
        results=[
            SearchResult(
                text=r.payload.get("text", ""),
                score=r.score,
                metadata={k: v for k, v in r.payload.items() if k != "text"},
            )
            for r in results
        ],
    )
