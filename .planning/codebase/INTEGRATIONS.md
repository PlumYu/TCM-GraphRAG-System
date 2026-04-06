# External Integrations

**Analysis Date:** 2026-04-04

## APIs & External Services

**LLM Providers (OpenAI-compatible interface):**

All LLM calls go through `langchain-openai.ChatOpenAI` with configurable base URLs. Provider is selected via `LLM_PROVIDER` env var. Implementation: `backend/app/services/llm.py`.

- **Qwen (Alibaba DashScope)** - Default provider
  - SDK/Client: `langchain-openai` (`ChatOpenAI`)
  - Base URL: `https://dashscope.aliyuncs.com/compatible-mode/v1`
  - Default model: `qwen-plus`
  - Auth env var: `LLM_API_KEY` (legacy fallback: `DASHSCOPE_API_KEY`)

- **GLM (Zhipu AI)**
  - SDK/Client: `langchain-openai` (`ChatOpenAI`)
  - Base URL: `https://open.bigmodel.cn/api/paas/v4/`
  - Default model: `glm-4`
  - Auth env var: `LLM_API_KEY`

- **DeepSeek**
  - SDK/Client: `langchain-openai` (`ChatOpenAI`)
  - Base URL: `https://api.deepseek.com/v1`
  - Default model: `deepseek-chat`
  - Auth env var: `LLM_API_KEY`

Provider switching is zero-code: change `LLM_PROVIDER` env var. Base URL and model name can be individually overridden with `LLM_BASE_URL` and `LLM_MODEL_NAME`.

**Hugging Face (local model download):**
- Embedding model `BAAI/bge-large-zh-v1.5` is loaded locally via `sentence-transformers`
- Downloaded on first run to default HuggingFace cache directory
- No API key required; purely local inference
- Device: `EMBEDDING_DEVICE` env var (default `cuda`)

## Data Storage

**Databases:**

All three database services are defined in `docker-compose.yml` and run as containers.

**MySQL 5.7** - Primary relational store
- Tables: `users`, `drugs`, `chat_history`
- ORM: Tortoise ORM (async) with asyncmy driver
- Migration tool: Aerich
- Connection env vars: `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`
- Connection URL format (Tortoise): `mysql://{user}:{password}@{host}:{port}/{db}`
- Schema initialized in FastAPI lifespan via `Tortoise.generate_schemas(safe=True)` (`backend/app/main.py`)
- Charset: utf8mb4, collation utf8mb4_unicode_ci

**Neo4j 5.15.0** - Knowledge graph
- Node labels: `Drug`, `Ingredient`, `Symptom`
- Relationship types: `TREATS`, `CONTAINS`, `CONFLICTS_WITH`
- APOC plugin enabled (`NEO4J_PLUGINS=["apoc"]`)
- Protocol: Bolt on port 7687
- Browser UI on port 7474
- Client: `neo4j` Python driver (`GraphDatabase.driver`)
- Auth env vars: `NEO4J_URI`, `NEO4J_USER`, `NEO4J_PASSWORD`
- Implementation: `backend/app/services/graph_service.py`
- Data import scripts: `backend/scripts/init_db_data.py`, `backend/scripts/import_risk_data.py`

**Qdrant v1.17.1** - Vector database
- Collections: `tcm_drugs`, `tcm_ingredients`, `tcm_symptoms` (each 1024-dim cosine)
- Additional collection: `tcm_memories` (Mem0 user memory, same Qdrant instance)
- REST API + Dashboard on port 6333; gRPC on port 6334
- Client: `qdrant-client` Python SDK
- Auth env vars: `QDRANT_HOST`, `QDRANT_PORT`, `QDRANT_API_KEY` (optional)
- Implementation: `backend/app/services/vector_service.py`
- Vector indexing script: `backend/scripts/embed_to_qdrant.py`

**File Storage:**
- Local filesystem only. Import data at `backend/data/tcm_mock_data.csv`. No remote blob storage.

**Caching:**
- None. No Redis or in-process cache layer.

## Authentication & Identity

**Auth Provider:** Custom (no third-party identity provider)

