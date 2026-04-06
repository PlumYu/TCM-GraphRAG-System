---
phase: 04-multi-model-llm-multimodal
verified: 2026-04-06T00:00:00Z
status: human_needed
score: 19/20 must-haves verified
human_verification:
  - test: "Send a greeting like '你好' and confirm tier=light in backend logs; then send '枸杞有什么功效' and confirm tier=heavy"
    expected: "Two different model tiers logged for the two query types"
    why_human: "Runtime log inspection requires running backend and sending real messages"
  - test: "Upload a herb photo via the camera icon in chat. Confirm HerbIdentificationCard renders inline in the AI message with confidence badge and properties table"
    expected: "Card shows drug name, confidence %, nature/flavor/meridian/efficacy from graph"
    why_human: "Requires VLM_API_KEY configured, live VLM API call, and visual UI verification"
  - test: "Upload a tongue photo via the camera icon. Confirm TongueDiagnosisCard renders with the disclaimer '仅供参考，不作为诊断依据' always visible (non-dismissable)"
    expected: "Disclaimer banner shown; tongue_color, coating, tooth_marks, shape, syndromes populated"
    why_human: "Requires VLM_API_KEY, live VLM call, and visual UI check that disclaimer cannot be hidden"
  - test: "Use microphone button (press-and-hold) in Chrome/Edge. Confirm interim transcript appears in input field during recording, and final text stays in the input field after release WITHOUT being auto-submitted"
    expected: "Transcript text in input field, send button still requires explicit click"
    why_human: "Requires microphone permission, browser Web Speech API, and user interaction test"
  - test: "Drag an image file over the chat input area and confirm a dashed blue border appears; drop the file and confirm the ImagePreview card shows with confirm/cancel buttons"
    expected: "Drag-over border visible, ImagePreview overlay with thumbnail and action buttons"
    why_human: "Visual drag-and-drop interaction requires manual browser testing"
---

# Phase 04: Multi-Model LLM + Multimodal Verification Report

**Phase Goal:** Multi-model LLM support with multimodal capabilities (image recognition, voice input, tongue diagnosis)
**Verified:** 2026-04-06T00:00:00Z
**Status:** human_needed
**Re-verification:** No — initial verification

