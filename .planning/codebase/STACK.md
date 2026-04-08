# Technology Stack

**Analysis Date:** 2026-04-04

## Languages

**Primary:**
- Python 3.11+ - Backend application (FastAPI, LangGraph agent, services, data scripts)
- TypeScript - Frontend composables and stores (`frontend/src/composables/`, `frontend/src/stores/`)

**Secondary:**
- JavaScript - Frontend utilities and request layer (`frontend/src/utils/request.js`, `frontend/src/utils/message.js`)
- Cypher - Neo4j knowledge graph queries (`backend/app/services/graph_service.py`)

## Runtime

**Backend:**
- Python >= 3.11 (required, uses `match` statements and modern type syntax)

**Frontend:**
- Node.js (version managed by project; ES module type declared in `frontend/package.json`)

**Package Manager:**
- Backend: `uv` (fast Python package manager); lockfile at `backend/uv.lock`
- Frontend: npm; lockfile at `frontend/package-lock.json`

## Frameworks

**Core (Backend):**
- FastAPI >= 0.119.0 - Web framework, REST API, SSE streaming (`backend/app/main.py`)
- Uvicorn >= 0.32.0 - ASGI server
- Tortoise ORM >= 0.25.4 - Async ORM for MySQL (`backend/app/models/`)
- LangGraph >= 1.1.3 - ReAct Agent StateGraph pipeline (`backend/app/agent/graph.py`)
- LangChain >= 1.2.13 + langchain-openai >= 1.1.12 - LLM abstraction layer (`backend/app/services/llm.py`)

**Core (Frontend):**
- Vue 3.5.24 - UI framework (Composition API + `<script setup>`)
- Vue Router 4.6.4 - Client-side routing with JWT guards (`frontend/src/router/`)
- Pinia 3.0.4 - State management (`frontend/src/stores/authStore.ts`, `frontend/src/stores/chatStore.ts`)

**Testing:**
- Backend: pytest >= 8.0, pytest-asyncio >= 0.23, pytest-cov >= 5.0 (`backend/tests/`)
- Frontend: Vitest >= 4.1.2 + @vue/test-utils >= 2.4.6 + happy-dom

**Build/Dev:**
- Backend: hatchling (build backend declared in `backend/pyproject.toml`)
- Frontend: rolldown-vite@7.2.5 (aliased as `vite` via npm overrides in `frontend/package.json`)
- Frontend CSS: Tailwind CSS 4.2.2 via `@tailwindcss/vite` plugin

## Key Dependencies

**AI/ML:**
- `mem0ai >= 0.1.0` - User memory system backed by Qdrant (`backend/app/services/memory_service.py`)
- `sentence-transformers >= 5.0.0` - BGE embedding model (`BAAI/bge-large-zh-v1.5`, 1024-dim) (`backend/app/services/vector_service.py`)
- `torch >= 2.6.0` - Required by sentence-transformers; model loaded in FP16 to reduce VRAM

**Databases:**
- `neo4j >= 5.15.0, < 6.0.0` - Knowledge graph driver (`backend/app/services/graph_service.py`)
- `qdrant-client >= 1.17.0` - Vector database client (`backend/app/services/vector_service.py`)
- `asyncmy >= 0.2.0` - Async MySQL driver (used by Tortoise ORM)
- `pymysql >= 1.1.0` - Sync MySQL driver (used by Aerich migrations)

**Auth & Security:**
- `python-jose[cryptography] >= 3.3.0` - JWT token generation/validation (HS256, 24h TTL) (`backend/app/core/security.py`)
- `passlib[bcrypt] >= 1.7.4` + `bcrypt` - Password hashing (`backend/app/core/security.py`)

**Data/NLP:**
- `jieba >= 0.42.1` - Chinese word segmentation for keyword extraction (`backend/app/routers/chat.py`)
- `pandas >= 2.0.0` - Data processing in import scripts (`backend/scripts/`)

**Configuration:**
- `pydantic >= 2.0.0` + `pydantic-settings >= 2.0.0` - Settings management and request/response validation
- `python-dotenv >= 1.0.0` - `.env` file loading

**Frontend Critical:**
- `axios >= 1.13.5` - HTTP client (`frontend/src/utils/request.js`)
- `echarts >= 6.0.0` - Knowledge graph visualization (`frontend/src/views/Graph.vue`)
- `element-plus >= 2.13.6` - UI component library
- `markdown-it >= 14.1.1` + `highlight.js >= 11.11.1` - Markdown rendering with syntax highlighting (`frontend/src/components/MarkdownRenderer.vue`)

**Logging:**
- `python-json-logger` - Structured JSON logging in production (`backend/app/core/logging.py`)
- Log format toggles: `text` (dev) / `json` (prod) via `LOG_FORMAT` env var

## Configuration

**Environment:**
- Backend reads from `backend/.env` via pydantic-settings `SettingsConfigDict(env_file=".env")`
- Settings class: `backend/app/core/config.py`
- Required vars: `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`, `SECRET_KEY`, `LLM_API_KEY`
- Optional vars: `NEO4J_URI`, `NEO4J_USER`, `NEO4J_PASSWORD`, `QDRANT_HOST`, `QDRANT_PORT`, `QDRANT_API_KEY`, `EMBEDDING_MODEL`, `EMBEDDING_DEVICE`, `LLM_PROVIDER`, `LLM_BASE_URL`, `LLM_MODEL_NAME`, `LOG_FORMAT`, `REDIS_URL`, `RERANKER_MODEL`, `MODEL_POOL_CONFIG`, `VLM_PROVIDER`, `VLM_API_KEY`, `VLM_MODEL_NAME`, `ASR_ENABLED`, `ASR_MODEL`, `OLLAMA_ENABLED`, `OLLAMA_BASE_URL`, `UPLOAD_DIR`, `MAX_UPLOAD_SIZE`, `DOCUMENT_COLLECTION`, `MEMORY_TTL_CONSTITUTION_DAYS`, `MEMORY_TTL_SYMPTOM_DAYS`

**Database Migrations:**
- Tool: Aerich (configured in `backend/pyproject.toml` under `[tool.aerich]`)
- Migration dir: `backend/migrations/`

**Build:**
- Backend build config: `backend/pyproject.toml`
- Frontend build config: `frontend/vite.config.*` (implied by rolldown-vite)
- Ruff linting config: `backend/pyproject.toml` `[tool.ruff]`, line-length 88, selects E, F, I

## Platform Requirements

**Development:**
- CUDA-capable GPU strongly recommended (embedding model loads on `EMBEDDING_DEVICE=cuda`; FP16 mode uses ~621MB VRAM)
- Docker + Docker Compose for database services
- Python >= 3.11, Node.js (any LTS)

**Production:**
- Four containerized database services defined in `docker-compose.yml`:
  - MySQL 8.4 on port 3306
  - Neo4j 5.15.0 on ports 7474 (browser) and 7687 (Bolt)
  - Qdrant v1.17.1 on ports 6333 (REST+dashboard) and 6334 (gRPC)
  - Redis on port 6379
- FastAPI served via Uvicorn; no reverse proxy config present in repo

---

*Stack analysis: 2026-04-04*
