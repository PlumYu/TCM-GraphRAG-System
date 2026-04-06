---
plan: "04-02"
phase: "04-multi-model-llm-multimodal"
status: complete
started: 2026-04-06
completed: 2026-04-06
---

## Summary

Created VLM (Vision-Language Model) service and multimodal agent tools for herb image recognition and tongue diagnosis.

## What Was Built

- **VLMService** (`backend/app/services/vlm_service.py`): Wraps ChatOpenAI for VLM API calls with base64 image encoding. Configured separately from text LLM via VLM_* env vars. Graceful degradation when API key not set.
- **Response Models** (`backend/app/tools/responses.py`): Added `HerbIdentificationResponse`, `TongueDiagnosisResponse`, `HerbProperty`, `TongueFeature` — all follow project Pydantic conventions with `source: Literal["vlm"]` field.
- **Image Tools** (`backend/app/tools/image_tools.py`): Two agent tools — `identify_herb_image` (VLM identification + Neo4j graph lookup for properties) and `analyze_tongue_image` (VLM tongue feature extraction + syndrome mapping). Both return structured JSON with disclaimers.
- **Config** (`backend/app/core/config.py`): Added VLM_PROVIDER, VLM_API_KEY, VLM_BASE_URL, VLM_MODEL_NAME, MAX_IMAGE_SIZE, IMAGE_MAX_DIMENSION settings.
- **Unit Tests**: 11 tests covering VLMService init/availability, image tool JSON parsing, graph lookup integration, low-confidence disclaimer, and error handling.

## Key Files

### Created
- `backend/app/services/vlm_service.py`
- `backend/app/tools/image_tools.py`
- `backend/tests/test_vlm_service.py`
- `backend/tests/test_image_tools.py`

### Modified
- `backend/app/tools/responses.py`
- `backend/app/core/config.py`

## Decisions

- VLM provider is configured independently from text LLM providers (D-16)
- Low confidence (< 0.5) returns disclaimer instead of properties (D-15)
- Tongue diagnosis disclaimer is always present and non-dismissable (D-23)
- Tools return JSON strings (not Pydantic models) for LangGraph ToolMessage compatibility

## Self-Check: PASSED

- [x] VLMService initializes with/without API key
- [x] identify_herb_image returns structured response with graph properties
- [x] analyze_tongue_image returns tongue features and syndromes
- [x] Low confidence triggers disclaimer
- [x] All 11 unit tests pass
- [x] ruff check passes
