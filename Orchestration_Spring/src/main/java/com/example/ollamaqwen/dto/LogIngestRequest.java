package com.example.ollamaqwen.dto;

import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.Data;

@Data
public class LogIngestRequest {
    @JsonProperty("log_text")
    private String logText;

    private String source;

    @JsonProperty("chunk_size")
    private int chunkSize = 10;
}
