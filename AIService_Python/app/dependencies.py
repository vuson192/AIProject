"""
Dependency injection for FastAPI routes.
Services are created once at startup and shared across requests.
"""
from app.services.ollama_service import OllamaService
from app.services.qdrant_service import QdrantService
from app.services.rag_service import RAGService
from app.services.log_analyzer_service import LogAnalyzerService

# Singletons – initialized in main.py lifespan
_ollama: OllamaService | None = None
_qdrant: QdrantService | None = None
_rag: RAGService | None = None
_log_analyzer: LogAnalyzerService | None = None


def init_services():
    global _ollama, _qdrant, _rag, _log_analyzer
    _ollama = OllamaService()
    _qdrant = QdrantService()
    _rag = RAGService(_ollama, _qdrant)
    _log_analyzer = LogAnalyzerService(_ollama, _qdrant)


async def shutdown_services():
    if _ollama:
        await _ollama.close()
    if _qdrant:
        await _qdrant.close()


def get_ollama() -> OllamaService:
    return _ollama


def get_qdrant() -> QdrantService:
    return _qdrant


def get_rag() -> RAGService:
    return _rag


def get_log_analyzer() -> LogAnalyzerService:
    return _log_analyzer
