---
plan: "04-04"
phase: "04-multi-model-llm-multimodal"
status: complete
started: 2026-04-06
completed: 2026-04-06
---

## Summary

Implemented voice input via Web Speech API composable and optional backend ASR fallback.

## What Was Built

- **useVoiceInput Composable** (`frontend/src/composables/useVoiceInput.ts`): Press-and-hold voice recording with Web Speech API (zh-CN), interim transcript display, feature detection, and backend ASR fallback method.
- **ASRService** (`backend/app/services/asr_service.py`): Optional FunASR-based backend ASR on CPU. Gracefully unavailable when FunASR not installed.
- **Transcribe Endpoint** (`backend/app/routers/multimodal.py`): POST `/api/multimodal/transcribe` for backend ASR fallback.
- **Config** (`backend/app/core/config.py`): Added ASR_ENABLED and ASR_MODEL settings.
- **Lifespan** (`backend/app/main.py`): ASR service initialized and registered.

## Key Design Decisions

- Transcript goes into input field ref, NOT auto-submitted (D-20)
- Web Speech API is primary path (zero backend cost, D-17)
- FunASR runs on CPU to avoid CUDA conflict with embedding model (Pitfall 7)
- ASR is fully optional — system works without it

## Key Files

### Created
- `frontend/src/composables/useVoiceInput.ts`
- `backend/app/services/asr_service.py`

### Modified
- `backend/app/routers/multimodal.py`
- `backend/app/core/config.py`
- `backend/app/main.py`

## Self-Check: PASSED

- [x] useVoiceInput composable with Web Speech API
- [x] Feature detection for browser support
- [x] Interim transcript in real-time
- [x] Backend ASR fallback endpoint
- [x] ASR service gracefully unavailable
- [x] ruff check passes
