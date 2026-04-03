# Architecture Patterns

**Domain:** TCM-GraphRAG v2.0 -- Document Processing, Multimodal AI, Task Queues, Multi-Model LLM Routing
**Researched:** 2026-04-04

## Current Architecture Baseline

Before defining v2.0 components, a precise understanding of the existing system boundaries is essential.

**v1.0 topology:**

```
[Vue 3 SPA] --SSE/REST--> [FastAPI]
                              |
              +---------------+---------------+
              |               |               |
        [MySQL 5.7]     [Neo4j 5.15]    [Qdrant 1.17]
              |               |               |
         Tortoise ORM    Cypher driver    QdrantClient
              |               |               |
        User/Drug/History  Knowledge Graph  BGE-1024 Vectors
```

**v1.0 singleton services:** `LLMService`, `TCMGraphService`, `VectorService`, `HybridRetrievalService`, `MemoryService` -- all module-level singletons, no dependency injection. This pattern is simple but makes adding new services (like a model router or task queue) straightforward: follow the same singleton pattern, register in lifespan.

**Key constraint from PROJECT.md:** "Not microservices" -- the system stays monolithic. All new components live inside the same FastAPI process, with only Redis and (optionally) Celery workers as external additions.

---

## Recommended Architecture for v2.0

### High-Level Component Diagram

```
                          [Vue 3 SPA]
                              |
                    SSE / REST / File Upload
                              |
                         [FastAPI App]
                              |
         +--------------------+--------------------+
         |                    |                     |
   [Agent Layer]       [Document Pipeline]    [Task Manager]
         |                    |                     |
   [Model Router]       [Doc Processor]       [Celery Workers]
         |                    |                     |
   +-----+-----+       +-----+-----+          [Redis Broker]
   |     |     |       |     |     |
 Cloud  Local  Vision  Parse Chunk  Embed
 LLMs   LLMs   LLMs
   |     |     |       |     |     |
   +-----+-----+       +-----+-----+
         |                    |
   [LLM Pool]          [Vector Ingest]
                              |
         +--------------------+--------------------+
         |                    |                     |
   [MySQL 5.7]          [Neo4j 5.15]          [Qdrant 1.17]
                                                    |
                                              [Redis Cache]
```

### Component Boundaries

| Component | Responsibility | Location | Communicates With |
|-----------|---------------|----------|-------------------|
| **Model Router** | Select LLM based on task type, manage provider configs | `app/services/model_router.py` | Agent layer, LLM pool providers |
| **LLM Pool** | Registry of configured LLM providers (cloud + local) | `app/services/llm_pool.py` | Model Router (called by), external LLM APIs |
| **Document Pipeline** | Orchestrate parse -> chunk -> embed for uploaded files | `app/services/doc_pipeline.py` | Task Manager (dispatched by), Doc Processor, VectorService |
| **Doc Processor** | Parse PDF/Word/TXT/MD into structured elements | `app/services/doc_processor.py` | Document Pipeline (called by) |
| **Task Manager** | Submit, track, and query async tasks | `app/services/task_manager.py` | Celery, Redis, routers (queried by frontend) |
| **Multimodal Service** | Image recognition (herb ID), future voice/tongue | `app/services/multimodal.py` | Agent tools, Model Router (vision LLM) |
| **Cache Service** | Redis-based exact-match query cache with TTL | `app/services/cache_service.py` | HybridRetrievalService, chat router |
| **Agent Layer** (existing, extended) | ReAct loop with new tools for doc search + image | `app/agent/` | Model Router (replaces direct LLMService), new tools |
| **SSE Event System** (existing, extended) | New event types for task progress, image results | `app/api/sse_events.py` | Chat router, task status endpoint |

---

## Component Detail

### 1. Model Router + LLM Pool

**Problem:** v1.0 has a single `LLMService` singleton hardcoded to one provider. v2.0 needs multiple providers (Qwen, GLM, DeepSeek, Claude, GPT, Ollama) with task-based selection.

**Architecture:**

```
app/services/
  llm_pool.py         # Provider registry: CloudProvider, LocalProvider
  model_router.py     # Task classifier + provider selector
```

