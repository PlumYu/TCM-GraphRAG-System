# Phase 4: Multi-Model LLM & Multimodal - Research

**Researched:** 2026-04-06
**Domain:** Multi-provider LLM routing, VLM image recognition, voice input (ASR)
**Confidence:** MEDIUM-HIGH

## Summary

Phase 4 covers three distinct technical domains: (1) multi-provider LLM model pool with intelligent routing and failover, (2) multimodal image recognition for herb identification and tongue diagnosis via VLM APIs, and (3) voice input via Web Speech API with backend ASR fallback.

The multi-model routing is the most architecturally impactful change -- it refactors the core `LLMService` singleton into a `ModelPool` that manages multiple providers simultaneously, with tier-based routing (light/heavy) driven by the existing `triage_node` classification. All providers (including Ollama local) use the same `ChatOpenAI` interface from `langchain-openai`, which already supports OpenAI-compatible APIs via `base_url` override. This is the path of least resistance since the existing codebase already uses this pattern for single-provider switching.

The multimodal features are additive -- they introduce new Agent tools (`identify_herb_image`, `analyze_tongue_image`) and new API endpoints, but do not change the core Agent graph structure. VLM APIs (Qwen-VL-Plus) support the OpenAI `image_url` message format with base64 data URIs, so they can also be invoked via `ChatOpenAI`. The voice input is primarily a frontend feature using the Web Speech API, with an optional backend ASR fallback using FunASR (better Chinese accuracy than Whisper, from the same Alibaba ecosystem as Qwen).

**Primary recommendation:** Build ModelPool as a thin wrapper around the existing `PROVIDER_CONFIGS` pattern, add VLM as a separate `ChatOpenAI` instance (not part of the text model pool), and implement voice input as a pure frontend composable with an optional backend `/api/asr` endpoint.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** Self-built ModelPool, NOT LiteLLM -- extend existing `LLMService.PROVIDER_CONFIGS` pattern to support multiple simultaneous providers with a unified `ModelPool` class
- **D-02:** Routing logic reuses `triage_node` -- `is_chat=True` routes to lightweight model, `is_chat=False` routes to high-capability model
- **D-03:** Each provider entry in ModelPool has: name, base_url, api_key, model_name, tier (light/heavy), priority, enabled flag
- **D-04:** `LLMService` refactored to use ModelPool internally -- `get_llm(tier="light"|"heavy")` replaces single `get_llm()`
- **D-05:** Ollama treated as a regular provider in ModelPool -- same interface as cloud providers via OpenAI-compatible API (`http://localhost:11434/v1`)
- **D-06:** Default recommended model: `qwen2.5:7b` -- best Chinese capability at consumer GPU VRAM budget
- **D-07:** Ollama provider config: `{"base_url": "http://localhost:11434/v1", "default_model": "qwen2.5:7b", "tier": "heavy"}`
- **D-08:** Ollama availability is optional -- if not running, ModelPool skips it silently
- **D-09:** Passive detection only -- no background health pings. Provider marked unhealthy when a call fails
- **D-10:** Retry then switch: retry same provider 2 times (existing tenacity pattern), then failover to next provider by priority
- **D-11:** Unhealthy providers get a cooldown period (e.g., 60s), after which they're retried on next request
- **D-12:** Failover order follows priority field in provider config
- **D-13:** Use cloud VLM API (qwen-vl-plus or similar) -- no local VRAM cost, better accuracy
- **D-14:** Recognition flow: user uploads image -> VLM API returns herb name -> search Neo4j Drug node by name -> return full properties
- **D-15:** Implement as a new Agent tool `identify_herb_image` -- VLM call + graph lookup
- **D-16:** VLM provider configured separately from text LLM providers -- `VLM_PROVIDER`, `VLM_API_KEY`, `VLM_BASE_URL`, `VLM_MODEL_NAME` settings
- **D-17:** Browser Web Speech API as primary -- zero backend cost
- **D-18:** Backend ASR fallback (Whisper/FunASR) when browser Speech API unavailable
- **D-19:** UI interaction: press-and-hold to record
- **D-20:** Voice -> text result injected into Chat input field, then user confirms/edits before sending
- **D-21:** Reuse VLM API (same as herb recognition) with specialized prompt for tongue feature extraction
- **D-22:** Output: structured features (tongue color, coating, tooth marks, shape) -> mapped to TCM syndrome patterns via prompt
- **D-23:** Positioned as auxiliary reference -- UI must show disclaimer
- **D-24:** Implement as Agent tool `analyze_tongue_image` -- VLM call with TCM tongue diagnosis prompt
- **D-25:** Extend Chat.vue input area -- add image upload button and voice record button
- **D-26:** Image/voice recognition results rendered as special messages in conversation flow
- **D-27:** Image upload: click to select file or drag-and-drop, preview thumbnail before sending
- **D-28:** Voice recording: press-and-hold microphone button, release to transcribe, text appears in input field

