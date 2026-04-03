# Technology Stack

**Project:** TCM-GraphRAG-System v2.0
**Researched:** 2026-04-04
**Overall Confidence:** MEDIUM-HIGH

## Current Stack (v1.0 Baseline)

Retained unchanged -- all v2.0 additions are incremental:

| Technology | Version | Purpose |
|------------|---------|---------|
| FastAPI | >= 0.119.0 | Web framework, REST API, SSE streaming |
| LangGraph | >= 1.1.3 | ReAct Agent StateGraph pipeline |
| LangChain + langchain-openai | >= 1.2.13 / >= 1.1.12 | LLM abstraction |
| Tortoise ORM + asyncmy | >= 0.25.4 / >= 0.2.0 | MySQL async ORM |
| Neo4j driver | >= 5.15.0, < 6.0.0 | Knowledge graph |
| Qdrant client | >= 1.17.0 | Vector database |
| sentence-transformers | >= 5.0.0 | BGE-large-zh-v1.5 embeddings |
| Vue 3 + Pinia + Element Plus | 3.5.x / 3.0.x / 2.13.x | Frontend |
| Docker Compose | - | MySQL 5.7 + Neo4j 5.15 + Qdrant 1.17 |

---

## Recommended Stack (v2.0 Additions)

### 1. Document Parsing

| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| **docling** | >= 2.84.0 | PDF/DOCX/XLSX/PPTX/HTML parsing | Best-in-class layout analysis via "Heron" model (RT-DETRv2). Outputs clean Markdown ready for chunking and embedding. Native multi-format support without external office software. Actively maintained by IBM Research with rapid release cadence (2.84.0 as of April 2026). |
| python-multipart | >= 0.0.18 | FastAPI file upload parsing | Already a FastAPI transitive dependency. Required for `UploadFile` multipart form handling. |
| aiofiles | >= 24.1.0 | Async file I/O | Chunked async writes for uploaded files to avoid blocking the event loop during disk I/O. |

**Confidence:** HIGH -- Docling is verified as the leading document parser in 2026 with strong community adoption and frequent releases.

**Why not Unstructured:** Heavier enterprise focus, requires more infrastructure. Docling covers all needed formats (PDF/DOCX/TXT/MD) with better out-of-box accuracy for structured documents like pharmacopoeia.

**Why not LlamaParse:** Cloud-only SaaS. This project runs on-premise with CUDA GPU; keeping parsing local avoids latency and data privacy concerns for medical content.

### 2. Async Task Queue

| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| **arq** | >= 0.27.0 | Async task queue for document processing, embedding, and other background work | Truly async-native (built on asyncio), integrates naturally with FastAPI. Redis-only broker is acceptable since Redis is also needed for caching. Lightweight -- no complex worker configuration like Celery. |
| redis (Python) | >= 5.0.0 | Redis async client (also used by arq) | `redis.asyncio` is the standard async Redis client. Replaces deprecated `aioredis`. Used for both arq broker and caching layer. |

**Confidence:** MEDIUM-HIGH -- arq is in "maintenance only" mode (last release 0.27.0, Feb 2026), which means stable but no new features. Acceptable for this project's scale. If arq stalls completely, Taskiq (0.12.1) is the migration path.

**Why not Celery:** Synchronous core requires complex bridging with async FastAPI code. Operational overhead (separate broker config, Flower monitoring) is excessive for a single-developer project.

**Why not Taskiq:** Smaller ecosystem and less battle-tested than arq. Good backup option if arq stops receiving security patches.

**Infrastructure addition:**

| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| Redis 7.x | 7.4+ | Task broker + cache store | Single service covers both arq broker and query caching. Add to docker-compose.yml. |

### 3. Caching Layer

| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| redis (Python) | >= 5.0.0 | Cache-aside pattern for hot queries | `redis.asyncio` with connection pooling initialized in FastAPI lifespan. Cache hybrid retrieval results, graph queries, and drug lookups with TTL-based expiration. |

