import logging
from typing import AsyncGenerator, Optional

import httpx

from app.config import settings

logger = logging.getLogger(__name__)


class OllamaService:
    """Handles communication with Ollama for chat and embeddings."""

    def __init__(self):
        self.base_url = settings.ollama_base_url
        self.chat_model = settings.ollama_chat_model
        self.embed_model = settings.ollama_embed_model
        self._client = httpx.AsyncClient(base_url=self.base_url, timeout=120.0)

    # ─── Chat ─────────────────────────────────────────────────────────────────

    async def chat(
        self,
        user_message: str,
        system_prompt: Optional[str] = None,
        context: Optional[str] = None,
    ) -> str:
        """Send a message to Ollama and return the full response."""
        messages = self._build_messages(user_message, system_prompt, context)
        logger.info("Calling Ollama chat model: %s", self.chat_model)

        response = await self._client.post(
            "/api/chat",
            json={
                "model": self.chat_model,
                "messages": messages,
                "stream": False,
                "options": {"temperature": 0.7},
            },
        )
        response.raise_for_status()
        data = response.json()
        return data["message"]["content"]

    async def chat_stream(
        self,
        user_message: str,
        system_prompt: Optional[str] = None,
        context: Optional[str] = None,
    ) -> AsyncGenerator[str, None]:
        """Stream chat response token by token."""
        messages = self._build_messages(user_message, system_prompt, context)
        logger.info("Streaming from Ollama chat model: %s", self.chat_model)

        async with self._client.stream(
            "POST",
            "/api/chat",
            json={
                "model": self.chat_model,
                "messages": messages,
                "stream": True,
            },
        ) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if line:
                    import json
                    chunk = json.loads(line)
                    token = chunk.get("message", {}).get("content", "")
                    if token:
                        yield token
                    if chunk.get("done"):
                        break

    # ─── Embedding ────────────────────────────────────────────────────────────

    async def embed(self, text: str) -> list[float]:
        """Generate embedding for a text using Ollama."""
        logger.info("Generating embedding with model: %s", self.embed_model)

        response = await self._client.post(
            "/api/embed",
            json={"model": self.embed_model, "input": text},
        )
        response.raise_for_status()
        data = response.json()
        return data["embeddings"][0]

    async def embed_batch(self, texts: list[str], batch_size: int = 50) -> list[list[float]]:
        """
        Generate embeddings for multiple texts using batch API.
        Sends texts in batches to avoid overloading Ollama.
        """
        all_embeddings = []

        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            logger.info(
                "Embedding batch %d/%d (%d texts)",
                i // batch_size + 1,
                (len(texts) + batch_size - 1) // batch_size,
                len(batch),
            )
            response = await self._client.post(
                "/api/embed",
                json={"model": self.embed_model, "input": batch},
            )
            response.raise_for_status()
            data = response.json()
            all_embeddings.extend(data["embeddings"])

        return all_embeddings

    # ─── Helpers ──────────────────────────────────────────────────────────────

    def _build_messages(
        self,
        user_message: str,
        system_prompt: Optional[str],
        context: Optional[str],
    ) -> list[dict]:
        messages = []

        sys_content = system_prompt or "You are a helpful AI assistant."
        if context:
            sys_content += f"\n\nRelevant context:\n{context}"

        messages.append({"role": "system", "content": sys_content})
        messages.append({"role": "user", "content": user_message})
        return messages

    async def close(self):
        await self._client.aclose()