**LLM Pool** maintains a registry of configured providers, each implementing a common `LLMProvider` Protocol:

```python
class LLMProvider(Protocol):
    name: str
    supports_vision: bool
    supports_streaming: bool
    max_context_tokens: int

    async def invoke(self, messages: list[BaseMessage]) -> AIMessage: ...
    async def stream(self, messages: list[BaseMessage]) -> AsyncIterator[AIMessageChunk]: ...
```

Provider types:
- **CloudProvider**: wraps `ChatOpenAI` with provider-specific base_url/model (existing pattern from `LLMService.PROVIDER_CONFIGS`)
- **LocalProvider**: wraps `ChatOllama` for locally-served models via Ollama

**Model Router** classifies tasks and selects from the pool:

```
Task Classification:
  - CHAT (simple Q&A)        -> lightweight model (local or cheap cloud)
  - MEDICAL_REASONING         -> strongest available model (qwen-max, gpt-4o)
  - DOCUMENT_ANALYSIS         -> model with large context window
  - IMAGE_RECOGNITION         -> vision-capable model (qwen-vl, gpt-4o)
  - TRIAGE                    -> fastest model (for latency)
```

**Integration with existing code:** The existing `triage_node` already classifies intent (`is_chat` flag). Extend this to produce a `model_tier` field in `AgentState`, which the `agent_node` passes to Model Router instead of calling `llm_service.get_llm()` directly.

**Config extension in `Settings`:**

```python
# Multi-model pool
LLM_PROVIDERS: str = "qwen"  # comma-separated: "qwen,ollama,deepseek"
OLLAMA_BASE_URL: str = "http://localhost:11434"
OLLAMA_MODEL: str = "qwen2.5:7b"
VISION_PROVIDER: str = "qwen"
VISION_MODEL: str = "qwen-vl-max"
```

**Data flow:**

```
User question
  -> triage_node (classify intent + complexity)
  -> AgentState.model_tier = "MEDICAL_REASONING"
  -> agent_node calls model_router.get_llm(tier="MEDICAL_REASONING")
  -> model_router selects best available provider from pool
  -> returns ChatModel instance
  -> agent_node uses it for this iteration
```

### 2. Document Processing Pipeline

**Problem:** Users need to upload PDF/Word/TXT/MD documents that get parsed, chunked, embedded, and indexed into the existing Qdrant + Neo4j stores.

**Architecture:**

```
app/services/
  doc_processor.py    # Parse files into structured elements
  doc_pipeline.py     # Orchestrate: parse -> chunk -> embed -> store

app/routers/
  documents.py        # Upload endpoint, task status polling

app/models/
  document.py         # Document ORM model (tracks upload metadata + status)
```

**Pipeline stages:**

```
1. UPLOAD     : User POSTs file via /api/documents/upload
2. VALIDATE   : Check file type, size limits, mime type
3. DISPATCH   : Create Document record (status=PENDING), submit Celery task
4. PARSE      : [Worker] unstructured/PyMuPDF extracts elements
5. CHUNK      : [Worker] Structure-aware chunking with overlap
6. EMBED      : [Worker] BGE model generates vectors (batch)
7. STORE      : [Worker] Upsert to Qdrant collection "tcm_documents"
8. INDEX      : [Worker] Optionally create Neo4j nodes for extracted entities
9. COMPLETE   : Update Document record (status=COMPLETED)
```

**Document Model:**

```python
class Document(TimestampMixin, Model):
    id = fields.IntField(pk=True)
    user_id = fields.IntField()
    filename = fields.CharField(max_length=255)
    file_type = fields.CharField(max_length=20)  # pdf, docx, txt, md
    file_size = fields.IntField()
    status = fields.CharField(max_length=20)  # pending, processing, completed, failed
    task_id = fields.CharField(max_length=100, null=True)  # Celery task ID
    chunk_count = fields.IntField(default=0)
    error_message = fields.TextField(null=True)
    collection_name = fields.CharField(max_length=100, default="tcm_documents")
```

**Chunking strategy for TCM domain:**
- Use `unstructured` library with `hi_res` strategy for PDFs (table extraction matters for pharmacopeia data)
- Structure-aware splitting: respect heading boundaries, keep tables intact
- Chunk size: 512 tokens with 100-token overlap (tuned for BGE-large-zh-v1.5)
- Metadata per chunk: `document_id`, `page_number`, `section_title`, `chunk_index`