**Caching strategy:**
- Cache-aside (lazy loading) pattern: check Redis first, on miss fetch from DB/Neo4j/Qdrant, store with TTL
- Key namespace: `tcm:drug:{id}`, `tcm:search:{hash}`, `tcm:graph:{query_hash}`
- TTL by data type: drug info = 24h, search results = 1h, graph queries = 6h
- Active invalidation on data mutation (knowledge base edits)

**Confidence:** HIGH -- redis.asyncio is the undisputed standard for async Redis in Python. Pattern is well-documented.

### 4. Multi-Model LLM Support

| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| **litellm** | >= 1.83.0 | Unified LLM gateway: multi-provider routing, fallback chains, cost tracking | Supports 100+ providers via OpenAI-compatible interface. Handles Qwen/GLM/DeepSeek (existing) + Claude/GPT (new) + Ollama (local) through a single API. Built-in fallback chains, load balancing, and budget tracking. |
| **langchain-ollama** | >= 1.0.1 | LangChain integration for local Ollama models | First-class LangChain provider for Ollama. Supports both ChatOllama and OllamaEmbeddings. Required for local model deployment path. |

**Confidence:** MEDIUM -- LiteLLM is functionally excellent but suffered a supply chain attack on March 24, 2026 (versions 1.82.7-1.82.8 were compromised). Version 1.83.0+ is clean with improved CI/CD security. Pin version explicitly and verify checksums. Monitor for future incidents.

**SECURITY WARNING:** Never install litellm without pinning to a specific verified version. Add hash verification to pyproject.toml or use `uv lock` with hash checking.

**Multi-model routing architecture:**
- LiteLLM runs as an in-process library (not separate proxy) for this project's scale
- LangGraph nodes can use different models per node via LangChain's provider abstraction
- Routing logic: triage node uses cheap/fast model (Qwen-turbo), agent node uses capable model (Qwen-plus/GLM-4), multimodal nodes use VLM (Qwen2.5-VL)
- Fallback chain: primary provider -> secondary provider -> local Ollama

**Local model deployment:**

| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| Ollama | latest | Local LLM inference server | Standard local LLM runtime. Supports GGUF quantized models. LangChain-native via langchain-ollama. Runs on localhost:11434. No code changes needed -- LiteLLM can route to Ollama endpoints. |

**Confidence:** HIGH -- Ollama + langchain-ollama is a mature, well-documented integration.

### 5. Multimodal Capabilities

#### 5a. Image Recognition (Herb Identification)

| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| Qwen2.5-VL API | - (cloud) | Herb image identification via vision-language model | Chinese-optimized VLM with strong visual reasoning. Available via DashScope API (same provider as existing Qwen text models). Handles herb identification as a visual Q&A task -- no custom model training needed. |
| Pillow | >= 11.0.0 | Image preprocessing (resize, format conversion) | Standard Python imaging library. Needed for normalizing uploaded images before sending to VLM API. |

**Approach:** Use Qwen2.5-VL (or GLM-4V) as a cloud API for herb image identification. Frame it as visual Q&A: "Identify this Chinese medicinal herb and describe its properties." This avoids training a custom classifier and leverages the VLM's existing botanical knowledge.

**Confidence:** MEDIUM -- VLM-based herb identification works for common herbs but may struggle with rare or visually similar species. Consider a curated herb image reference database in Qdrant (CLIP embeddings) as a fallback verification layer.

#### 5b. Voice Input (Speech-to-Text)

| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| **faster-whisper** | >= 1.2.1 | Chinese speech-to-text | 4x faster than original Whisper via CTranslate2. Excellent zero-shot Chinese recognition. INT8 quantization keeps VRAM manageable alongside BGE embedding model. Local inference preserves medical conversation privacy. |

**Confidence:** HIGH -- faster-whisper is the standard local STT solution. Well-maintained, performant.