---

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | Multiple LLM providers (Qwen, GLM, DeepSeek) can be configured simultaneously via MODEL_POOL_CONFIG env var | VERIFIED | `model_pool.py` parses JSON array into list[ProviderConfig]; `config.py` has `MODEL_POOL_CONFIG: str = "[]"` |
| 2 | Ollama provider works as a regular provider in ModelPool via OpenAI-compatible API at localhost:11434/v1 | VERIFIED | `build_model_pool_from_config` appends Ollama ProviderConfig when `OLLAMA_ENABLED=True`; defaults correct |
| 3 | When a provider call fails, the system retries 2 times then fails over to next provider by priority | VERIFIED | `_llm_retry = retry(stop=stop_after_attempt(3), ...)` in `llm.py`; `mark_unhealthy` called on retryable errors |
| 4 | Unhealthy providers recover automatically after 60s cooldown | VERIFIED | `ProviderHealth.cooldown_seconds=60.0`; `check_recovery()` resets healthy after elapsed >= cooldown; unit test confirms |
| 5 | triage_node sets model_tier in state; agent_node calls get_llm(tier=...) to route to light/heavy model | VERIFIED | `nodes.py`: `model_tier = "light" if decision.is_chat else "heavy"` returned from triage_node; `llm = get_service("llm_service").get_llm(tier=tier)` in agent_node |
| 6 | Legacy single-provider env vars (LLM_PROVIDER, LLM_API_KEY) still work when MODEL_POOL_CONFIG is empty | VERIFIED | `build_model_pool_from_config` falls back to single HEAVY ProviderConfig from `LLM_PROVIDER`; unit test `test_build_model_pool_from_config_legacy` passes |
| 7 | Unit tests cover ModelPool tier routing, ProviderHealth cooldown recovery, and failover logic | VERIFIED | All 11 tests in `test_model_pool.py` pass |
| 8 | VLM service can send a base64-encoded image to cloud VLM API and receive text analysis | VERIFIED | `vlm_service.py::analyze_image` builds HumanMessage with `data:image/jpeg;base64,...`; calls `ainvoke` |
| 9 | identify_herb_image tool returns herb name, confidence, properties from graph lookup | VERIFIED | `image_tools.py` calls VLM, parses JSON, calls `graph_service.get_drug_details`, builds HerbIdentificationResponse |
| 10 | analyze_tongue_image tool returns structured tongue features and syndrome mapping | VERIFIED | `image_tools.py` calls VLM with TCM tongue prompt, parses JSON into TongueFeature+syndromes |
| 11 | Low-confidence herb identification returns disclaimer text instead of properties | VERIFIED | `confidence < 0.5` branch returns `HerbIdentificationResponse(identified=False, disclaimer="无法确认药材品种，请咨询专业药师")` |
| 12 | VLM provider is configured separately from text LLM providers via VLM_* settings | VERIFIED | `config.py` has `VLM_PROVIDER`, `VLM_API_KEY`, `VLM_BASE_URL`, `VLM_MODEL_NAME` independent of LLM_* vars |
| 13 | Image tools registered in ALL_TOOLS; POST /api/multimodal endpoints exist | VERIFIED | `tools/__init__.py` includes both tools in `ALL_TOOLS`; multimodal router has `/identify-herb`, `/analyze-tongue`, `/transcribe` |
| 14 | VLMService is initialized in lifespan and registered in service registry | VERIFIED | `main.py`: `app.state.vlm_service = VLMService()` and `"vlm_service": app.state.vlm_service` in `register_services()` |
| 15 | New SSE event types (image_processing, image_result, tongue_result) are defined | VERIFIED | `sse_events.py` SSEEventType enum has all three; `useSSEStream.ts` handles all three case branches |
| 16 | useVoiceInput composable provides press-and-hold voice recording with Web Speech API (zh-CN) | VERIFIED | `useVoiceInput.ts`: SpeechRecognition with `lang='zh-CN'`, `interimResults=true`; start/stop on mousedown/mouseup |
| 17 | Voice transcription result goes into input field, NOT auto-submitted (per D-20) | VERIFIED | `Chat.vue::handleVoiceTranscript` sets `userInput.value = text`; no `sendMessage()` call within handler |
| 18 | Feature detection: isSupported flag is false when browser lacks SpeechRecognition API | VERIFIED | `isSupported.value = !!SpeechRecognitionAPI` in composable; button disabled and title shows warning when unsupported |
| 19 | Backend ASR fallback endpoint at POST /api/multimodal/transcribe exists when ASR_ENABLED=true | VERIFIED | `multimodal.py::transcribe_audio` checks `settings.ASR_ENABLED`; returns 503 when disabled; `asr_service.py` exists |
| 20 | Frontend renders HerbIdentificationCard and TongueDiagnosisCard inline in chat flow; drag-and-drop on input area | ? HUMAN | Components exist and wired in Chat.vue; visual confirmation requires browser test |

**Score:** 19/20 truths verified (1 requires human visual confirmation)

