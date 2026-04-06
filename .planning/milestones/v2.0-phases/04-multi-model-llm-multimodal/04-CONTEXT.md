# Phase 4: Multi-Model LLM & Multimodal - Context

**Gathered:** 2026-04-06
**Status:** Ready for planning

<domain>
## Phase Boundary

The system supports multiple LLM providers with intelligent routing, local model inference, and multimodal inputs (image and voice) for richer diagnostic interactions. This phase covers: multi-provider model pool with routing (LLM-01/LLM-04), Ollama local model (LLM-02), health monitoring and failover (LLM-03), herb image recognition (MULT-01), voice input (MULT-02), and tongue diagnosis (MULT-03).

</domain>

<decisions>
## Implementation Decisions

### A. Multi-Model Routing Strategy
- **D-01:** Self-built ModelPool, NOT LiteLLM — extend existing `LLMService.PROVIDER_CONFIGS` pattern to support multiple simultaneous providers with a unified `ModelPool` class
- **D-02:** Routing logic reuses `triage_node` — `is_chat=True` routes to lightweight model (e.g., qwen-turbo, deepseek-chat), `is_chat=False` routes to high-capability model (e.g., qwen-plus, glm-4)
- **D-03:** Each provider entry in ModelPool has: name, base_url, api_key, model_name, tier (light/heavy), priority, enabled flag
- **D-04:** `LLMService` refactored to use ModelPool internally — `get_llm(tier="light"|"heavy")` replaces single `get_llm()`

### B. Ollama Local Model
- **D-05:** Ollama treated as a regular provider in ModelPool — same interface as cloud providers via OpenAI-compatible API (`http://localhost:11434/v1`)
- **D-06:** Default recommended model: `qwen2.5:7b` — best Chinese capability at consumer GPU VRAM budget
- **D-07:** Ollama provider config: `{"base_url": "http://localhost:11434/v1", "default_model": "qwen2.5:7b", "tier": "heavy"}`
- **D-08:** Ollama availability is optional — if not running, ModelPool skips it silently (same as any unavailable provider)

### C. Health Monitoring & Failover
- **D-09:** Passive detection only — no background health pings. Provider marked unhealthy when a call fails
- **D-10:** Retry then switch: retry same provider 2 times (existing tenacity pattern), then failover to next provider by priority
- **D-11:** Unhealthy providers get a cooldown period (e.g., 60s), after which they're retried on next request
- **D-12:** Failover order follows priority field in provider config — user configures preferred order via env/config

### D. Herb Image Recognition
- **D-13:** Use cloud VLM API (qwen-vl-plus or similar) — no local VRAM cost, better accuracy
- **D-14:** Recognition flow: user uploads image → VLM API returns herb name → search Neo4j Drug node by name → return full properties (性味归经, 功效)
- **D-15:** Implement as a new Agent tool `identify_herb_image` — VLM call + graph lookup, same pattern as existing tools
- **D-16:** VLM provider configured separately from text LLM providers — `VLM_PROVIDER`, `VLM_API_KEY`, `VLM_BASE_URL`, `VLM_MODEL_NAME` settings

### E. Voice Input
- **D-17:** Browser Web Speech API as primary — zero backend cost, modern browsers all support
- **D-18:** Backend ASR fallback (Whisper/FunASR) when browser Speech API unavailable — configurable via `ASR_ENABLED` setting
- **D-19:** UI interaction: press-and-hold to record — simple, unambiguous start/stop
- **D-20:** Voice → text result injected into Chat input field, then user confirms/edits before sending — not auto-submit

### F. Tongue Diagnosis
- **D-21:** Reuse VLM API (same as herb recognition) with specialized prompt for tongue feature extraction
- **D-22:** Output: structured features (舌色, 舌苔, 齿痕, 舌形) → mapped to TCM syndrome patterns via prompt
- **D-23:** Positioned as "辅助参考" — UI must show disclaimer "仅供参考，不作为诊断依据"
- **D-24:** Implement as Agent tool `analyze_tongue_image` — VLM call with TCM tongue diagnosis prompt