- JWT tokens: HS256 algorithm, 24-hour TTL
- Token generation/validation: `python-jose` (`backend/app/core/security.py`)
- Password hashing: `bcrypt` via `passlib`
- Token storage on frontend: `localStorage` (`frontend/src/stores/authStore.ts`)
- Token delivery: `Authorization: Bearer <token>` header
- Auth middleware: FastAPI `Depends(get_current_user)` on all protected endpoints (`backend/app/deps.py`)
- Auth endpoints: `POST /api/auth/register`, `POST /api/auth/login` (`backend/app/routers/auth.py`)
- No refresh token mechanism; no OAuth/OIDC.

## User Memory System

**Mem0 (mem0ai >= 0.1.0)** - Persistent user memory backed by Qdrant
- Implementation: `backend/app/services/memory_service.py`
- Vector backend: Qdrant collection `tcm_memories` (reuses existing Qdrant instance)
- Embedder: HuggingFace `BAAI/bge-large-zh-v1.5` (1024-dim, same as TCM knowledge vectors)
- LLM for memory extraction: same provider as main LLM (configured via `LLM_*` env vars)
- Memory categories and TTL:
  - `constitution` (TCM body type): 36500-day TTL (effectively permanent)
  - `symptoms`, `history`: 30-day TTL
  - `allergies`, `preferences`: permanent
- Mem0 API is synchronous; all calls wrapped in `asyncio.to_thread()` to avoid blocking
- Memory CRUD exposed via `backend/app/routers/memory.py` at `/api/memories`

## Monitoring & Observability

**Error Tracking:**
- None (no Sentry, Datadog, or equivalent)

**Logs:**
- Structured logging via Python `logging` module + `python-json-logger`
- Format: `text` in development, `json` in production (controlled by `LOG_FORMAT` env var)
- Configuration: `backend/app/core/logging.py`
- All service layers use `logger = logging.getLogger(__name__)`
- Extra fields passed as structured dict: `logger.info("msg", extra={...})`

## CI/CD & Deployment

**Hosting:**
- Not configured in repo. No Dockerfile for backend or frontend. Only database services have Docker definitions.

**CI Pipeline:**
- None detected. No `.github/workflows/`, `.gitlab-ci.yml`, or similar.

## Webhooks & Callbacks

**Incoming:**
- None.

**Outgoing:**
- None. The SSE streaming at `POST /api/chat/stream` is a server-to-client push over HTTP long-polling, not a webhook.

## SSE Event Protocol

The backend streams events from the LangGraph agent to the frontend over SSE. This is the primary real-time integration point between frontend and backend.

- Backend implementation: `backend/app/routers/chat.py` (`event_generator`)
- Frontend consumer: `frontend/src/composables/useSSEStream.ts`
- Transport: `fetch()` + `ReadableStream` + `AbortController` (not `EventSource`)
- Event format: `data: <JSON>\n\n`

| Event Type | Direction | Payload Fields |
|---|---|---|
| `agent_start` | server → client | `session_id` |
| `tool_call` | server → client | `id`, `name`, `args` |
| `tool_result` | server → client | `id`, `name`, `result` |
| `content` | server → client | `text` |
| `conflict_warning` | server → client | `severity`, `pairs`, `reasons` |
| `done` | server → client | `session_id`, `max_steps_reached` |
| `error` | server → client | `message`, `code` |

## Environment Configuration

**Required env vars (backend):**
- `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME` — MySQL connection
- `SECRET_KEY` — JWT signing secret
- `LLM_API_KEY` — LLM provider API key

**Optional env vars with defaults:**
- `LLM_PROVIDER` (default: `qwen`) — `qwen` | `glm` | `deepseek`
- `LLM_BASE_URL` — Override provider base URL
- `LLM_MODEL_NAME` — Override model name
- `NEO4J_URI` (default: `neo4j://localhost:7687`)
- `NEO4J_USER` (default: `neo4j`)
- `NEO4J_PASSWORD` (default: `tcm_password_123`)
- `QDRANT_HOST` (default: `localhost`)
- `QDRANT_PORT` (default: `6333`)
- `QDRANT_API_KEY` — Optional; omit for unauthenticated local Qdrant
- `EMBEDDING_MODEL` (default: `BAAI/bge-large-zh-v1.5`)
- `EMBEDDING_DEVICE` (default: `cuda`)
- `EMBEDDING_BATCH_SIZE` (default: `16`)
- `LOG_FORMAT` (default: `text`) — `text` | `json`

**Secrets location:**
- `backend/.env` (git-ignored). No secrets manager or vault integration.

---

*Integration audit: 2026-04-04*