**Integration with existing retrieval:** The `retrieve_hybrid` tool currently searches `tcm_drugs` collection. After document ingestion, a new tool `retrieve_documents` searches the `tcm_documents` collection. Both are registered in `ALL_TOOLS` so the ReAct agent can call either.

### 3. Async Task Queue (Celery + Redis)

**Problem:** Document parsing + embedding is CPU/GPU-intensive and long-running (10s to minutes). Must not block FastAPI request handlers.

**Architecture:**

```
app/
  celery_app.py       # Celery app instance, config
  tasks/
    __init__.py
    document_tasks.py  # process_document task
    embedding_tasks.py # batch_embed task (reusable)

app/services/
  task_manager.py      # Submit/query tasks, wraps Celery AsyncResult
```

**Why Celery over alternatives:**
- The project already needs Redis (for cache layer), so Redis serves as both broker and result backend -- no new infrastructure
- Mature retry/backoff support critical for GPU-dependent embedding tasks that may OOM
- Flower dashboard for monitoring during development
- Celery workers run as separate processes, isolating heavy GPU work from the async FastAPI event loop

**Task Manager interface:**

```python
class TaskManager:
    def submit_document_task(self, document_id: int, file_path: str) -> str:
        """Submit document processing, return task_id."""

    async def get_task_status(self, task_id: str) -> TaskStatus:
        """Query task state: PENDING/STARTED/PROGRESS/SUCCESS/FAILURE."""

    async def get_task_progress(self, task_id: str) -> TaskProgress:
        """Get granular progress (e.g., 'Embedding chunk 45/120')."""
```

**Progress tracking:** Celery workers update custom Redis keys (`task_progress:{task_id}`) with structured progress data:

```python
{
    "stage": "embedding",      # parse | chunk | embed | store
    "current": 45,
    "total": 120,
    "message": "Embedding chunk 45/120"
}
```

Frontend polls `/api/tasks/{task_id}` to display progress. SSE is not used here because document processing is user-initiated and can take minutes -- polling at 2-second intervals is simpler and sufficient.

**Celery config:**

```python
celery_app = Celery("tcm_tasks")
celery_app.config_from_object({
    "broker_url": "redis://localhost:6379/0",
    "result_backend": "redis://localhost:6379/0",
    "task_serializer": "json",
    "result_serializer": "json",
    "task_acks_late": True,         # Retry on worker crash
    "worker_prefetch_multiplier": 1, # One task at a time (GPU bound)
    "task_time_limit": 600,          # 10 min max per task
})
```

### 4. Multimodal Service (Image Recognition)

**Problem:** "Herb photo identification" -- user uploads an image, system identifies the herb and returns knowledge graph data.

**Architecture:**

```
app/services/
  multimodal.py       # MultimodalService: image classification + VLM integration

app/tools/
  multimodal_tools.py # identify_herb_image tool for Agent
```

**Implementation approach -- VLM-based, not custom CNN:**

The research shows TCM herb identification models (TCMP-300 etc.) are specialized and require custom training data. For a v2.0 MVP, use a Vision-Language Model (Qwen-VL or GPT-4o) with a carefully engineered prompt:

```
Strategy: Upload image -> VLM describes herb characteristics
          -> Agent uses description to search knowledge graph
          -> Returns identified herb + properties
```

This avoids training a custom vision model while leveraging the existing knowledge graph for structured data retrieval. The VLM acts as a "visual descriptor" and the existing `search_drug_by_name` / `search_drugs_by_symptom` tools do the actual TCM data lookup.

**Data flow:**

```
1. User uploads image via /api/chat/stream (multipart/form-data)
   or /api/multimodal/identify (dedicated endpoint)
2. Image saved to temp storage (local filesystem or object store)
3. Agent receives message with image attachment
4. Agent calls identify_herb_image tool
5. Tool sends image to VLM via Model Router (tier=IMAGE_RECOGNITION)
6. VLM returns: herb name guess, visual characteristics, confidence
7. Agent cross-references with search_drug_by_name tool
8. Agent synthesizes final answer with knowledge graph data
```

