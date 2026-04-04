# Architecture

**Analysis Date:** 2026-04-04

## Pattern Overview

**Overall:** Three-database GraphRAG with LangGraph ReAct Agent pipeline

**Key Characteristics:**
- Stateful ReAct agent loop driven by LangGraph `StateGraph` with conditional routing
- Three-database hybrid retrieval: MySQL (relational), Neo4j (graph knowledge), Qdrant (vector semantics)
- RRF (Reciprocal Rank Fusion) merges vector and graph results before passing context to LLM
- SSE (Server-Sent Events) streaming with semantic event types decoupled from LangGraph internals
- All services use singleton pattern initialized at module load time
- Dual-graph design: Legacy `GraphState` graph (backward compat) + active `AgentState` ReAct graph

---

## Layers

**HTTP / Entry Layer:**
- Purpose: Receive HTTP requests, enforce JWT auth, return StreamingResponse or JSON
- Location: `backend/app/routers/`
- Contains: FastAPI `APIRouter` modules — `auth.py`, `chat.py`, `drugs.py`, `graph.py`, `user.py`, `memory.py`
- Depends on: `deps.py` (auth), service singletons, agent graph, SSE event system
- Used by: Frontend fetch calls; no router calls another router

**SSE Event System:**
- Purpose: Translate LangGraph `astream_events` into typed SSE strings for the frontend
- Location: `backend/app/api/sse_events.py`
- Contains: `SSEEventType` enum, `sse_event()` serializer using `orjson`, `error_code()` mapper
- Depends on: Nothing (pure utility)
- Used by: `routers/chat.py` event generator loop

**Agent Layer:**
- Purpose: Orchestrate multi-step LLM reasoning with tool calls and safety guards
- Location: `backend/app/agent/`
- Contains:
  - `graph.py` — builds `StateGraph` instances (`build_tcm_graph()`, `build_react_agent_graph()`)
  - `nodes.py` — all node implementations (triage, extract_entities, agent_node, conflict_guard_node, update_state_after_tools)
  - `state.py` — `GraphState` (TypedDict for legacy graph), `AgentState` (TypedDict for ReAct graph)
  - `prompts.py` — system prompt templates
- Depends on: `services/llm.py`, `services/graph_service.py`, `tools/`
- Used by: `routers/chat.py` (instantiates `build_react_agent_graph()` at module load)

**Tools Layer:**
- Purpose: Provide typed, validated tool functions that the ReAct agent can call
- Location: `backend/app/tools/`
- Contains:
  - `drug_tools.py` — `search_drug_by_name`, `search_drugs_by_symptom`, `check_drug_conflicts`
  - `retrieval_tools.py` — `retrieve_hybrid` (wraps `HybridRetrievalService`)
  - `user_tools.py` — `get_constitution_profile` (Tortoise ORM query)
  - `responses.py` — Pydantic response models for all tools (`DrugDetailResponse`, `ConflictCheckResponse`, etc.)
  - `__init__.py` — `ALL_TOOLS` list used by `agent_node` via `llm.bind_tools(ALL_TOOLS)`
- Depends on: `services/graph_service.py`, `services/hybrid_retrieval.py`, `models/user.py`
- Used by: `agent/nodes.py` agent_node; `agent/graph.py` via `ToolNode(ALL_TOOLS)`

**Services Layer:**
- Purpose: Domain business logic; each service is a module-level singleton
- Location: `backend/app/services/`
- Contains:
  - `llm.py` — `LLMService` singleton; ChatOpenAI with provider routing (qwen/glm/deepseek)
  - `graph_service.py` — `TCMGraphService` singleton; Neo4j driver and Cypher queries
  - `vector_service.py` — `VectorService`; QdrantClient + SentenceTransformer BGE embedding
  - `hybrid_retrieval.py` — `HybridRetrievalService`; coordinates vector + graph then calls RRF
  - `rrf.py` — `reciprocal_rank_fusion()` pure function (no external deps)
  - `memory_service.py` — `MemoryService` singleton; Mem0 client over Qdrant backend
- Depends on: `core/config.py` (settings), external databases
- Used by: Tools layer, routers directly (e.g., `graph.py` router calls `tcm_graph`)

**Data / ORM Layer:**
- Purpose: Persistent structured storage via Tortoise ORM (async MySQL)
- Location: `backend/app/models/`
- Contains:
  - `user.py` — `User` model with `constitutions` JSONField
  - `history.py` — `ChatHistory` model keyed by `session_id`
  - `drug.py` — `Drug` model (TCM dictionary)
  - `mixins.py` — `TimestampMixin`, `SoftDeleteMixin`
- Depends on: Nothing in app (pure ORM)
- Used by: Routers, tools (`user_tools.py`)

**Core / Infrastructure Layer:**
- Purpose: Application-wide config, security, and logging
- Location: `backend/app/core/`
- Contains:
  - `config.py` — `Settings` (pydantic-settings from `.env`), `TORTOISE_ORM` dict
  - `security.py` — JWT (`HS256`, 24h expiry) + bcrypt password hashing
  - `logging.py` — structured logging setup (text/JSON format)
- Depends on: Nothing else in app
- Used by: All other layers

**Frontend Layer:**
- Purpose: Vue 3 SPA consuming the backend SSE stream and REST API
- Location: `frontend/src/`
- Contains: stores (Pinia), composables (SSE logic), views, components, api clients
- Depends on: Backend HTTP/SSE API
- Used by: End users in browser

---

## Data Flow

**Primary: Streaming Chat Request**

