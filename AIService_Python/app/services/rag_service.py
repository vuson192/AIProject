import logging
from typing import Optional

from app.services.ollama_service import OllamaService
from app.services.qdrant_service import QdrantService

logger = logging.getLogger(__name__)


class RAGService:
    """
    Retrieval-Augmented Generation:
    1. Embed user query with Ollama
    2. Retrieve top-k similar chunks from Qdrant
    3. Inject context into prompt and call Ollama chat
    """

    def __init__(self, ollama: OllamaService, qdrant: QdrantService):
        self.ollama = ollama
        self.qdrant = qdrant

    async def query(
        self,
        user_message: str,
        system_prompt: Optional[str] = None,
        top_k: int = 3,
        score_threshold: float = 0.0,
    ) -> tuple[str, list[str]]:
        """
        Run RAG pipeline.
        Returns (answer, list_of_source_texts)
        """
        # Step 1: Embed query
        query_embedding = await self.ollama.embed(user_message)

        # Step 2: Retrieve relevant chunks
        results = await self.qdrant.search(
            query_vector=query_embedding,
            top_k=top_k,
            score_threshold=score_threshold,
        )

        sources = [r.payload.get("text", "") for r in results]
        context = "\n\n---\n\n".join(sources) if sources else ""

        if context:
            logger.info("RAG: retrieved %d chunks for context", len(sources))
        else:
            logger.info("RAG: no relevant chunks found, answering from model knowledge")

        # Step 3: Generate answer with context
        answer = await self.ollama.chat(
            user_message=user_message,
            system_prompt=system_prompt,
            context=context if context else None,
        )

        return answer, sources