**SSE event extension:**

```python
class SSEEventType(str, Enum):
    # existing...
    IMAGE_ANALYSIS = "image_analysis"  # VLM is analyzing the image
```

**AgentState extension:**

```python
class AgentState(TypedDict):
    # existing fields...
    attachments: list[Attachment]  # Image URLs or file paths
```

### 5. Cache Layer (Redis)

**Problem:** Repeated queries (especially common symptom searches) re-execute expensive embedding + retrieval every time.

**Architecture:**

```
app/services/
  cache_service.py    # Redis cache with TTL, key normalization
```

**Strategy: Exact-match caching (not semantic).**

For a medical domain, semantic caching risks returning a similar-but-wrong cached answer. Exact-match with query normalization is safer:

```python
class CacheService:
    async def get_retrieval_cache(self, query: str, collection: str) -> CachedResult | None:
        """Normalized key: hash(lowercase(strip(query)) + collection)."""

    async def set_retrieval_cache(self, query: str, collection: str, result: dict, ttl: int = 3600):
        """Cache retrieval results for 1 hour default."""

    async def invalidate_collection(self, collection: str):
        """Invalidate all cache entries for a collection (after document ingestion)."""
```

**Integration point:** Wrap `HybridRetrievalService.hybrid_retrieve()` with cache check:

```
Query -> normalize -> check Redis cache
  HIT  -> return cached HybridSearchResponse
  MISS -> execute retrieval -> cache result -> return
```

**Cache invalidation:** When a document processing task completes and writes to a Qdrant collection, call `cache_service.invalidate_collection(collection_name)` to prevent stale results.

**Redis config addition in `Settings`:**

```python
REDIS_URL: str = "redis://localhost:6379/0"
CACHE_TTL_SECONDS: int = 3600
CACHE_ENABLED: bool = True
```

---

## Data Flow: Complete v2.0 Interactions

### Flow A: Standard Chat (enhanced with model routing + cache)

```
User question
  -> POST /api/chat/stream
  -> triage_node (classify: CHAT vs MEDICAL, set model_tier)
  -> agent_node (get LLM from Model Router based on tier)
  -> agent calls retrieve_hybrid tool
     -> CacheService.get_retrieval_cache(query)
        HIT -> return cached result (skip embedding + DB queries)
        MISS -> VectorService + GraphService + RRF -> cache result
  -> agent calls other tools as needed
  -> conflict_guard_node (unchanged)
  -> SSE stream to frontend
```

### Flow B: Document Upload + Processing

```
User uploads PDF
  -> POST /api/documents/upload (multipart)
  -> Validate file (type, size)
  -> Save file to storage
  -> Create Document record (status=PENDING)
  -> TaskManager.submit_document_task(doc_id, path)
  -> Return {document_id, task_id} immediately (HTTP 202)

  [Celery Worker - async]
  -> doc_processor.parse(file_path) -> elements
  -> doc_pipeline.chunk(elements) -> chunks
  -> doc_pipeline.embed(chunks) -> vectors (VectorService.embed_texts)
  -> VectorService.upsert_points("tcm_documents", ...)
  -> Update Document record (status=COMPLETED, chunk_count=N)
  -> CacheService.invalidate_collection("tcm_documents")

  [Frontend polls]
  -> GET /api/tasks/{task_id}
  -> TaskManager.get_task_status(task_id) -> {status, progress}
```

### Flow C: Image-Based Herb Identification

```
User uploads herb photo
  -> POST /api/chat/stream with image attachment
     (or POST /api/multimodal/identify for non-chat use)
  -> AgentState includes attachment
  -> agent_node selects vision-capable model (tier=IMAGE_RECOGNITION)
  -> agent calls identify_herb_image tool
     -> Sends image to VLM (Qwen-VL / GPT-4o via Model Router)
     -> VLM returns: {name: "...", characteristics: "...", confidence: 0.85}
  -> agent calls search_drug_by_name(name) for verification
  -> agent synthesizes answer with graph data
  -> SSE stream: IMAGE_ANALYSIS event -> TOOL_RESULT -> CONTENT -> DONE
```

---

