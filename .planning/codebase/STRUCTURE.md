# Codebase Structure

**Analysis Date:** 2026-04-04

## Directory Layout

```
TCM-GraphRAG-System/
├── backend/                    # Python FastAPI backend
│   ├── app/                    # Application package
│   │   ├── main.py             # FastAPI entry point + lifespan
│   │   ├── deps.py             # FastAPI dependency injection (JWT auth)
│   │   ├── agent/              # LangGraph agent pipeline
│   │   │   ├── graph.py        # StateGraph builders (legacy + ReAct)
│   │   │   ├── nodes.py        # Node implementations
│   │   │   ├── state.py        # GraphState / AgentState TypedDicts
│   │   │   └── prompts.py      # System prompt templates
│   │   ├── api/                # SSE event system (not REST routers)
│   │   │   ├── sse_events.py   # SSEEventType enum + sse_event() serializer
│   │   │   └── sse_models.py   # SSE event Pydantic models
│   │   ├── core/               # Infrastructure layer
│   │   │   ├── config.py       # Settings (pydantic-settings) + TORTOISE_ORM dict
│   │   │   ├── security.py     # JWT + bcrypt
│   │   │   └── logging.py      # Structured logging setup
│   │   ├── models/             # Tortoise ORM models (MySQL)
│   │   │   ├── user.py         # User (with constitutions JSONField)
│   │   │   ├── drug.py         # Drug (TCM dictionary)
│   │   │   ├── history.py      # ChatHistory (session_id + session_title)
│   │   │   └── mixins.py       # TimestampMixin / SoftDeleteMixin
│   │   ├── routers/            # FastAPI route handlers
│   │   │   ├── auth.py         # POST /api/auth/register, /login
│   │   │   ├── chat.py         # POST /api/chat/stream, GET /api/chat/history, sessions
│   │   │   ├── drugs.py        # GET /api/drugs (search/detail)
│   │   │   ├── graph.py        # GET /api/graph/visualize
│   │   │   ├── user.py         # GET/PATCH /api/user (profile/constitution-test)
│   │   │   └── memory.py       # GET/POST/DELETE /api/memories
│   │   ├── schemas/            # Request/response Pydantic schemas
│   │   ├── services/           # Business logic singletons
│   │   │   ├── llm.py          # LLMService (ChatOpenAI multi-provider)
│   │   │   ├── graph_service.py# TCMGraphService (Neo4j Cypher queries)
│   │   │   ├── vector_service.py # VectorService (Qdrant + BGE embeddings)
│   │   │   ├── hybrid_retrieval.py # HybridRetrievalService (vector+graph+RRF)
│   │   │   ├── rrf.py          # reciprocal_rank_fusion() pure function
│   │   │   └── memory_service.py # MemoryService (Mem0 over Qdrant)
│   │   ├── tools/              # LangChain @tool functions for agent
│   │   │   ├── __init__.py     # ALL_TOOLS list registration
│   │   │   ├── drug_tools.py   # search_drug_by_name, search_drugs_by_symptom, check_drug_conflicts
│   │   │   ├── retrieval_tools.py # retrieve_hybrid
│   │   │   ├── user_tools.py   # get_constitution_profile
│   │   │   └── responses.py    # Pydantic response models for all tools
│   │   └── db/                 # Database utilities (if any)
│   ├── migrations/             # Aerich migration files
│   │   └── models/             # Migration SQL scripts
│   ├── scripts/                # One-time data initialization scripts
│   │   ├── init_db_data.py     # TCM data -> MySQL + Neo4j
│   │   ├── import_risk_data.py # Conflict rules -> Neo4j
│   │   ├── embed_to_qdrant.py  # Vector index -> Qdrant
│   │   └── inspect_data.py     # Data inspection utility
│   ├── tests/                  # pytest test suite
│   │   └── test_sse_stream.py  # SSE stream tests
│   ├── data/                   # Raw data files (CSV)
│   ├── pyproject.toml          # uv + dependencies
│   └── uv.lock
├── frontend/                   # Vue 3 SPA
│   └── src/
│       ├── api/                # Axios API client modules
│       │   ├── chat.js         # /api/chat endpoints
│       │   ├── user.js         # /api/user endpoints
│       │   ├── memory.js       # /api/memories endpoints
│       │   └── graph.js        # /api/graph endpoints
│       ├── composables/        # Vue 3 composable functions
│       │   └── useSSEStream.ts # SSE fetch + AbortController + event dispatch
│       ├── stores/             # Pinia stores
│       │   ├── authStore.ts    # Authentication + constitution + localStorage
│       │   └── chatStore.ts    # Sessions + messages + tool calls + conflict warnings
│       ├── components/         # Shared UI components
│       │   ├── MarkdownRenderer.vue      # markdown-it + highlight.js
│       │   ├── ConflictWarningCard.vue   # CRITICAL/WARNING/INFO badge card
│       │   ├── Button.vue
│       │   └── Input.vue
│       ├── views/              # Page-level Vue components
│       │   ├── Chat.vue        # Main chat interface
│       │   ├── Home.vue        # Landing page
│       │   ├── Login.vue
│       │   ├── Register.vue
│       │   ├── Profile.vue     # User profile management
│       │   ├── Memories.vue    # Mem0 memory management UI
│       │   ├── Graph.vue       # Neo4j knowledge graph visualization
│       │   └── ConstitutionTest.vue  # TCM constitution quiz
│       ├── layout/             # MainLayout (sidebar + content area)
│       ├── router/             # Vue Router with JWT route guards
│       └── utils/              # Shared utilities
│           ├── request.js      # Axios instance with auth header
│           ├── message.js      # Toast/notification helper
│           └── tcmQuestions.js # Constitution test question data
├── docker-compose.yml          # MySQL + Neo4j + Qdrant containers
├── neo4j_data/                 # Neo4j data volume (git-ignored)
├── qdrant_data/                # Qdrant data volume (git-ignored)
├── mysql_data/                 # MySQL data volume (git-ignored)
└── CLAUDE.md                   # Project instructions for Claude Code
```