### Claude's Discretion
- Exact ModelPool data structure and configuration file format
- VLM prompt engineering for herb identification and tongue diagnosis
- ASR fallback implementation details (Whisper model size, FunASR vs Whisper choice)
- Specific lightweight vs heavy model mapping defaults
- SSE event types for image/voice processing progress
- Error UX for failed image recognition or voice transcription

### Deferred Ideas (OUT OF SCOPE)
- Pulse diagnosis data input (DIAG-01) -- v2 backlog, requires hardware integration
- Model fine-tuning -- out of scope, compute cost and data quality concerns
- Multi-turn guided consultation (DIAG-02) -- v2 backlog
- Provider usage analytics dashboard -- future enhancement
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| LLM-01 | Multi-provider simultaneous config with intelligent routing | ModelPool architecture, tier-based routing via triage_node, ChatOpenAI unified interface |
| LLM-02 | Ollama local model with zero external API calls | Ollama OpenAI-compatible API at localhost:11434/v1, same ChatOpenAI interface, api_key="ollama" dummy |
| LLM-03 | Health monitoring and automatic failover | Passive detection pattern, cooldown timer, priority-based failover chain |
| LLM-04 | Light/heavy model routing based on task type | triage_node is_chat flag drives tier selection, agent_node calls get_llm(tier=...) |
| MULT-01 | Herb image upload and identification with properties | VLM API (qwen-vl-plus) via ChatOpenAI with image_url/base64, then graph lookup |
| MULT-02 | Voice input transcribed through normal retrieval pipeline | Web Speech API (zh-CN) primary, FunASR backend fallback, text injected to input field |
| MULT-03 | Tongue diagnosis image analysis mapped to TCM syndromes | Same VLM API with TCM-specific tongue analysis prompt, structured feature extraction |
</phase_requirements>

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| langchain-openai | >=1.1.12 (installed: 1.1.12) | Unified LLM interface for all providers | Already used; ChatOpenAI supports any OpenAI-compatible API via base_url |
| langgraph | >=1.1.3 (installed: 1.1.4) | Agent graph with tool routing | Already used; no changes needed to graph structure for multimodal tools |
| openai | >=2.30.0 (installed: 2.30.0) | Underlying SDK for ChatOpenAI | Already installed as transitive dependency |
| funasr | >=1.2.0 | Backend ASR fallback for Chinese speech-to-text | Better Chinese accuracy than Whisper; same Alibaba ecosystem as Qwen |
| python-multipart | >=0.0.22 (installed) | File upload handling in FastAPI | Already in dependencies for KNOW-01 document upload |

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| modelscope | >=1.0.0 | FunASR model download backend | Required by FunASR for model loading |
| Pillow | >=10.0.0 | Image validation (format, size, dimensions) | Validate uploaded images before VLM API call |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| FunASR | openai-whisper | Whisper is simpler to install but lower Chinese dialect accuracy; FunASR has better streaming and Chinese optimization |
| Self-built ModelPool | LiteLLM | LiteLLM has supply chain concerns (D-01 decision); also heavier dependency for a simple routing need |
| Cloud VLM | Local VLM (e.g., qwen-vl via Ollama) | Local requires significant VRAM (~8-14GB); cloud VLM is simpler and more accurate for now |

