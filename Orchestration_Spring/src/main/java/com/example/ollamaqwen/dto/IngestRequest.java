package com.example.ollamaqwen.dto;

import lombok.Data;
import java.util.List;
import java.util.Map;

@Data
public class IngestRequest {
    private List<String> documents;
    private List<Map<String, Object>> metadata;
}
