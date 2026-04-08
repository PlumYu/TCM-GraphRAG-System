# Architecture

**Analysis Date:** 2026-04-08 (updated for v2.0/v2.1)

## Pattern Overview

**Overall:** Four-database GraphRAG with LangGraph ReAct Agent pipeline + 服务注册表 DI + 多供应商 LLM 分层路由

**Key Characteristics:**
- Stateful ReAct agent loop driven by LangGraph `StateGraph` with conditional routing
- Four-database hybrid retrieval: MySQL (relational), Neo4j (graph knowledge), Qdrant (vector semantics), Redis (cache)
- RRF (Reciprocal Rank Fusion) + Cross-encoder 重排序，融合向量和图谱结果后送入 LLM
- SSE (Server-Sent Events) streaming with 11 semantic event types decoupled from LangGraph internals
- **服务注册表 DI**：`lifespan` 阶段 `register_services()` 注册，工具层 `get_service()` 延迟获取
- **ModelPool 多供应商路由**：LIGHT/HEAVY 分层 + 健康检测（60s 冷却）+ 跨层降级
- Dual-graph design: Legacy `GraphState` graph (backward compat) + active `AgentState` ReAct graph

---

## Layers

**HTTP / Entry Layer:**
- Purpose: Receive HTTP requests, enforce JWT auth, return StreamingResponse or JSON
- Location: `backend/app/routers/`
- Contains: FastAPI `APIRouter` modules — `auth.py`, `chat.py`, `drugs.py`, `graph.py`, `user.py`, `memory.py`, `documents.py`, `admin.py`, `multimodal.py` (9 routers)
- Depends on: `deps.py` (auth), service registry, agent graph, SSE event system
- Used by: Frontend fetch calls; no router calls another router

**SSE Event System:**
- Purpose: Translate LangGraph `astream_events` into typed SSE strings for the frontend
- Location: `backend/app/api/`
- Contains: `SSEEventType` enum (11 events), `sse_event()` serializer using `orjson`, `error_code()` mapper, `event_mapper.py`
- Depends on: Nothing (pure utility)
- Used by: `routers/chat.py` event generator loop

**Agent Layer:**
- Purpose: Orchestrate multi-step LLM reasoning with tool calls and safety guards
- Location: `backend/app/agent/`
- Contains:
  - `graph.py` — builds `StateGraph` instances (`build_tcm_graph()`, `build_react_agent_graph()`)
  - `nodes.py` — all node implementations (triage, extract_entities, agent_node, conflict_guard_node, update_state_after_tools)
  - `state.py` — `AgentState` (11 fields: messages, question, iterations, max_iterations, tool_call_history, conflicts_checked, is_chat, entities, user_id, metrics, model_tier) + `MetricsAccumulator`, `TokenUsage`
  - `prompts.py` — system prompt templates
- Depends on: `services/llm.py`, `services/model_pool.py`, `tools/`
- Used by: `routers/chat.py` (instantiates `build_react_agent_graph()` at module load)

**Tools Layer:**
- Purpose: Provide typed, validated tool functions that the ReAct agent can call
- Location: `backend/app/tools/`
- Contains:
  - `drug_tools.py` — `search_drug_by_name`, `search_drugs_by_symptom`, `check_drug_conflicts`
  - `retrieval_tools.py` — `retrieve_hybrid`, `get_reasoning_path`, `find_formulas`
  - `user_tools.py` — `get_constitution_profile` (Tortoise ORM query)
  - `image_tools.py` — `identify_herb_image`, `analyze_tongue_image`
  - `registry.py` — `register_services()`, `get_service()` (DI registry)
  - `responses.py` — 16 Pydantic response models for all tools
  - `__init__.py` — `ALL_TOOLS` list (9 tools), `get_service` re-export
- Depends on: Service registry (`get_service()`), `models/user.py`
- Used by: `agent/nodes.py` agent_node; `agent/graph.py` via `ToolNode(ALL_TOOLS)`

**Services Layer:**
- Purpose: Domain business logic; services registered via DI at lifespan
- Location: `backend/app/services/`
- Contains (14 services):
  - `llm.py` — `LLMService`; LLM 调用抽象层
  - `model_pool.py` — `ModelPool`; 多供应商分层路由（LIGHT/HEAVY）+ 健康检测 + 跨层降级; `LEGACY_PROVIDER_CONFIGS`
  - `graph_service.py` — `TCMGraphService`; Neo4j **异步驱动** (AsyncGraphDatabase) + Cypher 查询
  - `vector_service.py` — `VectorService`; QdrantClient + SentenceTransformer BGE embedding
  - `hybrid_retrieval.py` — `HybridRetrievalService`; coordinates vector + graph + RRF + cross-encoder rerank
  - `reranker_service.py` — `RerankerService`; 交叉编码器重排序
  - `cache_service.py` — `CacheService`; Redis 缓存层
  - `rrf.py` — `reciprocal_rank_fusion()` pure function (no external deps)
  - `memory_service.py` — `MemoryService`; Mem0 client over Qdrant backend
  - `vlm_service.py` — `VLMService`; 视觉语言模型（识药/舌诊）
  - `asr_service.py` — `ASRService`; 语音识别
  - `document_service.py` — `DocumentService`; 文档解析/分块/向量化
  - `drug_management_service.py` — `DrugManagementService`; 中药 CRUD 管理
  - `constitution.py` — `calculate_constitution()`; 体质辨识纯函数
