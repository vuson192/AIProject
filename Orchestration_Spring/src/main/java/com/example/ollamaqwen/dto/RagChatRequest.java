package com.example.ollamaqwen.dto;

import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.Data;

@Data
public class RagChatRequest {
    private String message;

    @JsonProperty("system_prompt")
    private String systemPrompt;

    @JsonProperty("use_rag")
    private boolean useRag = false;

    @JsonProperty("top_k")
    private int topK = 3;
}
