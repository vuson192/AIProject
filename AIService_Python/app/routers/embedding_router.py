import logging
from fastapi import APIRouter, Depends

from app.dependencies import get_ollama
from app.models.schemas import EmbedRequest, EmbedResponse
from app.services.ollama_service import OllamaService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/embed", tags=["Embedding"])


@router.post("", response_model=EmbedResponse)
async def embed_text(
    request: EmbedRequest,
    ollama: OllamaService = Depends(get_ollama),
):
    """
    Generate embedding vector for a given text using Ollama (nomic-embed-text).
    """
    embedding = await ollama.embed(request.text)
    return EmbedResponse(
        embedding=embedding,
        model=ollama.embed_model,
        dimension=len(embedding),
    )