**Installation:**
```bash
cd backend
uv add funasr modelscope Pillow
```

**Version verification:** Versions above reflect installed state from `uv pip list` output. FunASR and modelscope are new additions that need installation.

## Architecture Patterns

### Recommended Project Structure (New Files)
```
backend/app/
├── services/
│   ├── llm.py              # REFACTOR: LLMService uses ModelPool internally
│   ├── model_pool.py        # NEW: ModelPool + ProviderConfig + health tracking
│   ├── vlm_service.py       # NEW: VLM service for image recognition
│   └── asr_service.py       # NEW: ASR fallback service (FunASR)
├── tools/
│   ├── image_tools.py       # NEW: identify_herb_image, analyze_tongue_image
│   └── responses.py         # EXTEND: HerbIdentificationResponse, TongueDiagnosisResponse
├── routers/
│   ├── chat.py              # EXTEND: image upload in stream endpoint
│   └── multimodal.py        # NEW: /api/multimodal/upload-image, /api/asr/transcribe
├── core/
│   └── config.py            # EXTEND: VLM/ASR/ModelPool settings
frontend/src/
├── composables/
│   ├── useVoiceInput.ts     # NEW: Web Speech API + fallback composable
│   └── useImageUpload.ts    # NEW: Image upload + preview composable
├── components/
│   ├── VoiceRecordButton.vue # NEW: Press-and-hold microphone button
│   ├── ImageUploadButton.vue # NEW: Image upload with drag-and-drop
│   ├── ImagePreview.vue      # NEW: Thumbnail preview before sending
│   └── TongueDiagnosisCard.vue # NEW: Structured tongue diagnosis display
├── views/
│   └── Chat.vue             # EXTEND: Add image/voice buttons to input area
└── stores/
    └── chatStore.ts         # EXTEND: Image upload state, voice recording state
```

### Pattern 1: ModelPool with Provider Registry

**What:** A dataclass-based registry of LLM provider configurations with tier-based selection and health tracking.

**When to use:** When multiple LLM providers need to be managed simultaneously with failover capability.

**Example:**
```python
# backend/app/services/model_pool.py
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Literal

from langchain_openai import ChatOpenAI


class ModelTier(str, Enum):
    LIGHT = "light"
    HEAVY = "heavy"


@dataclass
class ProviderConfig:
    """Single LLM provider configuration."""
    name: str
    base_url: str
    api_key: str
    model_name: str
    tier: ModelTier
    priority: int  # Lower = higher priority
    enabled: bool = True


@dataclass
class ProviderHealth:
    """Health state for a provider."""
    healthy: bool = True
    last_failure: float = 0.0
    failure_count: int = 0
    cooldown_seconds: float = 60.0

    def mark_unhealthy(self) -> None:
        self.healthy = False
        self.last_failure = time.monotonic()
        self.failure_count += 1

    def check_recovery(self) -> bool:
        """Check if cooldown has elapsed and reset if so."""
        if not self.healthy and (time.monotonic() - self.last_failure) >= self.cooldown_seconds:
            self.healthy = True
            self.failure_count = 0
            return True
        return False


class ModelPool:
    """Multi-provider LLM pool with tier routing and failover."""

    def __init__(self, providers: list[ProviderConfig]) -> None:
        self._providers = providers
        self._health: dict[str, ProviderHealth] = {
            p.name: ProviderHealth() for p in providers
        }
        self._llm_cache: dict[str, ChatOpenAI] = {}

    def get_llm(self, tier: ModelTier = ModelTier.HEAVY) -> ChatOpenAI:
        """Get the highest-priority healthy provider for given tier."""
        candidates = sorted(
            [p for p in self._providers if p.enabled and p.tier == tier],
            key=lambda p: p.priority,
        )
        for provider in candidates:
            health = self._health[provider.name]
            health.check_recovery()
            if health.healthy:
                return self._get_or_create_llm(provider)

        # Fallback: try any tier if no candidates
        all_healthy = [
            p for p in self._providers
            if p.enabled and self._health[p.name].healthy
        ]
        if all_healthy:
            return self._get_or_create_llm(
                min(all_healthy, key=lambda p: p.priority)
            )

        raise RuntimeError("All LLM providers are unhealthy")

    def mark_unhealthy(self, provider_name: str) -> None:
        if provider_name in self._health:
            self._health[provider_name].mark_unhealthy()

    def _get_or_create_llm(self, provider: ProviderConfig) -> ChatOpenAI:
        if provider.name not in self._llm_cache:
            self._llm_cache[provider.name] = ChatOpenAI(
                api_key=provider.api_key,
                base_url=provider.base_url,
                model=provider.model_name,
                temperature=0,
            )
        return self._llm_cache[provider.name]
```

