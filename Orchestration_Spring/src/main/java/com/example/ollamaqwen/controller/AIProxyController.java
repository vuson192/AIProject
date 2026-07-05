package com.example.ollamaqwen.controller;

import com.example.ollamaqwen.dto.IngestRequest;
import com.example.ollamaqwen.dto.RagChatRequest;
import com.example.ollamaqwen.dto.RagChatResponse;
import com.example.ollamaqwen.service.AIProxyService;
import lombok.RequiredArgsConstructor;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import reactor.core.publisher.Flux;
import reactor.core.publisher.Mono;

import java.util.Map;

/**
 * Orchestration endpoints: Spring Boot acts as API gateway,
 * delegating AI work to the Python service.
 */
@RestController
@RequestMapping("/api/ai")
@RequiredArgsConstructor
public class AIProxyController {

    private final AIProxyService aiProxyService;

    // ─── Chat ─────────────────────────────────────────────────────────────────

    /**
     * POST /api/ai/chat
     * Forward chat request to Python service (supports RAG).
     */
    @PostMapping("/chat")
    public Mono<ResponseEntity<RagChatResponse>> chat(@RequestBody RagChatRequest request) {
        return aiProxyService.chat(request)
                .map(ResponseEntity::ok);
    }

    /**
     * POST /api/ai/chat/stream
     * Forward streaming chat request (SSE).
     */
    @PostMapping(value = "/chat/stream", produces = MediaType.TEXT_EVENT_STREAM_VALUE)
    public Flux<String> chatStream(@RequestBody RagChatRequest request) {
        return aiProxyService.chatStream(request);
    }

    // ─── Documents ────────────────────────────────────────────────────────────

    /**
     * POST /api/ai/documents/ingest
     * Ingest documents into Qdrant via Python service.
     */
    @PostMapping("/documents/ingest")
    public Mono<ResponseEntity<Map>> ingest(@RequestBody IngestRequest request) {
        return aiProxyService.ingestDocuments(request)
                .map(ResponseEntity::ok);
    }

    /**
     * GET /api/ai/documents/search?query=...&topK=5
     * Semantic search via Python service.
     */
    @GetMapping("/documents/search")
    public Mono<ResponseEntity<Map>> search(
            @RequestParam String query,
            @RequestParam(defaultValue = "5") int topK) {
        return aiProxyService.searchDocuments(query, topK)
                .map(ResponseEntity::ok);
    }

    // ─── Health ───────────────────────────────────────────────────────────────

    /**
     * GET /api/ai/health
     * Check Python AI service health.
     */
    @GetMapping("/health")
    public Mono<ResponseEntity<Map>> health() {
        return aiProxyService.healthCheck()
                .map(ResponseEntity::ok);
    }
}
