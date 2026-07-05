package com.example.ollamaqwen.service;

import com.example.ollamaqwen.dto.IngestRequest;
import com.example.ollamaqwen.dto.RagChatRequest;
import com.example.ollamaqwen.dto.RagChatResponse;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.stereotype.Service;
import org.springframework.web.reactive.function.client.WebClient;
import reactor.core.publisher.Flux;
import reactor.core.publisher.Mono;

import java.util.Map;

/**
 * Proxy service: Spring Boot orchestration layer → Python AI service.
 * Handles chat (with/without RAG), document ingest, and semantic search.
 */
@Slf4j
@Service
@RequiredArgsConstructor
public class AIProxyService {

    @Qualifier("aiServiceWebClient")
    private final WebClient aiServiceWebClient;

    // ─── Chat ─────────────────────────────────────────────────────────────────

    public Mono<RagChatResponse> chat(RagChatRequest request) {
        log.info("Forwarding chat request to Python AI service (useRag={})", request.isUseRag());
        return aiServiceWebClient.post()
                .uri("/api/chat")
                .bodyValue(request)
                .retrieve()
                .bodyToMono(RagChatResponse.class);
    }

    public Flux<String> chatStream(RagChatRequest request) {
        log.info("Forwarding streaming chat request to Python AI service");
        return aiServiceWebClient.post()
                .uri("/api/chat/stream")
                .bodyValue(request)
                .retrieve()
                .bodyToFlux(String.class);
    }

    // ─── Documents ────────────────────────────────────────────────────────────

    public Mono<Map> ingestDocuments(IngestRequest request) {
        log.info("Forwarding ingest request: {} documents", request.getDocuments().size());
        return aiServiceWebClient.post()
                .uri("/api/documents/ingest")
                .bodyValue(request)
                .retrieve()
                .bodyToMono(Map.class);
    }

    public Mono<Map> searchDocuments(String query, int topK) {
        log.info("Forwarding search request: '{}'", query);
        Map<String, Object> body = Map.of("query", query, "top_k", topK);
        return aiServiceWebClient.post()
                .uri("/api/documents/search")
                .bodyValue(body)
                .retrieve()
                .bodyToMono(Map.class);
    }

    // ─── Health ───────────────────────────────────────────────────────────────

    public Mono<Map> healthCheck() {
        return aiServiceWebClient.get()
                .uri("/health")
                .retrieve()
                .bodyToMono(Map.class);
    }
}