### Pattern 2: VLM Service with Base64 Image Input

**What:** A service that wraps VLM API calls via the same `ChatOpenAI` interface, sending images as base64 data URIs.

**When to use:** For herb identification (MULT-01) and tongue diagnosis (MULT-03).

**Example:**
```python
# backend/app/services/vlm_service.py
import base64
import logging

from langchain_core.messages import HumanMessage
from langchain_openai import ChatOpenAI

from app.core.config import settings

logger = logging.getLogger(__name__)


class VLMService:
    """Vision-Language Model service for image analysis."""

    def __init__(self) -> None:
        self._llm = ChatOpenAI(
            api_key=settings.VLM_API_KEY,
            base_url=settings.VLM_BASE_URL,
            model=settings.VLM_MODEL_NAME,
            temperature=0,
        )

    async def analyze_image(self, image_bytes: bytes, prompt: str) -> str:
        """Send image + prompt to VLM and return text response."""
        encoded = base64.b64encode(image_bytes).decode("utf-8")
        message = HumanMessage(
            content=[
                {"type": "text", "text": prompt},
                {
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:image/jpeg;base64,{encoded}"
                    },
                },
            ]
        )
        response = await self._llm.ainvoke([message])
        return response.content
```

### Pattern 3: Agent Tool with Image Input

**What:** A LangGraph tool that takes base64 image data and invokes the VLM service.

**When to use:** For `identify_herb_image` and `analyze_tongue_image` tools.

**Important note:** LangGraph tools must be synchronous or async functions decorated with `@tool`. Image data must be passed as a string (base64) since tool arguments are serialized.

**Example:**
```python
# backend/app/tools/image_tools.py
from langchain_core.tools import tool
from app.tools.registry import get_service
from app.tools.responses import HerbIdentificationResponse


@tool
async def identify_herb_image(image_base64: str) -> HerbIdentificationResponse:
    """Identify a Chinese medicinal herb from a photo and return its properties.

    Args:
        image_base64: Base64-encoded image data of a Chinese herb photo

    Returns:
        HerbIdentificationResponse with herb name, properties, and confidence.
    """
    import base64
    vlm_service = get_service("vlm_service")
    image_bytes = base64.b64decode(image_base64)

    # Step 1: VLM identification
    prompt = (
        "请识别图片中的中药材。"
        "只返回药材名称，如果无法识别请回复'无法识别'。"
        "格式: 药材名称: <名称>"
    )
    vlm_result = await vlm_service.analyze_image(image_bytes, prompt)

    # Step 2: Graph lookup for full properties
    herb_name = _extract_herb_name(vlm_result)
    graph_service = get_service("graph_service")
    details = graph_service.get_drug_details(herb_name)
    # ... build response
```

### Pattern 4: Frontend Voice Input Composable

**What:** A Vue composable wrapping Web Speech API with feature detection and fallback.

