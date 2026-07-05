import logging
import uuid
from typing import Optional

from qdrant_client import AsyncQdrantClient
from qdrant_client.models import (
    Distance,
    PointStruct,
    VectorParams,
    ScoredPoint,
    Filter,
)

from app.config import settings

logger = logging.getLogger(__name__)

VECTOR_SIZE = 768  # nomic-embed-text default; change if using different model


class QdrantService:
    """Handles all vector store operations with Qdrant."""

    def __init__(self):
        self.client = AsyncQdrantClient(
            host=settings.qdrant_host,
            port=settings.qdrant_port,
        )
        self.collection = settings.qdrant_collection

    # ─── Collection setup ─────────────────────────────────────────────────────

    async def ensure_collection(self, vector_size: int = VECTOR_SIZE):
        """Create collection if it doesn't exist."""
        exists = await self.client.collection_exists(self.collection)
        if not exists:
            logger.info("Creating Qdrant collection: %s", self.collection)
            await self.client.create_collection(
                collection_name=self.collection,
                vectors_config=VectorParams(
                    size=vector_size,
                    distance=Distance.COSINE,
                ),
            )
        else:
            logger.info("Qdrant collection already exists: %s", self.collection)

    # ─── Ingest ───────────────────────────────────────────────────────────────

    async def upsert_documents(
        self,
        texts: list[str],
        embeddings: list[list[float]],
        metadata: Optional[list[dict]] = None,
    ) -> int:
        """Insert or update documents with their embeddings."""
        await self.ensure_collection(vector_size=len(embeddings[0]))

        points = []
        for i, (text, emb) in enumerate(zip(texts, embeddings)):
            payload = {"text": text}
            if metadata and i < len(metadata):
                payload.update(metadata[i])

            points.append(
                PointStruct(
                    id=str(uuid.uuid4()),
                    vector=emb,
                    payload=payload,
                )
            )

        await self.client.upsert(collection_name=self.collection, points=points)
        logger.info("Upserted %d documents into collection '%s'", len(points), self.collection)
        return len(points)

    # ─── Search ───────────────────────────────────────────────────────────────

    async def search(
        self,
        query_vector: list[float],
        top_k: int = 5,
        score_threshold: float = 0.0,
    ) -> list[ScoredPoint]:
        """Perform vector similarity search."""
        results = await self.client.search(
            collection_name=self.collection,
            query_vector=query_vector,
            limit=top_k,
            score_threshold=score_threshold,
        )
        logger.info("Found %d results for query", len(results))
        return results

    async def close(self):
        await self.client.close()