### G. Frontend Multimodal UI
- **D-25:** Extend Chat.vue input area — add image upload button and voice record button next to text input
- **D-26:** Image/voice recognition results rendered as special messages in conversation flow (not separate page/modal)
- **D-27:** Image upload: click to select file or drag-and-drop, preview thumbnail before sending
- **D-28:** Voice recording: press-and-hold microphone button, release to transcribe, text appears in input field

### Claude's Discretion
- Exact ModelPool data structure and configuration file format
- VLM prompt engineering for herb identification and tongue diagnosis
- ASR fallback implementation details (Whisper model size, FunASR vs Whisper choice)
- Specific lightweight vs heavy model mapping defaults
- SSE event types for image/voice processing progress
- Error UX for failed image recognition or voice transcription

</decisions>

<specifics>
## Specific Ideas

- ModelPool should degrade gracefully: if all cloud providers fail and Ollama is available, use it; if nothing available, return clear error
- VLM herb recognition should return confidence level — low confidence triggers "无法确认，请咨询专业药师" disclaimer
- Voice input should feel native — recording indicator animation, waveform visualization during recording
- Tongue diagnosis disclaimer must be prominent and non-dismissable (always visible with results)

</specifics>

<canonical_refs>
## Canonical References

No external specs — requirements are fully captured in decisions above and in project planning files.

### Project planning
- `.planning/REQUIREMENTS.md` — LLM-01~LLM-04, MULT-01~MULT-03 requirement definitions
- `.planning/ROADMAP.md` — Phase 4 success criteria and scope
- `.planning/STATE.md` — Blockers: LiteLLM security concern (avoided by D-01), VRAM budget unverified

### Existing code
- `backend/app/services/llm.py` — Current LLMService singleton with PROVIDER_CONFIGS, must be refactored
- `backend/app/agent/nodes.py` — triage_node is_chat field used for routing (D-02)
- `backend/app/agent/state.py` — AgentState TypedDict, may need new fields for multimodal
- `backend/app/tools/__init__.py` — ALL_TOOLS list, new tools registered here
- `backend/app/core/config.py` — Settings class, new VLM/ASR/Ollama settings added here

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `LLMService.PROVIDER_CONFIGS` dict pattern — extend for ModelPool multi-provider registry
- `_is_retryable_llm_error` + tenacity retry — reuse for failover logic
- `triage_node` is_chat classification — direct input for model tier routing
- `ToolNode` + `ALL_TOOLS` pattern — new multimodal tools follow same registration
- `SSEEventType` enum — extend with image/voice event types
- `VectorService` FP16 pattern — reference for VRAM management if local VLM needed

### Established Patterns
- Service singleton via `__new__` → refactor ModelPool to lifespan DI (Phase 1 D-01 pattern)
- Tools access services via `get_service()` registry — new tools follow same pattern
- Pydantic response models with `source` field — new tool responses follow same convention
- `ChatOpenAI` as universal LLM interface — Ollama uses same interface

### Integration Points
- `agent_node` calls `get_service("llm_service").get_llm()` — must support `get_llm(tier=...)` after refactor
- `main.py` lifespan — ModelPool initialization, VLM service initialization
- `Chat.vue` input area — image/voice buttons added here
- `useSSEStream.ts` — may need to handle new event types for image/voice results
- `chatStore.ts` — may need new state for image upload and voice recording

</code_context>

<deferred>
## Deferred Ideas

- 脉诊数据输入 (DIAG-01) — v2 backlog, requires hardware integration
- 模型微调 — out of scope, compute cost and data quality concerns
- 多轮问诊引导 (DIAG-02) — v2 backlog, separate from multimodal
- Provider usage analytics dashboard — future enhancement

</deferred>

---

*Phase: 04-multi-model-llm-multimodal*
*Context gathered: 2026-04-06*