**Example:**
```typescript
// frontend/src/composables/useVoiceInput.ts
import { ref } from 'vue'

export function useVoiceInput() {
  const isRecording = ref(false)
  const transcript = ref('')
  const isSupported = ref(false)
  let recognition: SpeechRecognition | null = null

  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition
  isSupported.value = !!SpeechRecognition

  function startRecording() {
    if (!SpeechRecognition) return
    recognition = new SpeechRecognition()
    recognition.lang = 'zh-CN'
    recognition.continuous = false
    recognition.interimResults = true

    recognition.onresult = (event: SpeechRecognitionEvent) => {
      transcript.value = Array.from(event.results)
        .map(r => r[0].transcript)
        .join('')
    }
    recognition.onend = () => { isRecording.value = false }
    recognition.onerror = () => { isRecording.value = false }

    recognition.start()
    isRecording.value = true
  }

  function stopRecording() {
    recognition?.stop()
    isRecording.value = false
  }

  return { isRecording, transcript, isSupported, startRecording, stopRecording }
}
```

### Anti-Patterns to Avoid
- **Building a custom LLM client:** Use `ChatOpenAI` for all providers -- it handles streaming, tool binding, and retries uniformly. Do NOT write custom HTTP clients for each provider.
- **Storing images in the database:** Store images temporarily in memory/filesystem for VLM API calls. The database only stores the VLM result text, not the raw image.
- **Auto-submitting voice input:** Per D-20, voice transcription goes to the input field, not directly to the chat stream. User must confirm.
- **Background health pings:** Per D-09, only passive detection. Do not spawn background tasks to ping provider health endpoints.
- **Coupling VLM to the text model pool:** Per D-16, VLM has separate configuration (`VLM_*` settings). Do not mix VLM into the ModelPool tier routing.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| LLM provider switching | Custom HTTP clients per provider | `ChatOpenAI(base_url=...)` | All providers (OpenAI, Qwen, GLM, DeepSeek, Ollama) use the same OpenAI-compatible API format |
| Image format validation | Manual magic byte checking | `Pillow` `Image.open().verify()` | Handles all image format edge cases, EXIF rotation, format detection |
| Chinese speech-to-text | Custom audio processing pipeline | Web Speech API (browser) / FunASR (backend) | Trained models vastly outperform any custom solution |
| Retry with failover | Custom retry loop | Extend existing `tenacity` pattern in `_llm_retry` | tenacity already handles exponential backoff; wrap with failover logic |
| Base64 encoding | Custom encoding | Python `base64.b64encode()` | Standard library, no edge cases to worry about |

**Key insight:** The entire multi-model strategy works because all providers (Qwen, GLM, DeepSeek, Ollama, GPT, Claude) expose OpenAI-compatible chat completion APIs. The `ChatOpenAI` class is the universal adapter -- no provider-specific code needed.

## Common Pitfalls

### Pitfall 1: Ollama API Key Requirement
**What goes wrong:** `ChatOpenAI` constructor requires `api_key` parameter, but Ollama doesn't need one.
**Why it happens:** LangChain validates the `api_key` field is non-empty.
**How to avoid:** Pass `api_key="ollama"` (a dummy string) when configuring Ollama providers. Ollama ignores the value.
**Warning signs:** `ValidationError: api_key field required` at startup.

### Pitfall 2: Image Size vs VLM Token Limit
**What goes wrong:** Large images encoded as base64 consume excessive tokens and may exceed API limits.
**Why it happens:** Base64 encoding increases data by ~33%. A 5MB JPEG becomes ~6.7MB of text.
**How to avoid:** Resize images to max 1024px on longest side before encoding. Compress to JPEG quality 85. Set max upload size to 10MB.
**Warning signs:** API returns 413 or "context length exceeded" errors.

### Pitfall 3: Web Speech API Browser Fragmentation
**What goes wrong:** Voice input fails silently in Firefox/Safari, works only in Chrome/Edge.
**Why it happens:** `SpeechRecognition` is only fully supported in Chromium-based browsers. Firefox and Safari have no or limited support.
**How to avoid:** Feature detection (`window.SpeechRecognition || window.webkitSpeechRecognition`). Show "Voice not supported in this browser" message and offer backend ASR fallback.
**Warning signs:** `isSupported` is `false` -- button should be visually disabled or show fallback option.