---

## Directory Purposes

**`backend/app/agent/`:**
- Purpose: LangGraph StateGraph pipeline — intent triage, ReAct loop, conflict safety guard
- Key files: `graph.py` (graph builders), `nodes.py` (all node logic), `state.py` (state schemas)
- Note: `build_react_agent_graph()` is the active graph; `build_tcm_graph()` is legacy

**`backend/app/api/`:**
- Purpose: SSE event serialization layer — NOT the REST routers (those are in `routers/`)
- Key files: `sse_events.py` (enum + serializer), `sse_models.py` (models)

**`backend/app/core/`:**
- Purpose: Infrastructure and cross-cutting concerns with no domain logic
- Key files: `config.py` (all settings), `security.py` (JWT/bcrypt), `logging.py`

**`backend/app/models/`:**
- Purpose: Tortoise ORM model definitions (MySQL tables)
- All models inherit from `tortoise.Model`; `User` and `Drug` additionally use mixins

**`backend/app/routers/`:**
- Purpose: HTTP endpoint definitions; thin layer that calls services/agent
- Pattern: Each file creates one `APIRouter()`; registered in `main.py` with prefix

**`backend/app/services/`:**
- Purpose: All domain business logic; each file exports exactly one singleton instance
- Pattern: `some_service = SomeService()` at module bottom; imported directly by name

**`backend/app/tools/`:**
- Purpose: LangChain `@tool`-decorated functions exposed to the ReAct agent
- `responses.py` is shared across all tools — import from here, not redefined per-tool
- `__init__.py` defines `ALL_TOOLS` list; add new tools here to register them

**`backend/scripts/`:**
- Purpose: One-time data population scripts, not part of the running application
- Run order: `init_db_data.py` → `import_risk_data.py` → `embed_to_qdrant.py`

**`backend/migrations/`:**
- Purpose: Aerich database migration files
- Never delete or modify existing migration files

**`frontend/src/composables/`:**
- Purpose: Reusable Vue 3 composition API logic
- `useSSEStream.ts` is the core SSE consumer — all chat streaming flows through here

**`frontend/src/stores/`:**
- Purpose: Pinia global state
- `authStore.ts`: user identity, token, constitutions (persisted to localStorage)
- `chatStore.ts`: session list, per-session messages, live tool call states, conflict warnings

---

## Key File Locations

**Entry Points:**
- `backend/app/main.py`: FastAPI app, CORS, Tortoise ORM lifespan, router registration
- `frontend/src/router/index.{js,ts}`: Vue Router with JWT guards

**Configuration:**
- `backend/app/core/config.py`: `Settings` class — all env vars with defaults
- `backend/.env`: Runtime secrets (never committed; see `.env` section in CLAUDE.md)
- `docker-compose.yml`: Container configuration for MySQL, Neo4j, Qdrant

**Core Business Logic:**
- `backend/app/agent/graph.py`: `build_react_agent_graph()` — active agent
- `backend/app/agent/nodes.py`: all node implementations including `conflict_guard_node`
- `backend/app/services/hybrid_retrieval.py`: `hybrid_retrieve()` — the retrieval pipeline
- `backend/app/services/rrf.py`: `reciprocal_rank_fusion()` — pure merge function

