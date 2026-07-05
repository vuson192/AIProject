package com.example.ollamaqwen.controller;

import com.example.ollamaqwen.dto.LogAnalyzeInlineRequest;
import com.example.ollamaqwen.dto.LogAnalyzeRequest;
import com.example.ollamaqwen.dto.LogIngestRequest;
import lombok.RequiredArgsConstructor;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.http.client.MultipartBodyBuilder;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.multipart.MultipartFile;
import org.springframework.web.reactive.function.BodyInserters;
import org.springframework.web.reactive.function.client.WebClient;
import reactor.core.publisher.Mono;

import java.util.Map;

/**
 * Proxy log analysis endpoints → Python service.
 */
@RestController
@RequestMapping("/api/ai/logs")
@RequiredArgsConstructor
public class LogAnalyzerController {

    @Qualifier("aiServiceWebClient")
    private final WebClient aiServiceWebClient;

    /**
     * POST /api/ai/logs/ingest
     * Nhập log vào hệ thống (chunk → embed → Qdrant).
     */
    @PostMapping("/ingest")
    public Mono<ResponseEntity<Map>> ingestLogs(@RequestBody LogIngestRequest request) {
        return aiServiceWebClient.post()
                .uri("/api/logs/ingest")
                .bodyValue(request)
                .retrieve()
                .bodyToMono(Map.class)
                .map(ResponseEntity::ok);
    }

    /**
     * POST /api/ai/logs/analyze
     * Query log đã ingest: search → AI phân tích nguyên nhân.
     */
    @PostMapping("/analyze")
    public Mono<ResponseEntity<Map>> analyzeLogs(@RequestBody LogAnalyzeRequest request) {
        return aiServiceWebClient.post()
                .uri("/api/logs/analyze")
                .bodyValue(request)
                .retrieve()
                .bodyToMono(Map.class)
                .map(ResponseEntity::ok);
    }

    /**
     * POST /api/ai/logs/analyze-inline
     * Paste log trực tiếp + hỏi → AI trả lời ngay (không cần ingest).
     */
    @PostMapping("/analyze-inline")
    public Mono<ResponseEntity<Map>> analyzeInline(@RequestBody LogAnalyzeInlineRequest request) {
        return aiServiceWebClient.post()
                .uri("/api/logs/analyze-inline")
                .bodyValue(request)
                .retrieve()
                .bodyToMono(Map.class)
                .map(ResponseEntity::ok);
    }

    /**
     * POST /api/ai/logs/upload
     * Upload file log trực tiếp → ingest vào Qdrant.
     */
    @PostMapping(value = "/upload", consumes = MediaType.MULTIPART_FORM_DATA_VALUE)
    public Mono<ResponseEntity<Map>> uploadLogFile(
            @RequestParam("file") MultipartFile file,
            @RequestParam(value = "source", required = false) String source,
            @RequestParam(value = "chunk_size", defaultValue = "10") int chunkSize
    ) {
        MultipartBodyBuilder builder = new MultipartBodyBuilder();
        builder.part("file", file.getResource());
        if (source != null) builder.part("source", source);
        builder.part("chunk_size", String.valueOf(chunkSize));

        return aiServiceWebClient.post()
                .uri("/api/logs/upload")
                .contentType(MediaType.MULTIPART_FORM_DATA)
                .body(BodyInserters.fromMultipartData(builder.build()))
                .retrieve()
                .bodyToMono(Map.class)
                .map(ResponseEntity::ok);
    }

    /**
     * POST /api/ai/logs/upload-and-analyze
     * Upload file log + hỏi ngay trong 1 request.
     */
    @PostMapping(value = "/upload-and-analyze", consumes = MediaType.MULTIPART_FORM_DATA_VALUE)
    public Mono<ResponseEntity<Map>> uploadAndAnalyze(
            @RequestParam("file") MultipartFile file,
            @RequestParam("query") String query,
            @RequestParam(value = "top_k", defaultValue = "5") int topK,
            @RequestParam(value = "source", required = false) String source,
            @RequestParam(value = "chunk_size", defaultValue = "10") int chunkSize
    ) {
        MultipartBodyBuilder builder = new MultipartBodyBuilder();
        builder.part("file", file.getResource());
        builder.part("query", query);
        builder.part("top_k", String.valueOf(topK));
        if (source != null) builder.part("source", source);
        builder.part("chunk_size", String.valueOf(chunkSize));

        return aiServiceWebClient.post()
                .uri("/api/logs/upload-and-analyze")
                .contentType(MediaType.MULTIPART_FORM_DATA)
                .body(BodyInserters.fromMultipartData(builder.build()))
                .retrieve()
                .bodyToMono(Map.class)
                .map(ResponseEntity::ok);
    }
}