## Extended AgentState for v2.0

```python
class AgentState(TypedDict):
    # --- Existing fields (unchanged) ---
    messages: Annotated[list, add_messages]
    question: str
    iterations: int
    max_iterations: int
    tool_call_history: list[dict]
    conflicts_checked: bool
    is_chat: bool
    entities: list[str]
    user_id: int

    # --- New v2.0 fields ---
    model_tier: str          # "CHAT" | "MEDICAL_REASONING" | "IMAGE_RECOGNITION" | ...
    attachments: list[dict]  # [{type: "image", url: "...", mime: "image/jpeg"}]
```

---

## New File/Module Map

```
backend/
  app/
    celery_app.py                  # Celery application instance
    tasks/
      __init__.py
      document_tasks.py            # process_document Celery task
    services/
      llm_pool.py                  # LLM provider registry
      model_router.py              # Task-based model selection
      doc_processor.py             # File parsing (unstructured/PyMuPDF)
      doc_pipeline.py              # Parse->chunk->embed orchestrator
      task_manager.py              # Celery task submission/tracking
      multimodal.py                # VLM-based image analysis
      cache_service.py             # Redis exact-match cache
    tools/
      multimodal_tools.py          # identify_herb_image agent tool
      document_tools.py            # retrieve_documents agent tool
    routers/
      documents.py                 # /api/documents (upload, list, status)
      tasks.py                     # /api/tasks/{task_id} (status polling)
    models/
      document.py                  # Document ORM model
    schemas/
      document.py                  # Upload request/response schemas
      task.py                      # Task status response schemas
```

---

## Patterns to Follow

### Pattern 1: Provider Protocol for LLM Pool

**What:** Define a `Protocol` class that all LLM providers must satisfy, allowing the Model Router to work with any provider without knowing its implementation.

**When:** Adding any new LLM provider (cloud API, local Ollama, custom endpoint).

**Example:**

```python
from typing import Protocol, AsyncIterator

class LLMProvider(Protocol):
    @property
    def name(self) -> str: ...

    @property
    def supports_vision(self) -> bool: ...

    async def invoke(self, messages: list) -> str: ...
    async def stream(self, messages: list) -> AsyncIterator[str]: ...
```

### Pattern 2: Task-as-State-Machine for Document Processing

**What:** Each document processing job transitions through explicit states, with each transition persisted to the database. A failed task at any stage can be retried from that stage rather than restarting from scratch.

**When:** Any long-running, multi-stage background task.

**Example states:**

```
PENDING -> PARSING -> CHUNKING -> EMBEDDING -> STORING -> COMPLETED
                                                     \-> FAILED
```

### Pattern 3: Cache-Aside with Selective Invalidation

**What:** Check cache before expensive operations. Write to cache after computation. Invalidate only the affected subset when underlying data changes.

**When:** Retrieval operations that are expensive and frequently repeated.

**Key rule:** Invalidate by collection, not globally. A new document in `tcm_documents` should not invalidate cached `tcm_drugs` retrieval results.

### Pattern 4: Extend Existing Singletons, Do Not Replace

**What:** New services follow the same singleton pattern as v1.0 (`module-level instance = Service()`). The Model Router wraps the existing `LLMService` for backward compatibility rather than replacing it.

**When:** Adding any new service to the system.

**Rationale:** The codebase convention is module-level singletons. Breaking this pattern creates inconsistency and makes the codebase harder to navigate.

---

## Anti-Patterns to Avoid

### Anti-Pattern 1: Blocking GPU Work in the FastAPI Event Loop

**What:** Running `SentenceTransformer.encode()` or VLM inference directly in an async route handler.

**Why bad:** Blocks the entire event loop, stalling all concurrent SSE streams and API responses.

**Instead:** Use `asyncio.to_thread()` for quick operations (single query embedding, already done in v1.0) or dispatch to Celery workers for batch operations (document embedding).

### Anti-Pattern 2: Semantic Caching for Medical Queries

**What:** Using embedding similarity to decide if a cached answer applies to a new query.

**Why bad:** In a medical domain, "headache treatment" and "migraine treatment" are semantically similar but may have different recommended herbs. A false cache hit gives wrong medical advice.