- Depends on: `core/config.py` (settings), external databases
- Used by: Tools layer via `get_service()`, routers directly

**Data / ORM Layer:**
- Purpose: Persistent structured storage via Tortoise ORM (async MySQL)
- Location: `backend/app/models/`
- Contains:
  - `user.py` — `User` model with `constitutions` JSONField
  - `history.py` — `ChatHistory` model keyed by `session_id`
  - `drug.py` — `Drug` model (TCM dictionary)
  - `document.py` — `Document` model (知识库文档管理)
  - `mixins.py` — `TimestampMixin`, `SoftDeleteMixin`
- Depends on: Nothing in app (pure ORM)
- Used by: Routers, tools (`user_tools.py`)

**Core / Infrastructure Layer:**
- Purpose: Application-wide config, security, and logging
- Location: `backend/app/core/`
- Contains:
  - `config.py` — `Settings` (40+ fields from `.env`), `TORTOISE_ORM` dict
  - `security.py` — JWT (`HS256`, 24h expiry) + bcrypt password hashing
  - `logging.py` — structured logging setup (text/JSON format)
- Depends on: Nothing else in app
- Used by: All other layers

**Frontend Layer:**
- Purpose: Vue 3 SPA consuming the backend SSE stream and REST API
- Location: `frontend/src/`
- Contains: 3 stores (Pinia), 3 composables, 10 views, 10 components, 6 API modules
- Depends on: Backend HTTP/SSE API
- Used by: End users in browser

---

## Data Flow

**Primary: Streaming Chat Request**

1. `POST /api/chat/stream` received in `routers/chat.py::chat_stream()`
2. User message saved to MySQL `chat_history` via Tortoise ORM (`ChatHistory.save()`)
3. `AgentState` assembled with system prompt (user constitution injected), initial messages, `model_tier`
4. `react_agent.astream_events(initial_state, version="v2")` begins async iteration
5. **ReAct Loop begins in `agent/graph.py`:**
   - `triage` node: LLM structured output (`TriageDecision`) classifies intent (chat vs. medical), selects `model_tier`
   - `agent` node: LLM with `bind_tools(ALL_TOOLS)` selects which tools to call; tracks `metrics` (token usage + latency)
   - `tools` node: `ToolNode` executes selected tools; each tool calls services via `get_service()`
   - `update_state` node: records executed tool call signatures in `tool_call_history` to prevent duplicates
   - `conflict_guard` node: if agent response contains drug names and no conflict check ran, inserts forced `check_drug_conflicts` tool call
   - Loop exits when: no tool calls remain, max_iterations (5) reached, or all remaining calls are duplicates
6. LangGraph events mapped to SSE events by `event_mapper.py` + `sse_event()`
7. `conflict_warning` SSE event emitted when `check_drug_conflicts` returns `has_conflicts=True`
8. `sources` SSE event emitted with structured citations from retrieval tools
9. `done` SSE event always emitted on clean exit; `error` SSE event on exception
10. Final AI response content saved to MySQL in `finally` block with `anyio.CancelScope(shield=True)`

**Hybrid Retrieval Sub-flow (inside `retrieve_hybrid` tool):**

1. Check Redis cache (`CacheService.get()`) — return cached result on hit
2. `VectorService.embed_query(query)` — BGE query embedding with `BGE_QUERY_PREFIX`
3. `QdrantClient.query_points(collection_name, query_vector)` — cosine similarity search
4. `TCMGraphService.find_drugs_by_symptom(query)` — async Cypher `MATCH (d:Drug)-[:TREATS]->(s:Symptom)` text match
5. `reciprocal_rank_fusion(vector_results, graph_results)` — RRF k=60 merge
6. `RerankerService.rerank(query, candidates)` — cross-encoder reranking (optional, graceful degradation if None)
7. Cache result to Redis (`CacheService.set()`)
8. Sorted `HybridSearchResponse` returned to agent

**State Management:**
- Backend: `AgentState` TypedDict (11 fields) passed through LangGraph graph; mutable only via node return values
- Frontend: Pinia `chatStore` holds sessions, messages, `activeToolCalls`, `activeConflictWarnings`, `isStreaming`; `useSSEStream` composable drives mutations

---

## Key Abstractions

