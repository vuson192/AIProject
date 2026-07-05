package com.example.ollamaqwen.dto;

import lombok.Data;
import java.util.List;

@Data
public class RagChatResponse {
    private String response;
    private String model;
    private List<String> sources;
}
