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

@RestController
@RequestMapping("/api/ai")
@RequiredArgsConstructor
public class AIProxyController {

    private final AIProxyService aiProxyService;

    @PostMapping("/chat")
    public Mono<ResponseEntity<RagChatResponse>> chat(@RequestBody RagChatRequest request) {
        return aiProxyService.chat(request).map(ResponseEntity::ok);
    }

    @PostMapping(value = "/chat/stream", produces = MediaType.TEXT_EVENT_STREAM_VALUE)
    public Flux<String> chatStream(@RequestBody RagChatRequest request) {
        return aiProxyService.chatStream(request);
    }

    @PostMapping("/documents/ingest")
    public Mono<ResponseEntity<Map>> ingest(@RequestBody IngestRequest request) {
        return aiProxyService.ingestDocuments(request).map(ResponseEntity::ok);
    }

    @GetMapping("/documents/search")
    public Mono<ResponseEntity<Map>> search(
            @RequestParam String query,
            @RequestParam(defaultValue = "5") int topK) {
        return aiProxyService.searchDocuments(query, topK).map(ResponseEntity::ok);
    }

    @GetMapping("/health")
    public Mono<ResponseEntity<Map>> health() {
        return aiProxyService.healthCheck().map(ResponseEntity::ok);
    }
}