1. `POST /api/chat/stream` received in `routers/chat.py::chat_stream()`
2. User message saved to MySQL `chat_history` via Tortoise ORM (`ChatHistory.save()`)
3. `AgentState` assembled with system prompt (user constitution injected), initial messages
4. `react_agent.astream_events(initial_state, version="v2")` begins async iteration
5. **ReAct Loop begins in `agent/graph.py`:**
   - `triage` node: LLM structured output (`TriageDecision`) classifies intent (chat vs. medical)
   - `agent` node: LLM with `bind_tools(ALL_TOOLS)` selects which tools to call
   - `tools` node: `ToolNode` executes selected tools; each tool calls service singletons
   - `update_state` node: records executed tool call signatures in `tool_call_history` to prevent duplicates
   - `conflict_guard` node: if agent response contains drug names and no conflict check ran, inserts forced `check_drug_conflicts` tool call
   - Loop exits when: no tool calls remain, max_iterations (5) reached, or all remaining calls are duplicates
6. `on_tool_start`, `on_tool_end`, `on_chat_model_stream` LangGraph events mapped to SSE events by `sse_event()`
7. `conflict_warning` SSE event emitted when `check_drug_conflicts` returns `has_conflicts=True`
8. `done` SSE event always emitted on clean exit; `error` SSE event on exception
9. Final AI response content saved to MySQL in `finally` block with `anyio.CancelScope(shield=True)`

**Hybrid Retrieval Sub-flow (inside `retrieve_hybrid` tool):**

1. `VectorService.embed_query(query)` — BGE query embedding with `BGE_QUERY_PREFIX`
2. `QdrantClient.query_points(collection_name, query_vector)` — cosine similarity search
3. `TCMGraphService.find_drugs_by_symptom(query)` — Cypher `MATCH (d:Drug)-[:TREATS]->(s:Symptom)` text match
4. `reciprocal_rank_fusion(vector_results, graph_results)` — RRF k=60 merge
5. Sorted `HybridSearchResponse` returned to agent

**State Management:**
- Backend: `AgentState` TypedDict passed through LangGraph graph; mutable only via node return values
- Frontend: Pinia `chatStore` holds sessions, messages, `activeToolCalls`, `activeConflictWarnings`, `isStreaming`; `useSSEStream` composable drives mutations

---

## Key Abstractions

**AgentState (ReAct state container):**
- Purpose: Carry all mutable state through the LangGraph ReAct loop
- Location: `backend/app/agent/state.py`
- Fields: `messages` (add_messages reducer), `iterations`, `max_iterations`, `tool_call_history`, `conflicts_checked`, `is_chat`, `entities`, `user_id`

**SSEEventType (event contract):**
- Purpose: Typed bridge between LangGraph internal events and frontend consumption
- Location: `backend/app/api/sse_events.py`
- Values: `agent_start`, `tool_call`, `tool_result`, `content`, `conflict_warning`, `done`, `error`

**Tool Response Models (Pydantic):**
- Purpose: Ensure every tool returns a typed, serializable Pydantic model — no raw dicts
- Location: `backend/app/tools/responses.py`
- Models: `DrugDetailResponse`, `DrugsListResponse`, `ConflictCheckResponse`, `HybridSearchResponse`, `ConstitutionProfileResponse`
- Convention: All models include a `source` `Literal` field (`"graph"`, `"database"`, `"vector"/"graph"/"both"`)

**Service Singletons:**
- Purpose: Module-level instances shared across all requests; no per-request instantiation
- Pattern: `tcm_graph = TCMGraphService()`, `llm_service = LLMService()`, `hybrid_retrieval = HybridRetrievalService()`, `memory_service = MemoryService.get_instance()`
- Location: bottom of each `backend/app/services/*.py` file

---

## Entry Points

**Backend Application:**
- Location: `backend/app/main.py`
- Triggers: `uvicorn app.main:app --reload --port 8000`
- Responsibilities: FastAPI app creation, CORS middleware, Tortoise ORM init in `lifespan`, router registration at `/api/*`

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

**Strategy:** Explicit typed errors propagated through SSE stream; database saves shielded from cancellation

**Patterns:**
- LangGraph event loop: event-level `try/except` with `logger.warning` and `continue` — individual bad events do not abort the stream
- Stream-level `try/except`: catches any unhandled error, emits `SSEEventType.ERROR` SSE event
- `finally` block with `anyio.CancelScope(shield=True)`: guarantees MySQL save of final AI response even if client disconnects
- Tool layer: returns empty Pydantic model on "not found" rather than `None` (D-03 convention: `neo4j_id=-1`, empty lists)
- Service layer: `try/except` with `logger.error(...)` returns empty list/dict fallback

---

## Cross-Cutting Concerns

**Logging:** Structured logging via `logging.getLogger(__name__)`; all log calls use `extra={...}` dict fields — no f-string interpolation in log messages. Format controlled by `LOG_FORMAT` env var (`text` dev / `json` prod). Configured in `backend/app/core/logging.py`.

**Validation:** Pydantic v2 models used throughout — request bodies, tool responses, SSE event data. `pydantic-settings` for config. No bare `dict[str, Any]` in tool return values.

**Authentication:** JWT Bearer token (`HS256`, 24h TTL) verified in `backend/app/deps.py::get_current_user()`. Injected as FastAPI `Depends` on all protected endpoints. No session state on server.

**Configuration:** Single `Settings` instance (`backend/app/core/config.py`) loaded from `.env` via `pydantic-settings`. All service singletons read from `settings` at init time — no direct `os.environ` access in services.

---

*Architecture analysis: 2026-04-04*