---

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `backend/app/services/model_pool.py` | ModelPool, ProviderConfig, ProviderHealth, ModelTier, build_model_pool_from_config | VERIFIED | All 5 classes/functions present; substantive implementation |
| `backend/app/services/llm.py` | Refactored LLMService using ModelPool via constructor injection | VERIFIED | `__init__(self, model_pool: ModelPool)`; no singleton `__new__`; `get_llm(tier=)` |
| `backend/app/core/config.py` | MODEL_POOL_CONFIG, OLLAMA_*, VLM_*, ASR_* settings | VERIFIED | All expected fields present with correct defaults |
| `backend/app/agent/state.py` | model_tier field in AgentState | VERIFIED | `model_tier: str` annotation present |
| `backend/app/agent/nodes.py` | triage_node sets model_tier; agent_node reads tier | VERIFIED | Both wiring points confirmed |
| `backend/tests/test_model_pool.py` | 11 unit tests for ModelPool core logic | VERIFIED | All 11 pass |
| `backend/app/services/vlm_service.py` | VLMService with analyze_image and available property | VERIFIED | Implementation matches spec; base64 encoding correct |
| `backend/app/tools/image_tools.py` | identify_herb_image and analyze_tongue_image tools | VERIFIED | Both @tool decorated, call VLM + graph, return JSON |
| `backend/app/tools/responses.py` | HerbIdentificationResponse, TongueDiagnosisResponse, HerbProperty, TongueFeature | VERIFIED | All 4 models present with correct source Literal fields |
| `backend/tests/test_vlm_service.py` | 3 unit tests for VLMService | VERIFIED | All 3 pass |
| `backend/tests/test_image_tools.py` | 8 unit tests for image tools | VERIFIED | All 8 pass (3 parse tests + 3 herb + 2 tongue) |
| `backend/app/tools/__init__.py` | ALL_TOOLS includes identify_herb_image and analyze_tongue_image | VERIFIED | Both present at positions 8 and 9 in list |
| `backend/app/api/sse_events.py` | IMAGE_PROCESSING, IMAGE_RESULT, TONGUE_RESULT event types | VERIFIED | All 3 enum values present |
| `backend/app/routers/multimodal.py` | POST /identify-herb, POST /analyze-tongue, POST /transcribe | VERIFIED | 3 routes confirmed; Pillow resize, auth via get_current_user |
| `backend/app/main.py` | ModelPool init, VLMService init, multimodal router, ASR service | VERIFIED | All 4 wiring points confirmed |
| `frontend/src/composables/useVoiceInput.ts` | Web Speech API composable with feature detection | VERIFIED | isSupported flag, zh-CN, interimResults, start/stop |
| `backend/app/services/asr_service.py` | Backend ASR fallback (FunASR, gated by ASR_ENABLED) | VERIFIED | Graceful init when disabled/not installed |
| `frontend/src/composables/useImageUpload.ts` | File selection, validation, base64 encoding, preview URL | VERIFIED | Substantive implementation with ALLOWED_TYPES, MAX_FILE_SIZE |
| `frontend/src/components/VoiceRecordButton.vue` | Press-and-hold mic button with recording animation | VERIFIED | mousedown/mouseup handlers, pulse-ring CSS animation, isSupported check |
| `frontend/src/components/ImageUploadButton.vue` | Click-to-upload camera button | VERIFIED | Hidden file input, JPEG/PNG/WebP accept types |
| `frontend/src/components/ImagePreview.vue` | Thumbnail preview with confirm/cancel | VERIFIED | File exists in components directory |
| `frontend/src/components/HerbIdentificationCard.vue` | Herb result card with confidence badge and properties | VERIFIED | confidence badge, showProperties computed, disclaimer fallback |
| `frontend/src/components/TongueDiagnosisCard.vue` | Tongue diagnosis card with always-visible disclaimer | VERIFIED | Disclaimer rendered as part of template (no v-if on disclaimer) |
| `frontend/src/views/Chat.vue` | Extended input area, all new components wired | VERIFIED | Camera left, text center, mic right, ImagePreview overlay, drag-drop handler |
| `frontend/src/composables/useSSEStream.ts` | Handles image_processing, image_result, tongue_result events | VERIFIED | All 3 case branches present |

---

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `nodes.py::triage_node` | `state.py::AgentState.model_tier` | `return {"model_tier": model_tier}` | WIRED | `model_tier = "light" if decision.is_chat else "heavy"` confirmed |
| `nodes.py::agent_node` | `llm.py::LLMService.get_llm` | `get_service("llm_service").get_llm(tier=tier)` | WIRED | `tier = state.get("model_tier", "heavy")` then `get_llm(tier=tier)` |
| `llm.py::LLMService` | `model_pool.py::ModelPool` | constructor injection `self._pool = model_pool` | WIRED | `def __init__(self, model_pool: ModelPool)` stores `self._pool` |
| `main.py::lifespan` | `model_pool.py::ModelPool` | `build_model_pool_from_config(settings)` | WIRED | `model_pool = build_model_pool_from_config(settings)` then `LLMService(model_pool)` |
| `image_tools.py::identify_herb_image` | `vlm_service.py::VLMService.analyze_image` | `get_service("vlm_service").analyze_image()` | WIRED | Confirmed in source |
| `image_tools.py::identify_herb_image` | `graph_service.py::TCMGraphService` | `get_service("graph_service").get_drug_details()` | WIRED | Called on high-confidence identification path |
| `image_tools.py::analyze_tongue_image` | `vlm_service.py::VLMService.analyze_image` | `get_service("vlm_service").analyze_image()` | WIRED | Confirmed in source |
| `tools/__init__.py` | `image_tools.py` | import + ALL_TOOLS list | WIRED | Both tools in `__all__` and `ALL_TOOLS` |
| `main.py` | `routers/multimodal.py` | `app.include_router(..., prefix="/api/multimodal")` | WIRED | Confirmed in main.py |
| `multimodal.py` | `vlm_service.py::VLMService` | `get_service("vlm_service")` | WIRED | Both /identify-herb and /analyze-tongue check `vlm_service.available` |
| `Chat.vue` | `useVoiceInput.ts` | indirect via `VoiceRecordButton.vue` which imports composable | WIRED | VoiceRecordButton imported in Chat.vue; emits `transcript` event |
| `Chat.vue` | `useImageUpload.ts` | `import { useImageUpload }` | WIRED | Direct import; selectFile, clearFile, getBase64 used |
| `Chat.vue` | `backend /api/multimodal/identify-herb` | `fetch("/api/multimodal/identify-herb", ...)` | WIRED | FormData POST confirmed |
| `useSSEStream.ts` | backend SSE events | `case 'image_result'`, `case 'tongue_result'`, `case 'image_processing'` | WIRED | All 3 cases handle the events |

