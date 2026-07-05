package com.example.ollamaqwen.dto;

import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.Data;

@Data
public class LogAnalyzeRequest {
    private String query;

    @JsonProperty("top_k")
    private int topK = 5;

    @JsonProperty("score_threshold")
    private float scoreThreshold = 0.3f;
}
