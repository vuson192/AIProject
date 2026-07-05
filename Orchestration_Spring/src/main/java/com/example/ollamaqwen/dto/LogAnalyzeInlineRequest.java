package com.example.ollamaqwen.dto;

import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.Data;

@Data
public class LogAnalyzeInlineRequest {
    @JsonProperty("log_text")
    private String logText;

    private String query;
}