**Why not FunASR:** Better Chinese optimization but more complex ecosystem. faster-whisper is simpler to integrate and sufficient for voice input (not real-time streaming transcription).

**Why not cloud STT (Azure/Google):** Medical conversation privacy concerns. Local inference preferred.

#### 5c. Tongue Diagnosis

| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| Qwen2.5-VL API | - | Tongue image analysis | Same VLM used for herb identification. Prompt engineering for TCM tongue diagnosis features (color, coating, shape). Initial approach: VLM + structured output parsing. |
| (Future) Fine-tuned ViT | - | Specialized tongue classifier | If VLM accuracy is insufficient, train a Vision Transformer on a tongue diagnosis dataset. Defer this until VLM approach is validated. |

**Confidence:** LOW-MEDIUM -- Tongue diagnosis via general VLM is feasible for basic features (color, coating thickness) but may lack clinical precision. This is the highest-risk multimodal feature. Start with VLM prompt engineering; evaluate accuracy before committing to custom model training.

### 6. Text Chunking (for Document Ingestion Pipeline)

| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| **langchain-text-splitters** | >= 0.3.0 | Document chunking for vector indexing | Already in LangChain ecosystem. RecursiveCharacterTextSplitter handles Chinese text well. Markdown-aware splitting pairs naturally with Docling's Markdown output. |

**Confidence:** HIGH -- standard LangChain component, already compatible with existing pipeline.

---

## Alternatives Considered

| Category | Recommended | Alternative | Why Not Alternative |
|----------|-------------|-------------|---------------------|
| Document parsing | Docling | Unstructured | Heavier, enterprise-focused, unnecessary complexity for this project |
| Document parsing | Docling | LlamaParse | Cloud-only SaaS, privacy concerns with medical data |
| Task queue | arq | Celery | Sync-core requires bridging; operational overhead too high for solo dev |
| Task queue | arq | Taskiq (0.12.1) | Smaller ecosystem; keep as migration target if arq stalls |
| LLM gateway | LiteLLM | Custom routing code | LiteLLM handles 100+ providers, fallback, cost tracking -- reinventing this is waste |
| LLM gateway | LiteLLM | Kong AI Gateway | Enterprise-grade, Go-based -- overkill for this project's throughput |
| Local LLM | Ollama | vLLM | vLLM is for high-throughput serving; Ollama is simpler for single-user local inference |
| Local LLM | Ollama | llama.cpp direct | Ollama wraps llama.cpp with better UX and LangChain integration |
| STT | faster-whisper | FunASR | More complex setup; faster-whisper sufficient for non-streaming voice input |
| STT | faster-whisper | Cloud STT APIs | Medical privacy; local preferred |
| Herb image ID | Qwen2.5-VL API | Custom CNN/ViT | Training data acquisition and model maintenance burden; VLM zero-shot approach faster to ship |
| Caching | Redis | Memcached | Redis supports richer data structures, also serves as arq broker -- one service for two purposes |

---

## Full Dependency Addition Plan

### New Production Dependencies

```toml
# Add to [project.dependencies] in backend/pyproject.toml

# Document parsing
"docling>=2.84.0",

# Task queue + caching
"arq>=0.27.0",
"redis>=5.0.0",

# LLM multi-model
"litellm>=1.83.0",
"langchain-ollama>=1.0.1",

# Multimodal
"faster-whisper>=1.2.1",
"Pillow>=11.0.0",
"aiofiles>=24.1.0",

# Text chunking (likely already pulled by langchain, pin explicitly)
"langchain-text-splitters>=0.3.0",

# File upload (FastAPI transitive dep, pin explicitly)
"python-multipart>=0.0.18",
```

### New Dev Dependencies

```toml
# No new dev dependencies needed -- existing pytest/ruff stack covers new code
```

### New Infrastructure (docker-compose.yml addition)

```yaml
redis:
  image: redis:7.4-alpine
  ports:
    - "6379:6379"
  volumes:
    - redis_data:/data
  command: redis-server --appendonly yes
  restart: unless-stopped
```