---

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
|----------|--------------|--------|-------------------|--------|
| `nodes.py::agent_node` | `tier` (model routing) | `state.get("model_tier", "heavy")` set by triage_node | Yes — triage_node computes from LLM decision | FLOWING |
| `model_pool.py::ModelPool.get_llm` | ChatOpenAI instance | Filtered + priority-sorted ProviderConfig list | Yes — real ChatOpenAI from config | FLOWING |
| `image_tools.py::identify_herb_image` | herb_name, confidence | VLM API response (mocked in tests) | Yes — real VLM call in production | FLOWING |
| `image_tools.py::identify_herb_image` | properties | `graph_service.get_drug_details(herb_name)` | Yes — Neo4j graph query | FLOWING |
| `Chat.vue` | `msg.herbIdentification` | chatStore `activeHerbIdentification` set by useSSEStream `image_result` handler | Yes — data flows from backend API response | FLOWING |
| `TongueDiagnosisCard.vue` | `disclaimer` prop | Always `"仅供参考，不作为诊断依据"` (hardcoded in TongueDiagnosisResponse default) | Yes — intentionally static safety text | FLOWING |

---

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| ModelPool imports OK | `python -c "from app.services.model_pool import ModelPool, ProviderConfig, ProviderHealth, ModelTier, build_model_pool_from_config; print('OK')"` | OK | PASS |
| LLMService constructor injection | `python -c "from app.services.llm import LLMService; ..."` (no singleton) | __new__: False, _instance: False, model_pool constructor: True | PASS |
| AgentState has model_tier | `python -c "from app.agent.state import AgentState; print('model_tier' in AgentState.__annotations__)"` | True | PASS |
| SSE event types present | `python -c "from app.api.sse_events import SSEEventType; print(SSEEventType.IMAGE_RESULT.value)"` | image_result | PASS |
| ALL_TOOLS includes image tools | `python -c "from app.tools import ALL_TOOLS; ..."` | both identify_herb_image and analyze_tongue_image in list | PASS |
| Multimodal routes registered | `python -c "from app.routers.multimodal import router; print([r.path for r in router.routes])"` | ['/identify-herb', '/analyze-tongue', '/transcribe'] | PASS |
| HerbIdentificationResponse source | `python -c "from app.tools.responses import HerbIdentificationResponse; r = HerbIdentificationResponse(herb_name='test', confidence=0.9, identified=True); print(r.source)"` | vlm | PASS |
| TongueDiagnosisResponse disclaimer default | Default disclaimer field | "仅供参考，不作为诊断依据" | PASS |
| ModelPool unit tests | `cd backend && python -m pytest tests/test_model_pool.py -v` | 11/11 passed | PASS |
| VLM + image tool unit tests | `cd backend && python -m pytest tests/test_vlm_service.py tests/test_image_tools.py -v` | 11/11 passed | PASS |
| Voice transcript in input field (no auto-submit) | `Chat.vue::handleVoiceTranscript` sets `userInput.value = text` only | No `sendMessage()` call | PASS |
| Drag-and-drop handler wired | `handleDrop` in Chat.vue; `@drop.prevent` on input-wrapper | dragover/drop events bound; `handleFileSelected` called | PASS |