**Instead:** Use exact-match caching with query normalization. Lower hit rate, zero false positives.

### Anti-Pattern 3: Fat Celery Tasks

**What:** Putting the entire pipeline (parse + chunk + embed + store) into a single monolithic Celery task function.

**Why bad:** No granular progress tracking, no partial retry, hard to test individual stages.

**Instead:** Compose the pipeline from discrete functions called within the task, with progress updates between stages. Each stage function is independently testable.

### Anti-Pattern 4: Replacing `LLMService` Wholesale

**What:** Ripping out the existing `LLMService` singleton and replacing it with the new Model Router everywhere.

**Why bad:** Breaks backward compatibility for all existing code paths. The existing chat router, tools, and agent nodes all import `llm_service` directly.

**Instead:** Model Router internally uses `LLMService` as one of its providers (the "default" cloud provider). Gradually migrate call sites from `llm_service.get_llm()` to `model_router.get_llm(tier=...)`. Both coexist during transition.

---

## Infrastructure Additions

| Component | Purpose | New? |
|-----------|---------|------|
| **Redis** | Celery broker + result backend + query cache | **NEW** -- required |
| **Celery Worker** | Document processing, batch embedding | **NEW** -- separate process |
| **Flower** | Celery task monitoring dashboard (dev only) | **NEW** -- optional |
| **File Storage** | Uploaded documents (local `./uploads/` for v2.0) | **NEW** -- directory |
| **Ollama** | Local LLM inference server | **NEW** -- optional |

**docker-compose addition:**

```yaml
redis:
  image: redis:7-alpine
  ports:
    - "6379:6379"
  volumes:
    - redis_data:/data
```

Celery worker runs as a separate command, not a Docker container (same codebase, same venv):

```bash
celery -A app.celery_app worker --loglevel=info --concurrency=1
```

Concurrency=1 because workers are GPU-bound (embedding model). Multiple workers can be scaled on separate GPU machines if needed.

---

## Scalability Considerations

| Concern | Current (~100 users) | At 1K users | At 10K users |
|---------|---------------------|-------------|--------------|
| LLM latency | Single provider, acceptable | Model Router reduces cost via tiering | Add local model pool for simple queries |
| Document processing | Single Celery worker | 2-3 workers on same GPU | Dedicated GPU workers, queue priority |
| Retrieval cache | Redis single instance | Redis single instance (sufficient) | Redis Cluster or Sentinel |
| Embedding model | Single GPU, FP16 | Same (bottleneck is batch size) | Multiple GPU instances behind load balancer |
| File storage | Local filesystem | Local filesystem (sufficient) | Object storage (MinIO/S3) |

---

## Suggested Build Order (Dependency Chain)

The components have clear dependency relationships that dictate implementation order:

```
Phase 1: Redis + Cache Service
  (foundation for Phase 2 and Phase 3)
  |
Phase 2: LLM Pool + Model Router
  (depends on: Redis for config caching)
  (blocks: multimodal, document tools)
  |
Phase 3: Celery + Task Manager
  (depends on: Redis as broker)
  (blocks: document pipeline)
  |
Phase 4: Document Processing Pipeline
  (depends on: Task Manager, VectorService exists)
  (depends on: Model Router for doc analysis LLM)
  |
Phase 5: Multimodal Service
  (depends on: Model Router for vision LLM)
  (depends on: Document tools pattern for image upload)
```

**Rationale for this order:**
1. **Redis first** because both cache and Celery need it. Adding Redis is infrastructure, not code -- low risk, high enablement.
2. **Model Router before features** because both document analysis and multimodal need to select appropriate models. Building features before the router means hardcoding model choices that get refactored later.
3. **Celery before documents** because document processing is the primary consumer of the task queue. Building the queue without a consumer is pointless; building document processing without a queue blocks the API.
4. **Documents before multimodal** because document processing is more broadly useful (all user types benefit) and establishes patterns (file upload, async processing, new Qdrant collections) that multimodal reuses.
5. **Multimodal last** because it has the narrowest user impact and the most uncertainty (VLM quality for herb identification is unproven in this specific domain).

---

## Sources

