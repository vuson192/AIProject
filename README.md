# AI_Project

Kiến trúc đầy đủ:

```
Client
  │
  ▼
Spring Boot (port 8080)          ← Orchestration_Spring/
  │  - REST API gateway
  │  - Auth / rate limit / logging
  │  - Direct Ollama chat (Spring AI)
  │  - Proxy → Python service
  │
  ▼
Python FastAPI (port 8000)       ← AIService_Python/
  │  - Chat API (qwen3:8b)
  │  - Embedding API (nomic-embed-text)
  │  - RAG pipeline
  │  - Document ingest
  │
  ├──▶ Ollama (port 11434)
  │       └─ qwen3:8b  (chat)
  │       └─ nomic-embed-text  (embedding)
  │
  └──▶ Qdrant (port 6333)
           └─ Vector store (knowledge_base collection)
```

## Quickstart

### 1. Khởi động Ollama + Qdrant

```bash
docker-compose up -d
```

### 2. Pull models vào Ollama

```bash
docker exec -it ollama ollama pull qwen3:8b
docker exec -it ollama ollama pull nomic-embed-text
```

### 3. Chạy Python service

```bash
cd AIService_Python
cp .env.example .env
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Swagger UI: http://localhost:8000/docs

### 4. Chạy Spring Boot

```bash
cd Orchestration_Spring
mvn spring-boot:run
```

---

## API Overview

### Python service (port 8000)

| Method | Endpoint | Mô tả |
|--------|----------|--------|
| POST | /api/chat | Chat với qwen3:8b |
| POST | /api/chat/stream | Chat streaming (SSE) |
| POST | /api/embed | Tạo embedding vector |
| POST | /api/documents/ingest | Nhập documents vào Qdrant |
| POST | /api/documents/search | Semantic search |
| GET  | /health | Health check |

### Spring Boot (port 8080)

| Method | Endpoint | Mô tả |
|--------|----------|--------|
| POST | /api/chat | Chat trực tiếp qua Spring AI |
| POST | /api/chat/stream | Stream qua Spring AI |
| GET  | /api/chat/simple?message= | Quick test |
| POST | /api/ai/chat | Chat proxy → Python (hỗ trợ RAG) |
| POST | /api/ai/chat/stream | Stream proxy → Python |
| POST | /api/ai/documents/ingest | Ingest proxy → Python |
| GET  | /api/ai/documents/search | Search proxy → Python |
| GET  | /api/ai/health | Health Python service |

---

## Ví dụ RAG workflow

```bash
# 1. Ingest tài liệu
curl -X POST http://localhost:8000/api/documents/ingest \
  -H "Content-Type: application/json" \
  -d '{
    "documents": [
      "Spring Boot là framework Java phổ biến để xây dựng REST API.",
      "Qdrant là vector database hiệu năng cao, hỗ trợ cosine similarity."
    ]
  }'

# 2. Chat với RAG
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Qdrant dùng để làm gì?",
    "use_rag": true,
    "top_k": 2
  }'
```