**AgentState (ReAct state container):**
- Purpose: Carry all mutable state through the LangGraph ReAct loop
- Location: `backend/app/agent/state.py`
- Fields: `messages` (add_messages reducer), `question`, `iterations`, `max_iterations`, `tool_call_history`, `conflicts_checked`, `is_chat`, `entities`, `user_id`, `metrics` (MetricsAccumulator), `model_tier` ("light"/"heavy")

**SSEEventType (event contract):**
- Purpose: Typed bridge between LangGraph internal events and frontend consumption
- Location: `backend/app/api/sse_events.py`
- Values: `agent_start`, `tool_call`, `tool_result`, `content`, `conflict_warning`, `sources`, `image_processing`, `image_result`, `tongue_result`, `done`, `error`

**Tool Response Models (Pydantic):**
- Purpose: Ensure every tool returns a typed, serializable Pydantic model — no raw dicts
- Location: `backend/app/tools/responses.py`
- Models: `DrugDetailResponse`, `DrugsListResponse`, `ConflictCheckResponse`, `HybridSearchResponse`, `ConstitutionProfileResponse`, `ReasoningPathResponse`, `FormulaRecommendationResponse`, `HerbIdentificationResponse`, `TongueDiagnosisResponse` + supporting models
- Convention: All models include a `source` `Literal` field (`"graph"`, `"database"`, `"vector"/"graph"/"both"`)

**Service Registry (DI):**
- Purpose: Decouple service instantiation from consumption; enable testable tool functions
- Pattern: `register_services({"graph_service": svc, ...})` at lifespan, `get_service("graph_service")` in tools
- Location: `backend/app/tools/registry.py`

**ModelPool (LLM routing):**
- Purpose: Multi-provider LLM routing with health tracking and tier-based fallback
- Pattern: `ModelTier.LIGHT`/`HEAVY`, 60s cooldown for unhealthy providers, cross-tier degradation
- Location: `backend/app/services/model_pool.py`

---

## Entry Points

**Backend Application:**
- Location: `backend/app/main.py`
- Triggers: `uvicorn app.main:app --reload --port 8000`
- Responsibilities: FastAPI app creation, CORS middleware, Tortoise ORM init in `lifespan`, service registration via `register_services()`, router registration at `/api/*`

**ReAct Agent Graph:**
- Location: `backend/app/agent/graph.py::build_react_agent_graph()`
- Triggers: Called once at `routers/chat.py` module load (`react_agent = build_react_agent_graph()`)
- Responsibilities: Compile LangGraph `StateGraph` with all nodes and conditional edges

**Frontend Application:**
- Location: `frontend/src/main.ts` (implied), router: `frontend/src/router/`
- Triggers: Browser access, Vite dev server (`npm run dev`)
- Responsibilities: Vue app mount, Pinia store init, Vue Router with JWT route guards

---

## Error Handling

**Strategy:** Explicit typed errors propagated through SSE stream; database saves shielded from cancellation; service degradation over failure

**Patterns:**
- LangGraph event loop: event-level `try/except` with `logger.warning` and `continue` — individual bad events do not abort the stream
- Stream-level `try/except`: catches any unhandled error, emits `SSEEventType.ERROR` SSE event
- `finally` block with `anyio.CancelScope(shield=True)`: guarantees MySQL save of final AI response even if client disconnects
- Tool layer: returns empty Pydantic model on "not found" rather than `None` (D-03 convention: `neo4j_id=-1`, empty lists)
- Service layer: `try/except` with `logger.error(...)` returns empty list/dict fallback; graceful degradation
- ModelPool: unhealthy providers cooldown 60s, auto-fallback to next available provider
- RerankerService: optional — `None` graceful degradation, retrieval continues without reranking

---

## Cross-Cutting Concerns

**Logging:** Structured logging via `logging.getLogger(__name__)`; all log calls use `extra={...}` dict fields — no f-string interpolation in log messages. Format controlled by `LOG_FORMAT` env var (`text` dev / `json` prod). Configured in `backend/app/core/logging.py`.

**Validation:** Pydantic v2 models used throughout — request bodies, tool responses, SSE event data. `pydantic-settings` for config. No bare `dict[str, Any]` in tool return values.

**Authentication:** JWT Bearer token (`HS256`, 24h TTL) verified in `backend/app/deps.py::get_current_user()`. Injected as FastAPI `Depends` on all protected endpoints. No session state on server.

**Configuration:** Single `Settings` instance (`backend/app/core/config.py`, 40+ fields) loaded from `.env` via `pydantic-settings`. Services accessed via DI registry — no direct `os.environ` access in services.

**Caching:** Redis-backed `CacheService` for hybrid retrieval results. Auto-invalidation on knowledge base updates. Graceful degradation if Redis unavailable.

**Observability:** `MetricsAccumulator` in `AgentState` tracks per-request token usage (input/output) and latency. Structured log fields include `user_id`, `session_id`, `collection`, `error`.

---

*Architecture analysis: 2026-04-08 (updated for v2.0/v2.1)*