### Pitfall 4: ModelPool Thread Safety
**What goes wrong:** Multiple concurrent requests marking providers as unhealthy cause race conditions.
**Why it happens:** `ProviderHealth` state mutated by multiple async tasks simultaneously.
**How to avoid:** Use `asyncio.Lock` for health state mutations, or accept eventual consistency (acceptable for cooldown timers -- worst case is one extra failed request).
**Warning signs:** Provider flapping between healthy/unhealthy under load.

### Pitfall 5: Agent Tool with Async VLM Call
**What goes wrong:** `@tool` decorated functions that make async calls may not work correctly with `ToolNode`.
**Why it happens:** LangGraph `ToolNode` handles both sync and async tools, but the tool must be properly defined as async.
**How to avoid:** Use `async def` for the tool function when it calls async services. LangGraph's `ToolNode` supports async tools natively.
**Warning signs:** "coroutine was never awaited" errors.

### Pitfall 6: triage_node Routing Change Breaking Existing Flow
**What goes wrong:** Modifying `triage_node` to pass tier information disrupts the existing graph edges.
**Why it happens:** The routing currently returns `"agent"` unconditionally. Adding tier selection requires the agent_node to read the tier from state.
**How to avoid:** Add a `model_tier` field to `AgentState`. `triage_node` sets it based on `is_chat`. `agent_node` reads it to call `get_llm(tier=state["model_tier"])`. No graph edge changes needed.
**Warning signs:** Agent always uses the same model regardless of `is_chat` value.