- [FastAPI + Celery best practices](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQElK00B7jMjSMuO-zbV3HWTnkmEz93uJppGYj7iHkdJ7DTjEnqY_FguJVC_7K9wXAz37Qil7gNxhZNcSavIdzX1-d45z_IJyUwmikOulzidc3Fz00Xl95vZbXv2HQYU5BkWIfX9Tz-RhY9oPYMZwDMNyjei3aDphntKJ_IQRI-4nqrvuUlZVeQPTguid2Ldn3pZatVxqv9ZHAVC8hqy) -- Celery + Redis as standard for distributed tasks
- [LangGraph multi-model routing patterns](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGBLPzB_8m3EUrKGQLAlG7Hk5xnEX8X0g4hv32CzIRHhNUm7B1uc8VH_TEVUsz5wKBwQkY2-i7GQtPXSEpgHDDEKhfa-hy1j_PUheW96Ni3zvnSm0_qS4mXPmqmnoEb_52ZD43CP7-DJSu6E4NkzJV6eRSo2pIfusoXbB_4bjYT-2tVW2JWLIXuzDZS9fNNKEcRXb6cquoTBTm2LPFANCTykteLhStYe1xdi6cDKhmFtb6mZdNk) -- Router Node + conditional edges for model selection
- [Document processing pipeline for RAG](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGAFrj7gQ9ILPIoTPhUIdzYQVmsibf9fukIdIwX8xwOVFGfUB6r_cslhZJvLZc2JvKo5iAK8VAiTsXP0U7grOTV8YFRsfCxVh7K-YeVmXAHx-Faid2tyDMoQvG8Z9bObPzvQaUdk7OzxeQRFe34bi3nt4xT) -- Modern parsing, chunking, embedding strategies
- [Unstructured library for document parsing](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEKUAfrN6KkPXE7TshB0KC2YEfVrLhyQvGtTubtRm0rFSwRnpCLinwhk5IHBvWup732nVamBK-57ZRd0dSNBqew0orBnCWSMsJczLoeDQv4OHKgbEORiUVenbZVKtCxYAUbM8H3e_fBSm1sOXByQpr4Kr9IKZwGe1JNo3AYv8FaRhQkJcZqG0jbs2r7OcMxbvUNUzmWIH3Uxc63ZL8dpDqppqhISiTGeopTszPiOzbzh98=) -- PDF/Word parsing with structure awareness
- [Multimodal AI for TCM herb identification](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQE4cIUX7ZJNK0oPSDwULOLk-T6ny4ehOSdLLF40gMQNCNnzn4A7xxsO7lKdn7kIyiYd-t-5yRClrJe5Wrxo7hlNnbaClDlBnLXDmdBXorrpcv-TZBYvaeZHROrZDLfJdsUvBJbeNRioCvZ-8sUbd8YtWsF1yp61G9Hip2ZVs__32mLMLGFZEfxwMY-7Swqau7_Y2AfTjQ==) -- ShizhenGPT, TCMP-300 dataset
- [Ollama + LangChain integration](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGO3xp7Lx2f0NHtHwuYd268IPSuPIP1BbxIXgk_ZS70lHKgnX2S0b5t5gPeRo-bw0W10yNIPAboYCaKreljbObYY2xj7_iIWHQ5f2RfiFaV2-yIkLxhp5R3CVQPOl9QIXTnCvDHeky3Ug76dVGk_xoVLDulXPXHBuvAxdTFioQvvjsyFOO6YhvBGG2xlfp0gDLNfzAqfKWPIbFShIv4Xnodvxy93aC_89kDm7aq6WcBaWS3_KJJQfn4vKIZKSOUDA==) -- ChatOllama for local model serving
- [Redis caching for RAG](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGpQX_cjWow4N5XFjNg93MOC7_pcPVL_tNR81xO3MbGtucdwYB1EEwSwZcfrZLOMLMbLuIxPtPNhO22UUUfPn0SzTjck2ccHy7liRpMKF2CmRhnOc7glWcsu57C3u4s_RSv5e0T0l2bBE6m_wGrzLDWxYGnQFRFYep-dNQLFiYGpEEK49BW) -- Exact-match vs semantic caching tradeoffs

---

*Architecture analysis: 2026-04-04*
