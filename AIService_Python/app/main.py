import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.dependencies import init_services, shutdown_services
from app.routers import chat_router, embedding_router, document_router
from app.routers import log_router

logging.basicConfig(
    level=getattr(logging, settings.app_log_level.upper(), logging.INFO),
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize services on startup, clean up on shutdown."""
    logger.info("Starting AIService_Python...")
    init_services()
    yield
    logger.info("Shutting down AIService_Python...")
    await shutdown_services()


app = FastAPI(
    title="AIService Python",
    description=(
        "Python AI service: Chat · Embedding · RAG\n\n"
        "Architecture: Spring Boot → **this service** → Ollama + Qdrant"
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# CORS – allow Spring Boot (port 8080) and any local dev client
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8080", "http://localhost:3000", "*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(chat_router.router, prefix="/api")
app.include_router(embedding_router.router, prefix="/api")
app.include_router(document_router.router, prefix="/api")
app.include_router(log_router.router, prefix="/api")


@app.get("/health", tags=["Health"])
async def health():
    return {
        "status": "ok",
        "chat_model": settings.ollama_chat_model,
        "embed_model": settings.ollama_embed_model,
        "qdrant": f"{settings.qdrant_host}:{settings.qdrant_port}",
        "collection": settings.qdrant_collection,
    }