### Environment Variables (add to .env)

```env
# Redis
REDIS_URL=redis://localhost:6379/0

# LiteLLM (multi-model)
LITELLM_MASTER_KEY=sk-your-litellm-key  # optional, for proxy mode
OLLAMA_BASE_URL=http://localhost:11434   # local model endpoint

# Multimodal
QWEN_VL_API_KEY=sk-xxx                  # Qwen2.5-VL API key (can reuse LLM_API_KEY if same provider)
WHISPER_MODEL_SIZE=large-v3             # faster-whisper model size
WHISPER_DEVICE=cuda                     # or cpu
WHISPER_COMPUTE_TYPE=int8               # int8 for GPU memory efficiency
```

---

## VRAM Budget Estimation

Current v1.0 usage:
- BGE-large-zh-v1.5 (FP16): ~621 MB

v2.0 additions (worst case, all loaded simultaneously):
- faster-whisper large-v3 (INT8): ~1.5 GB
- Ollama local model (7B Q4): ~4-5 GB

**Total estimated:** ~6-7 GB VRAM

**Recommendation:** Load faster-whisper on-demand (not at startup). If running Ollama local models, ensure >= 8 GB VRAM GPU. On systems with < 8 GB VRAM, use Ollama CPU mode or cloud-only LLM.

---

## Integration Points with Existing Architecture

| New Component | Integrates With | How |
|---------------|----------------|-----|
| Docling | arq workers + Qdrant + Neo4j | Document uploaded -> arq task -> Docling parse -> chunk -> embed to Qdrant + extract entities to Neo4j |
| arq | FastAPI lifespan + Redis | Initialize arq worker pool in lifespan. Tasks defined as async functions. |
| Redis cache | hybrid_retrieval.py, graph_service.py | Cache-aside wrapper around existing service methods |
| LiteLLM | llm.py (LLMService) | Replace direct langchain-openai calls with LiteLLM completion calls. Single interface for all providers. |
| langchain-ollama | llm.py + LiteLLM | Register Ollama as a provider in LiteLLM config. LangGraph nodes access via same abstraction. |
| faster-whisper | New router endpoint | `/api/chat/voice` endpoint: receive audio -> transcribe -> feed text into existing chat pipeline |
| Qwen2.5-VL | New tool in agent/tools/ | `identify_herb_image` tool: receives image -> calls VLM API -> returns identification + properties |
| Pillow | Image upload preprocessing | Resize/normalize images before VLM or tongue diagnosis processing |

---

## Sources

### Verified (HIGH confidence)
- [Docling on PyPI](https://pypi.org/project/docling/) -- v2.84.0, April 2026
- [arq on PyPI](https://pypi.org/project/arq/) -- v0.27.0, Feb 2026
- [faster-whisper on PyPI](https://pypi.org/project/faster-whisper/) -- v1.2.1, Oct 2025
- [langchain-ollama on PyPI](https://pypi.org/project/langchain-ollama/) -- v1.0.1, Dec 2025
- [LangChain Ollama integration docs](https://langchain.com)

### Verified with caution (MEDIUM confidence)
- [LiteLLM supply chain incident report](https://datadoghq.com) -- v1.83.0 is clean post-incident
- [LiteLLM official site](https://litellm.ai) -- multi-model routing documentation
- [Qwen2.5-VL model page](https://qwen.ai) -- vision-language capabilities

### Web research (LOW-MEDIUM confidence, verify during implementation)
- [Docling vs Unstructured comparison](https://medium.com) -- community recommendations
- [FastAPI async task queue comparison](https://medium.com) -- arq vs Celery vs Taskiq
- [Redis caching best practices for FastAPI](https://medium.com) -- patterns and implementation
- [Tongue diagnosis AI research](https://frontiersin.org) -- academic papers on TCM tongue image analysis
- [Plant identification multimodal approaches](https://nih.gov) -- research on herb identification methods
