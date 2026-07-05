import logging
import re
from typing import Optional

from app.services.ollama_service import OllamaService
from app.services.qdrant_service import QdrantService

logger = logging.getLogger(__name__)

# Qdrant collection riêng cho logs
LOG_COLLECTION = "application_logs"


class LogAnalyzerService:
    """
    Service phân tích log:
    1. Chunk log text theo từng dòng/block
    2. Embed và lưu vào Qdrant (collection riêng cho logs)
    3. Query log bằng natural language → tìm đoạn liên quan → AI phân tích
    """

    def __init__(self, ollama: OllamaService, qdrant: QdrantService):
        self.ollama = ollama
        self.qdrant = qdrant
        self.collection = LOG_COLLECTION

    # ─── Ingest logs ──────────────────────────────────────────────────────────

    async def ingest_logs(
        self,
        log_text: str,
        source: Optional[str] = None,
        chunk_size: int = 10,
    ) -> int:
        """
        Parse log text thành chunks rồi embed + lưu Qdrant.
        - chunk_size: số dòng mỗi chunk (default 10 dòng/chunk)
        """
        chunks = self._chunk_log(log_text, chunk_size=chunk_size)
        if not chunks:
            return 0

        logger.info("Ingesting %d log chunks (source=%s)", len(chunks), source)

        embeddings = await self.ollama.embed_batch(chunks)

        # Metadata cho mỗi chunk
        metadata = [
            {"source": source or "unknown", "chunk_index": i, "type": "log"}
            for i in range(len(chunks))
        ]

        # Override collection tạm
        original_collection = self.qdrant.collection
        self.qdrant.collection = self.collection
        try:
            count = await self.qdrant.upsert_documents(
                texts=chunks, embeddings=embeddings, metadata=metadata
            )
        finally:
            self.qdrant.collection = original_collection

        return count

    # ─── Analyze logs ─────────────────────────────────────────────────────────

    async def analyze(
        self,
        query: str,
        top_k: int = 5,
        score_threshold: float = 0.3,
    ) -> dict:
        """
        1. Embed query
        2. Search log chunks trong Qdrant
        3. Đưa context vào Ollama để phân tích
        """
        # Step 1: embed query
        query_embedding = await self.ollama.embed(query)

        # Step 2: search relevant log chunks
        original_collection = self.qdrant.collection
        self.qdrant.collection = self.collection
        try:
            results = await self.qdrant.search(
                query_vector=query_embedding,
                top_k=top_k,
                score_threshold=score_threshold,
            )
        finally:
            self.qdrant.collection = original_collection

        if not results:
            return {
                "analysis": "Không tìm thấy log nào liên quan đến query.",
                "relevant_logs": [],
                "query": query,
            }

        # Step 3: build context từ log chunks
        relevant_logs = []
        for r in results:
            relevant_logs.append({
                "text": r.payload.get("text", ""),
                "score": r.score,
                "source": r.payload.get("source", "unknown"),
            })

        log_context = "\n\n---LOG CHUNK---\n\n".join(
            [r["text"] for r in relevant_logs]
        )

        # Step 4: Ollama phân tích
        system_prompt = (
            "You are a senior DevOps / backend engineer analyzing application logs. "
            "Given the relevant log chunks below, analyze the issue described in the user's question. "
            "Identify:\n"
            "1. Root cause (nguyên nhân gốc)\n"
            "2. Error pattern (mẫu lỗi lặp lại)\n"
            "3. Severity (mức độ nghiêm trọng: LOW / MEDIUM / HIGH / CRITICAL)\n"
            "4. Suggested fix (đề xuất sửa)\n\n"
            "Trả lời bằng tiếng Việt, ngắn gọn, đi thẳng vào vấn đề."
        )

        analysis = await self.ollama.chat(
            user_message=query,
            system_prompt=system_prompt,
            context=log_context,
        )

        return {
            "analysis": analysis,
            "relevant_logs": relevant_logs,
            "query": query,
            "chunks_found": len(relevant_logs),
        }

    # ─── Analyze inline (không cần ingest trước) ──────────────────────────────

    async def analyze_inline(
        self,
        log_text: str,
        query: str,
    ) -> dict:
        """
        Phân tích log trực tiếp KHÔNG qua Qdrant.
        Dùng khi log ngắn, muốn kết quả nhanh, không cần lưu.
        """
        system_prompt = (
            "You are a senior DevOps / backend engineer analyzing application logs. "
            "The user provides raw log text and a question. Analyze and identify:\n"
            "1. Root cause (nguyên nhân gốc)\n"
            "2. Error pattern (mẫu lỗi)\n"
            "3. Severity: LOW / MEDIUM / HIGH / CRITICAL\n"
            "4. Suggested fix\n\n"
            "Trả lời bằng tiếng Việt."
        )

        analysis = await self.ollama.chat(
            user_message=query,
            system_prompt=system_prompt,
            context=log_text,
        )

        return {
            "analysis": analysis,
            "query": query,
            "mode": "inline",
        }

    # ─── Helpers ──────────────────────────────────────────────────────────────

    def _chunk_log(self, log_text: str, chunk_size: int = 10) -> list[str]:
        """
        Split log thành chunks.
        Ưu tiên chunk theo stacktrace block, fallback theo số dòng.
        """
        lines = log_text.strip().splitlines()
        if not lines:
            return []

        chunks = []
        current_chunk = []

        for line in lines:
            current_chunk.append(line)
            # Nếu đủ chunk_size hoặc gặp dòng trống (separator giữa log entries)
            if len(current_chunk) >= chunk_size or (
                line.strip() == "" and len(current_chunk) > 2
            ):
                chunks.append("\n".join(current_chunk))
                current_chunk = []

        # Chunk cuối
        if current_chunk:
            chunks.append("\n".join(current_chunk))

        return chunks