---

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|------------|-------------|--------|----------|
| LLM-01 | 04-01 | 系统支持同时配置多个 LLM 供应商，按任务类型智能路由 | SATISFIED | ModelPool with multi-provider JSON config + tier routing implemented |
| LLM-02 | 04-01 | 支持通过 Ollama 使用本地部署的模型 | SATISFIED | Ollama is first-class ProviderConfig in build_model_pool_from_config |
| LLM-03 | 04-01 | 多模型池具备健康监控和自动故障转移 | SATISFIED | ProviderHealth with 60s cooldown; mark_unhealthy; cross-tier fallback |
| LLM-04 | 04-01 | 简单对话路由到轻量模型，复杂推理路由到高能力模型 | SATISFIED | triage_node sets model_tier="light"/"heavy"; agent_node reads it |
| MULT-01 | 04-02, 04-03, 04-05 | 用户可上传中药材照片，系统识别并返回性味归经功效 | SATISFIED | VLMService + identify_herb_image tool + graph lookup + HerbIdentificationCard UI |
| MULT-02 | 04-04, 04-05 | 用户可通过语音输入描述症状，系统转文字后执行检索流程 | SATISFIED | useVoiceInput (Web Speech API) + VoiceRecordButton + ASR backend fallback |
| MULT-03 | 04-02, 04-03, 04-05 | 用户可上传舌诊图片，系统分析舌象特征并映射到中医证型 | SATISFIED | analyze_tongue_image tool + TongueDiagnosisCard with mandatory disclaimer |

All 7 required requirement IDs from all 6 plans are accounted for and satisfied by actual codebase evidence.

---

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| `frontend/src/composables/__tests__/useSSEStream.test.ts` | N/A | No test cases covering image_result, tongue_result, image_processing event handling | Warning | Test suite does not cover new SSE event type branches added in Phase 4 |
| `frontend/src/components/__tests__/` | N/A | No test files for VoiceRecordButton, ImageUploadButton, HerbIdentificationCard, TongueDiagnosisCard | Warning | 5 new frontend components have zero test coverage |

No blocker anti-patterns found. Placeholder/stub patterns absent. All implementations are substantive.

---

### Human Verification Required

#### 1. Multi-model Tier Routing Log Confirmation

**Test:** Start backend and send two messages: a greeting ("你好") and a medical query ("枸杞有什么功效"). Inspect backend logs.
**Expected:** First query logged with `tier=light`; second with `tier=heavy`; different LLM providers or same provider but tier routing visible in structured log output.
**Why human:** Runtime log inspection requires live backend and actual LLM calls.

#### 2. Herb Image Identification End-to-End

**Test:** With `VLM_API_KEY` set in `.env`, upload a photo of a recognizable Chinese herb (e.g., dried goji berries) via the camera button in chat.
**Expected:** HerbIdentificationCard renders inline in the AI message area with: herb name, confidence percentage badge (color-coded), and properties table (nature, flavor, meridian tropism, efficacy) from the knowledge graph.
**Why human:** Requires a configured VLM API key, a live VLM API call, and visual inspection that the card renders correctly within the message flow.

#### 3. Tongue Diagnosis Disclaimer Always Visible

**Test:** Upload a tongue photo and observe the TongueDiagnosisCard.
**Expected:** The disclaimer "仅供参考，不作为诊断依据" is rendered as a permanent banner with no close/dismiss button. Features (tongue color, coating, tooth marks, shape) and syndromes are populated.
**Why human:** Requires VLM API and visual verification that the disclaimer has no dismissal mechanism.

#### 4. Voice Input No Auto-Submit

**Test:** In Chrome or Edge, press and hold the microphone button, speak a symptom description, release the button.
**Expected:** Transcribed text appears in the input text field for editing. The message is NOT sent automatically — user must click Send manually.
**Why human:** Requires browser microphone permission and real-time Web Speech API interaction.

#### 5. Drag-and-Drop Image Preview

**Test:** Drag an image file from the desktop over the chat input area. Observe the border change. Drop the file.
**Expected:** Dashed blue border appears on the input wrapper during drag hover. On drop, ImagePreview overlay appears with thumbnail, filename, and Confirm/Cancel buttons.
**Why human:** Drag-and-drop requires manual browser interaction to verify visual feedback.

---

### Gaps Summary

No gaps found that block goal achievement. All 7 requirement IDs are satisfied by substantive, wired implementations. The 22 test assertions (11 ModelPool + 11 VLM/image) all pass. The two warning-level issues (no frontend component tests, no SSEStream tests for new event types) do not block functionality but represent incomplete test coverage for Phase 4 additions.

The single item requiring human confirmation (Truth #20) covers visual/interactive UI behaviors that cannot be verified programmatically without a running browser session.

---

_Verified: 2026-04-06T00:00:00Z_
_Verifier: Claude (gsd-verifier)_
