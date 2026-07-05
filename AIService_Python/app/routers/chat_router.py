import logging
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from app.dependencies import get_ollama, get_rag
from app.models.schemas import ChatRequest, ChatResponse
from app.services.ollama_service import OllamaService
from app.services.rag_service import RAGService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/chat", tags=["Chat"])


@router.post("", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    ollama: OllamaService = Depends(get_ollama),
    rag: RAGService = Depends(get_rag),
):
    """
    Chat with qwen3:8b.
    Set use_rag=true to retrieve context from Qdrant before answering.
    """
    if request.use_rag:
        answer, sources = await rag.query(
            user_message=request.message,
            system_prompt=request.system_prompt,
            top_k=request.top_k,
        )
        return ChatResponse(response=answer, model="qwen3:8b", sources=sources)

    answer = await ollama.chat(
        user_message=request.message,
        system_prompt=request.system_prompt,
    )
    return ChatResponse(response=answer, model="qwen3:8b")


@router.post("/stream")
async def chat_stream(
    request: ChatRequest,
    ollama: OllamaService = Depends(get_ollama),
):
    """
    Stream chat response as Server-Sent Events.
    """
    async def event_generator():
        async for token in ollama.chat_stream(
            user_message=request.message,
            system_prompt=request.system_prompt,
        ):
            yield f"data: {token}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")
