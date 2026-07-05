# Orchestration Spring

Spring Boot đóng vai trò **API gateway / orchestration layer**.
Không gọi Ollama trực tiếp — toàn bộ AI được xử lý bởi Python service.

```
Client → Spring Boot (8080) → Python FastAPI (8000) → Ollama / Qdrant
```

## Cấu trúc

```
src/main/java/.../
├── OllamaQwenApplication.java
├── config/
│   └── WebClientConfig.java        # WebClient → Python service (port 8000)
├── controller/
│   └── AIProxyController.java      # Expose REST API cho client
├── service/
│   └── AIProxyService.java         # Proxy calls → Python service
└── dto/
    ├── RagChatRequest.java
    ├── RagChatResponse.java
    └── IngestRequest.java
```

## Endpoints (port 8080)

| Method | Endpoint | Mô tả |
|--------|----------|--------|
| POST | /api/ai/chat | Chat (hỗ trợ RAG qua `use_rag: true`) |
| POST | /api/ai/chat/stream | Chat streaming SSE |
| POST | /api/ai/documents/ingest | Nhập documents vào Qdrant |
| GET  | /api/ai/documents/search?query=&topK= | Semantic search |
| GET  | /api/ai/health | Health check Python service |

## Chạy

```bash
# Python service phải chạy trước ở port 8000

# Windows
gradlew.bat bootRun

# Linux
./gradlew bootRun
```

## Ví dụ

```bash
# Chat thường
curl -X POST http://localhost:8080/api/ai/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Xin chào!"}'

# Chat với RAG
curl -X POST http://localhost:8080/api/ai/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Qdrant là gì?", "use_rag": true, "top_k": 3}'
```