### Pitfall 7: FunASR CUDA Conflict with Embedding Model
**What goes wrong:** FunASR tries to load on the same GPU as the embedding model, causing OOM.
**Why it happens:** Both models default to CUDA device 0.
**How to avoid:** Run FunASR on CPU (it's fast enough for single-request inference). Set `device="cpu"` in FunASR model init. The embedding model already uses CUDA.
**Warning signs:** CUDA OOM errors when ASR and embedding run simultaneously.

## Code Examples

### Configuration Extension for ModelPool

```python
# backend/app/core/config.py -- additions
class Settings(BaseSettings):
    # ... existing fields ...

    # Multi-model pool configuration (LLM-01)
    # JSON string: [{"name": "qwen-heavy", "base_url": "...", "api_key": "...",
    #                "model_name": "qwen-plus", "tier": "heavy", "priority": 1}]
    MODEL_POOL_CONFIG: str = "[]"

    # Ollama configuration (LLM-02)
    OLLAMA_BASE_URL: str = "http://localhost:11434/v1"
    OLLAMA_MODEL: str = "qwen2.5:7b"
    OLLAMA_ENABLED: bool = False

    # VLM configuration (MULT-01, MULT-03)
    VLM_PROVIDER: str = "qwen"
    VLM_API_KEY: str = ""
    VLM_BASE_URL: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    VLM_MODEL_NAME: str = "qwen-vl-plus"

    # ASR fallback configuration (MULT-02)
    ASR_ENABLED: bool = False
    ASR_MODEL: str = "paraformer-zh"

    # Image upload limits
    MAX_IMAGE_SIZE: int = 10485760  # 10MB
    IMAGE_MAX_DIMENSION: int = 1024  # Max pixels on longest side
```

### Refactored LLMService

```python
# backend/app/services/llm.py -- refactored
class LLMService:
    """Unified LLM service using ModelPool."""

    def __init__(self, model_pool: ModelPool) -> None:
        self._pool = model_pool

    def get_llm(self, tier: str = "heavy") -> ChatOpenAI:
        """Get LLM for specified tier. Used by agent_node."""
        model_tier = ModelTier(tier)
        return self._pool.get_llm(model_tier)

    @_llm_retry
    async def call(self, messages: list[dict], tier: str = "heavy") -> str:
        llm = self.get_llm(tier)
        response = await llm.ainvoke(messages)
        return response.content

    async def stream(self, messages: list[dict], tier: str = "heavy") -> AsyncIterator[str]:
        llm = self.get_llm(tier)
        async for chunk in llm.astream(messages):
            yield chunk.content
```

### AgentState Extension

```python
# backend/app/agent/state.py -- addition
class AgentState(TypedDict):
    # ... existing fields ...
    model_tier: str  # "light" or "heavy", set by triage_node
    image_data: str | None  # Base64 image for multimodal tools
```

### SSE Event Types Extension

```python
# backend/app/api/sse_events.py -- additions
class SSEEventType(str, Enum):
    # ... existing ...
    IMAGE_PROCESSING = "image_processing"  # Image upload acknowledged, VLM processing
    IMAGE_RESULT = "image_result"          # VLM identification complete
    TONGUE_RESULT = "tongue_result"        # Tongue diagnosis result
```

### Frontend Image Upload Request

```typescript
// API call pattern for image upload
async function uploadAndIdentify(file: File, sessionId: string) {
  const formData = new FormData()
  formData.append('image', file)
  formData.append('session_id', sessionId)

  const response = await fetch('/api/multimodal/identify-herb', {
    method: 'POST',
    headers: { Authorization: `Bearer ${token}` },
    body: formData,
  })
  return response.json()
}
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Single LLM provider via env var | Multi-provider pool with routing | This phase | Core architecture change to LLMService |
| Text-only chat input | Multimodal (text + image + voice) | This phase | New tools, new SSE events, Chat.vue UI extension |
| No local model option | Ollama as a regular pool provider | This phase | Offline capability, privacy compliance |
| Browser SpeechRecognition only | Browser + backend ASR fallback | This phase | Cross-browser voice input support |

**Deprecated/outdated:**
- `LLMService.__new__` singleton pattern: Already replaced with lifespan DI in Phase 1. This phase further refactors `LLMService.__init__` to accept `ModelPool` as a constructor parameter.
- `LLMService.PROVIDER_CONFIGS` dict: Replaced by `ModelPool` provider registry. The static dict becomes seed data for dynamic provider config.

## Open Questions

1. **VLM Herb Identification Accuracy**
   - What we know: Qwen-VL-Plus can describe images with high accuracy. It has been trained on general image recognition tasks.
   - What's unclear: How well it identifies specific Chinese medicinal herbs (hundreds of species, some visually similar). No benchmark data available.
   - Recommendation: Implement with confidence scoring. If VLM returns low confidence, show "unable to confirm, please consult a pharmacist" disclaimer. Consider building a small validation set of 20-30 common herbs for manual testing.

2. **FunASR Installation Complexity**
   - What we know: FunASR requires PyTorch and modelscope. It works on CPU for single-request inference.
   - What's unclear: Whether FunASR's PyTorch version conflicts with the existing sentence-transformers PyTorch requirement. Both need `torch>=2.6.0`.
   - Recommendation: Since both use the same PyTorch version, they should coexist. Install FunASR as an optional dependency group (`[asr]`) to keep it optional.

3. **ModelPool Config Format**
   - What we know: Providers need name, base_url, api_key, model_name, tier, priority, enabled.
   - What's unclear: Whether to use environment variables (like current approach) or a JSON config file.
   - Recommendation: Use a single env var `MODEL_POOL_CONFIG` containing a JSON array string. Simple for Docker deployment, supports multiple providers. For backward compatibility, also support legacy single-provider env vars (`LLM_PROVIDER`, `LLM_API_KEY`, etc.) as a fallback when `MODEL_POOL_CONFIG` is empty.

4. **Image Passing to Agent Tools**
   - What we know: LangGraph tools receive arguments as serialized values. Images must be passed as base64 strings.
   - What's unclear: Whether to pass the image through the Agent state (all nodes see it) or via a separate upload endpoint that stores the image temporarily and passes a reference ID.
   - Recommendation: Use a separate upload endpoint. The endpoint stores the image in a temp dict (in-memory, keyed by UUID, with TTL). The chat message includes a reference like "[IMAGE:uuid]". The `identify_herb_image` tool receives the UUID and retrieves the image from the temp store. This avoids bloating AgentState messages with large base64 strings.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Ollama | LLM-02 (local model) | -- (NOT installed) | -- | Cloud providers only; Ollama is optional per D-08 |
| FunASR | MULT-02 (ASR fallback) | -- (NOT installed) | -- | Web Speech API primary; ASR is optional per D-18 |
| Pillow | MULT-01/MULT-03 (image validation) | Needs install | -- | Could skip validation (not recommended) |
| langchain-openai | All LLM features | Installed | 1.1.12 | -- |
| langgraph | Agent graph | Installed | 1.1.4 | -- |
| python-multipart | Image upload | Installed | -- | -- |
| CUDA GPU | Embedding model | Available | -- | CPU fallback (slower) |

**Missing dependencies with no fallback:**
- None -- all missing dependencies (Ollama, FunASR) are explicitly optional per CONTEXT.md decisions.

**Missing dependencies with fallback:**
- Ollama: Not installed. Fallback is cloud providers (which are the primary path).
- FunASR: Not installed. Fallback is Web Speech API (browser-side, primary path per D-17).
- Pillow: Needs installation. Fallback is skipping image validation (not recommended but non-blocking).

## Project Constraints (from CLAUDE.md)

- **Package manager:** `uv` for Python dependencies, `pyproject.toml` for dependency declaration
- **Testing:** `pytest` with `pytest-asyncio`, tests in `backend/tests/`
- **Code style:** `ruff format` + `ruff check`, line-length 88
- **Type annotations:** Strict typing, no `Any` or `Dict[str, Any]`
- **Pydantic:** All tool responses use Pydantic models with `source: Literal[...]` field
- **Service pattern:** Lifespan-managed DI via `register_services()`, tools access via `get_service()`
- **Error handling:** Never return None from tools (D-03 convention), return empty models instead
- **Imports:** `app.*` absolute paths, standard lib / third-party / local ordering
- **Comments:** Code comments in English, business logic notes in Chinese
- **Git:** `type(scope): description` format, no auto-push
- **LLM tools:** Pydantic schema for input validation, structured logging with `extra={}`
- **Security:** No hardcoded keys, no raw SQL, no sensitive data in logs
- **Diff minimization:** Only change files relevant to current task

## Sources

### Primary (HIGH confidence)
- Existing codebase analysis: `backend/app/services/llm.py`, `backend/app/agent/nodes.py`, `backend/app/agent/state.py`, `backend/app/tools/`, `backend/app/core/config.py`
- Installed package versions from `uv pip list`

### Secondary (MEDIUM confidence)
- Qwen VL Plus API docs -- confirmed OpenAI-compatible `image_url` message format with base64 data URIs
- Ollama OpenAI compatibility -- confirmed `http://localhost:11434/v1` endpoint works with `ChatOpenAI` via dummy `api_key`
- LangChain multimodal docs -- confirmed `HumanMessage(content=[{"type": "image_url", ...}])` format for VLM calls
- Web Speech API browser support -- confirmed Chrome/Edge only for `SpeechRecognition`, `zh-CN` supported
- FunASR vs Whisper comparison -- FunASR has better Chinese dialect accuracy; both work for standard Mandarin

### Tertiary (LOW confidence)
- FunASR PyTorch compatibility with existing sentence-transformers -- assumed compatible since both use `torch>=2.6.0`, needs validation during implementation
- VLM herb identification accuracy -- no benchmark data; LOW-MEDIUM confidence per STATE.md blocker

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - Uses existing libraries (langchain-openai, langgraph) with minimal additions
- Architecture: HIGH - Extends established patterns (service DI, tool registration, SSE events)
- ModelPool design: MEDIUM-HIGH - Pattern is straightforward but failover edge cases need testing
- VLM integration: MEDIUM - API format confirmed, but herb identification accuracy unvalidated
- Voice input: MEDIUM - Web Speech API well-documented but browser fragmentation is real
- ASR fallback: MEDIUM - FunASR capability confirmed but installation on Windows not verified

**Research date:** 2026-04-06
**Valid until:** 2026-05-06 (30 days -- stable libraries, no fast-moving API changes expected)