**Data Layer:**
- `backend/app/models/user.py`: User with `constitutions: JSONField`
- `backend/app/models/history.py`: ChatHistory with `session_id`, `session_title`
- `backend/app/deps.py`: `get_current_user` FastAPI dependency

**SSE Contract:**
- `backend/app/api/sse_events.py`: `SSEEventType` — the typed event names frontend relies on
- `frontend/src/composables/useSSEStream.ts`: frontend SSE consumer and event dispatcher

**Tool Registration:**
- `backend/app/tools/__init__.py`: `ALL_TOOLS` list — add new tools here
- `backend/app/tools/responses.py`: all tool Pydantic response models

---

## Naming Conventions

**Python Files:**
- Snake case: `graph_service.py`, `hybrid_retrieval.py`, `memory_service.py`
- Router files named after domain noun: `auth.py`, `chat.py`, `drugs.py`, `graph.py`, `user.py`, `memory.py`
- Test files: `test_<module_name>.py`

**Python Classes:**
- PascalCase: `TCMGraphService`, `LLMService`, `AgentState`, `SSEEventType`
- Pydantic models: PascalCase with descriptive suffix — `DrugDetailResponse`, `ConflictCheckResponse`

**Python Functions:**
- Snake case: `reciprocal_rank_fusion()`, `build_react_agent_graph()`, `embed_query()`
- Node functions: `{concept}_node` — `triage_node`, `conflict_guard_node`, `agent_node`
- Router functions: verb + noun — `chat_stream`, `get_chat_history`, `rename_session`

**Frontend Files:**
- Vue components: PascalCase — `Chat.vue`, `ConflictWarningCard.vue`, `MarkdownRenderer.vue`
- Composables: `use` prefix camelCase — `useSSEStream.ts`
- Stores: `{domain}Store.ts` — `authStore.ts`, `chatStore.ts`
- API modules: domain noun — `chat.js`, `user.js`, `memory.js`

**Frontend Variables/Functions:**
- camelCase throughout (TypeScript/JavaScript)
- Pinia store actions: verb + noun — `loadSessions`, `createSession`, `addMessage`

---

## Where to Add New Code

**New API Endpoint:**
- Add router function in `backend/app/routers/<domain>.py`
- Register in `backend/app/main.py` if a new file: `app.include_router(..., prefix="/api/...", tags=[...])`
- Add corresponding frontend API client function in `frontend/src/api/<domain>.js`

**New Agent Tool:**
- Implement `@tool`-decorated function in `backend/app/tools/<category>_tools.py`
- Add Pydantic response model to `backend/app/tools/responses.py`
- Register in `backend/app/tools/__init__.py` — add to imports and `ALL_TOOLS` list

**New LangGraph Node:**
- Implement async function `async def <name>_node(state: AgentState) -> dict:` in `backend/app/agent/nodes.py`
- Register in graph builder in `backend/app/agent/graph.py` using `builder.add_node()`
- Add edges/conditional edges in `build_react_agent_graph()`

**New Service:**
- Create `backend/app/services/<name>_service.py`
- Follow singleton pattern: class definition + `<name>_service = NameService()` at module bottom
- Read all config from `settings` (imported from `app.core.config`)

**New ORM Model:**
- Create `backend/app/models/<name>.py` extending `tortoise.Model`
- Register in `backend/app/core/config.py` TORTOISE_ORM `"models"` list
- Create Aerich migration: `aerich migrate --name <description>`

**New Frontend View:**
- Create `frontend/src/views/<ViewName>.vue`
- Add route in `frontend/src/router/` with auth guard if required

**New Pinia Store:**
- Create `frontend/src/stores/<domain>Store.ts`
- Use Composition API style (not Options API): `defineStore('name', () => { ... })`

---

## Special Directories

**`backend/migrations/`:**
- Purpose: Aerich ORM migration history
- Generated: Yes (by Aerich CLI)
- Committed: Yes — never delete

**`backend/data/`:**
- Purpose: Raw CSV data files for initial data population
- Generated: No (manually maintained)
- Committed: Yes (CSV files); large binary files excluded

**`backend/tests/`:**
- Purpose: pytest test suite
- Generated: No
- Location convention: `test_<module>.py` mirroring `app/` structure

**`neo4j_data/`, `qdrant_data/`, `mysql_data/`:**
- Purpose: Docker volume mounts for persistent database storage
- Generated: Yes (by Docker)
- Committed: No (git-ignored)

**`.planning/`:**
- Purpose: GSD planning documents — architecture analysis, phase plans, task lists
- Generated: Yes (by GSD commands)
- Committed: Yes

---

*Structure analysis: 2026-04-04*
