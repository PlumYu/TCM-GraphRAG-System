# CLAUDE.md

本文件为 Claude Code 提供项目上下文指引。

## 项目概述

**本草·循证 (TCM-GraphRAG-System)** — 基于 GraphRAG 的中医药可解释性智能诊疗系统 v1.0。

三核驱动架构（MySQL + Neo4j 知识图谱 + Qdrant 向量库），通过 LangGraph ReAct Agent + RRF 混合检索消除 LLM 幻觉，提供有依据的中药推荐。内置"十八反/十九畏"配伍禁忌检测，集成 Mem0 用户记忆系统实现个性化回答。

## 常用命令

### 启动服务

```bash
# 启动数据库容器（MySQL + Neo4j + Qdrant）
docker-compose up -d

# 启动后端
cd backend
uv sync
python -m uvicorn app.main:app --reload --port 8000

# 启动前端
cd frontend
npm install
npm run dev
```

### 数据初始化（首次或数据重建时执行）

```bash
cd backend
python scripts/init_db_data.py       # 中药数据 -> MySQL + Neo4j
python scripts/import_risk_data.py   # 配伍禁忌规则 -> Neo4j
python scripts/embed_to_qdrant.py    # 向量索引 -> Qdrant
```

### 测试

```bash
cd backend && pytest                 # 后端测试
cd frontend && npm run test          # 前端测试（Vitest）
```

### 调试入口

- FastAPI Swagger UI: http://localhost:8000/docs
- Neo4j 浏览器: http://localhost:7474 (neo4j / tcm_password_123)
- Qdrant Dashboard: http://localhost:6333/dashboard

## 后端架构

### 目录结构

```
backend/app/
├── main.py                 # FastAPI 入口（Lifespan 管理 Tortoise ORM）
├── agent/                  # LangGraph Agent 流水线
│   ├── graph.py            # StateGraph（Legacy + ReAct 两种图）
│   ├── nodes.py            # 节点实现（triage/agent/conflict_guard/update_state）
│   ├── state.py            # GraphState / AgentState
│   └── prompts.py          # 系统提示词
├── api/                    # SSE 事件系统
│   ├── sse_events.py       # SSEEventType 枚举 + sse_event() 序列化
│   └── sse_models.py       # 事件 Pydantic 模型
├── core/                   # 基础设施
│   ├── config.py           # Settings（MySQL/Neo4j/Qdrant/LLM/Mem0）
│   ├── security.py         # JWT (HS256, 24h) + bcrypt 密码哈希
│   └── logging.py          # 结构化日志
├── models/                 # Tortoise ORM 模型
│   ├── user.py             # User（含 constitutions JSONField）
│   ├── drug.py             # Drug（中药字典）
│   ├── history.py          # ChatHistory（session_id + session_title）
│   └── mixins.py           # TimestampMixin / SoftDeleteMixin
├── routers/                # API 路由
│   ├── auth.py             # /api/auth (register/login)
│   ├── chat.py             # /api/chat (stream/history/sessions)
│   ├── drugs.py            # /api/drugs (search/detail)
│   ├── graph.py            # /api/graph (visualize)
│   ├── user.py             # /api/user (profile/constitution-test)
│   └── memory.py           # /api/memories (CRUD)
├── services/               # 业务逻辑
│   ├── llm.py              # LLM 多供应商（Qwen/GLM/DeepSeek via OpenAI 接口）
│   ├── graph_service.py    # Neo4j Cypher 查询
│   ├── vector_service.py   # Qdrant 向量检索 + BGE 嵌入
│   ├── hybrid_retrieval.py # 混合检索（向量+图谱+RRF 融合）
│   ├── memory_service.py   # Mem0 记忆管理
│   └── rrf.py              # RRF 融合排序算法
├── tools/                  # Agent 工具集（5 个）
│   ├── drug_tools.py       # search_drug_by_name / search_drugs_by_symptom / check_drug_conflicts
│   ├── retrieval_tools.py  # retrieve_hybrid
│   ├── user_tools.py       # get_constitution_profile
│   └── responses.py        # 工具响应模型（统一 source 字段）
├── schemas/                # 请求/响应 Pydantic 模型
└── deps.py                 # FastAPI 依赖（get_current_user）
```

### ReAct Agent 流水线

```
用户提问 -> triage（意图分流）
         -> agent（LLM + 工具绑定，最多 5 轮迭代）
         -> tools（ToolNode 执行）
         -> update_state（记录工具调用历史，防重复）
         -> conflict_guard（强制配伍检查后再回复）
         -> END（SSE 流式推送）
```

### SSE 事件类型

| 事件 | 含义 | 前端处理 |
|------|------|----------|
| `agent_start` | Agent 启动 | 记录 session_id |
| `tool_call` | 工具调用开始 | 显示 pending 状态 |
| `tool_result` | 工具调用完成 | 更新为 done |
| `content` | LLM 输出文本 | 逐字追加 |
| `conflict_warning` | 配伍禁忌警告 | 显示警告卡片 |
| `done` | 流式结束 | 关闭 loading |
| `error` | 错误信息 | 显示错误提示 |

### 三库协同

| 数据库 | 存储内容 | 用途 |
|--------|----------|------|
| MySQL | 用户、中药字典、聊天历史 | 结构化业务数据 |
| Neo4j | Drug/Ingredient/Symptom 节点 + 关系 | 知识图谱结构化查询 |
| Qdrant | 中药/成分/症状向量索引（BGE 1024 维） | 语义相似度检索 |

## 前端架构

```
frontend/src/
├── api/           # Axios API 封装（chat/user/memory/graph）
├── composables/   # 组合式函数
│   └── useSSEStream.ts  # SSE 事件流核心（fetch + AbortController）
├── stores/        # Pinia 状态管理
│   ├── authStore.ts     # 认证 + 体质 + localStorage 持久化
│   └── chatStore.ts     # 会话 + 消息 + 工具调用 + 冲突警告
├── components/    # 通用组件
│   ├── MarkdownRenderer.vue     # Markdown 渲染（markdown-it + highlight.js）
│   └── ConflictWarningCard.vue  # 配伍禁忌警告卡片（CRITICAL/WARNING/INFO）
├── views/         # 页面（Chat/Home/Login/Register/Profile/Memories/Graph/ConstitutionTest）
├── layout/        # MainLayout（侧边栏导航 + 内容区）
├── router/        # Vue Router（JWT 路由守卫）
└── utils/         # request.js / message.js / tcmQuestions.js
```

## 环境配置

后端需要 `backend/.env` 文件，必需字段：

```env
# MySQL
DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=root
DB_PASSWORD=root
DB_NAME=tcm_rag

# 安全
SECRET_KEY=your-secret-key

# Neo4j
NEO4J_URI=neo4j://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=tcm_password_123

# Qdrant
QDRANT_HOST=localhost
QDRANT_PORT=6333

# 嵌入模型
EMBEDDING_MODEL=BAAI/bge-large-zh-v1.5
EMBEDDING_DEVICE=cuda

# LLM（支持 qwen / glm / deepseek）
LLM_PROVIDER=qwen
LLM_API_KEY=sk-xxx
```

## 注意事项

- 后端依赖管理使用 `uv` + `pyproject.toml`（Python >= 3.11）
- 前端构建工具使用 Rolldown-Vite（rolldown-vite@7.x）
- Tortoise ORM 在 `main.py` 的 `lifespan` 中初始化
- BGE 嵌入模型查询时需加前缀，文档索引时不加
- Mem0 使用 Qdrant 作为向量后端，记忆按类别设置 TTL（体质永久，症状 30 天）
- 所有服务层使用单例模式
- conflict_guard 节点确保推荐药物前必须执行配伍检查

<!-- GSD:project-start source:PROJECT.md -->
## Project

**TCM-GraphRAG-System (本草·循证)**

基于 GraphRAG 的中医药可解释性智能诊疗系统。三核驱动架构（MySQL + Neo4j 知识图谱 + Qdrant 向量库），通过 LangGraph ReAct Agent + RRF 混合检索消除 LLM 幻觉，提供有循证依据的中药推荐。内置配伍禁忌检测和 Mem0 用户记忆系统。面向中医从业者、医学生/研究者和普通健康用户三类群体。

**Core Value:** 用户提出中医药相关问题时，系统必须基于知识图谱和向量检索返回有据可查的回答，而非纯 LLM 生成内容 — 可解释性和准确性是一切功能的基础。

### Constraints

- **Tech stack**: Python 3.11+ / FastAPI / LangGraph / Vue 3 — 延续 v1.0 技术栈，不做大切换
- **Dependencies**: 三库架构（MySQL + Neo4j + Qdrant）保持不变 — 已有数据和索引
- **GPU**: 嵌入模型需要 CUDA GPU — 多模态模型可能增加 GPU 需求
- **Compatibility**: 不破坏 v1.0 已有 API 接口和数据格式 — 新功能增量添加
- **Quality**: 每个阶段必须有对应测试 — 不再跳过测试直接上功能
<!-- GSD:project-end -->

<!-- GSD:stack-start source:codebase/STACK.md -->
## Technology Stack

## Languages
- Python 3.11+ - Backend application (FastAPI, LangGraph agent, services, data scripts)
- TypeScript - Frontend composables and stores (`frontend/src/composables/`, `frontend/src/stores/`)
- JavaScript - Frontend utilities and request layer (`frontend/src/utils/request.js`, `frontend/src/utils/message.js`)
- Cypher - Neo4j knowledge graph queries (`backend/app/services/graph_service.py`)
## Runtime
- Python >= 3.11 (required, uses `match` statements and modern type syntax)
- Node.js (version managed by project; ES module type declared in `frontend/package.json`)
- Backend: `uv` (fast Python package manager); lockfile at `backend/uv.lock`
- Frontend: npm; lockfile at `frontend/package-lock.json`
## Frameworks
- FastAPI >= 0.119.0 - Web framework, REST API, SSE streaming (`backend/app/main.py`)
- Uvicorn >= 0.32.0 - ASGI server
- Tortoise ORM >= 0.25.4 - Async ORM for MySQL (`backend/app/models/`)
- LangGraph >= 1.1.3 - ReAct Agent StateGraph pipeline (`backend/app/agent/graph.py`)
- LangChain >= 1.2.13 + langchain-openai >= 1.1.12 - LLM abstraction layer (`backend/app/services/llm.py`)
- Vue 3.5.24 - UI framework (Composition API + `<script setup>`)
- Vue Router 4.6.4 - Client-side routing with JWT guards (`frontend/src/router/`)
- Pinia 3.0.4 - State management (`frontend/src/stores/authStore.ts`, `frontend/src/stores/chatStore.ts`)
- Backend: pytest >= 8.0, pytest-asyncio >= 0.23, pytest-cov >= 5.0 (`backend/tests/`)
- Frontend: Vitest >= 4.1.2 + @vue/test-utils >= 2.4.6 + happy-dom
- Backend: hatchling (build backend declared in `backend/pyproject.toml`)
- Frontend: rolldown-vite@7.2.5 (aliased as `vite` via npm overrides in `frontend/package.json`)
- Frontend CSS: Tailwind CSS 4.2.2 via `@tailwindcss/vite` plugin
## Key Dependencies
- `mem0ai >= 0.1.0` - User memory system backed by Qdrant (`backend/app/services/memory_service.py`)
- `sentence-transformers >= 5.0.0` - BGE embedding model (`BAAI/bge-large-zh-v1.5`, 1024-dim) (`backend/app/services/vector_service.py`)
- `torch >= 2.6.0` - Required by sentence-transformers; model loaded in FP16 to reduce VRAM
- `neo4j >= 5.15.0, < 6.0.0` - Knowledge graph driver (`backend/app/services/graph_service.py`)
- `qdrant-client >= 1.17.0` - Vector database client (`backend/app/services/vector_service.py`)
- `asyncmy >= 0.2.0` - Async MySQL driver (used by Tortoise ORM)
- `pymysql >= 1.1.0` - Sync MySQL driver (used by Aerich migrations)
- `python-jose[cryptography] >= 3.3.0` - JWT token generation/validation (HS256, 24h TTL) (`backend/app/core/security.py`)
- `passlib[bcrypt] >= 1.7.4` + `bcrypt` - Password hashing (`backend/app/core/security.py`)
- `jieba >= 0.42.1` - Chinese word segmentation for keyword extraction (`backend/app/routers/chat.py`)
- `pandas >= 2.0.0` - Data processing in import scripts (`backend/scripts/`)
- `pydantic >= 2.0.0` + `pydantic-settings >= 2.0.0` - Settings management and request/response validation
- `python-dotenv >= 1.0.0` - `.env` file loading
- `axios >= 1.13.5` - HTTP client (`frontend/src/utils/request.js`)
- `echarts >= 6.0.0` - Knowledge graph visualization (`frontend/src/views/Graph.vue`)
- `element-plus >= 2.13.6` - UI component library
- `markdown-it >= 14.1.1` + `highlight.js >= 11.11.1` - Markdown rendering with syntax highlighting (`frontend/src/components/MarkdownRenderer.vue`)
- `python-json-logger` - Structured JSON logging in production (`backend/app/core/logging.py`)
- Log format toggles: `text` (dev) / `json` (prod) via `LOG_FORMAT` env var
## Configuration
- Backend reads from `backend/.env` via pydantic-settings `SettingsConfigDict(env_file=".env")`
- Settings class: `backend/app/core/config.py`
- Required vars: `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`, `SECRET_KEY`, `LLM_API_KEY`
- Optional vars: `NEO4J_URI`, `NEO4J_USER`, `NEO4J_PASSWORD`, `QDRANT_HOST`, `QDRANT_PORT`, `QDRANT_API_KEY`, `EMBEDDING_MODEL`, `EMBEDDING_DEVICE`, `LLM_PROVIDER`, `LLM_BASE_URL`, `LLM_MODEL_NAME`, `LOG_FORMAT`
- Tool: Aerich (configured in `backend/pyproject.toml` under `[tool.aerich]`)
- Migration dir: `backend/migrations/`
- Backend build config: `backend/pyproject.toml`
- Frontend build config: `frontend/vite.config.*` (implied by rolldown-vite)
- Ruff linting config: `backend/pyproject.toml` `[tool.ruff]`, line-length 88, selects E, F, I
## Platform Requirements
- CUDA-capable GPU strongly recommended (embedding model loads on `EMBEDDING_DEVICE=cuda`; FP16 mode uses ~621MB VRAM)
- Docker + Docker Compose for database services
- Python >= 3.11, Node.js (any LTS)
- Three containerized database services defined in `docker-compose.yml`:
- FastAPI served via Uvicorn; no reverse proxy config present in repo
<!-- GSD:stack-end -->

<!-- GSD:conventions-start source:CONVENTIONS.md -->
## Conventions

## Naming Patterns
- `snake_case` for all Python modules: `graph_service.py`, `hybrid_retrieval.py`, `memory_service.py`
- `conftest.py` for pytest fixtures, `test_<module_name>.py` for test files
- `camelCase` for composables with `use` prefix: `useSSEStream.ts`
- `PascalCase` for Vue component files: `ConflictWarningCard.vue`, `MarkdownRenderer.vue`
- `camelCase` for stores: `authStore.ts`, `chatStore.ts`
- `camelCase` for utilities: `request.js`, `message.js`
- Test files inside co-located `__tests__/` directory: `useSSEStream.test.ts`
- `PascalCase`: `VectorService`, `MemoryService`, `HybridRetrievalService`, `TriageDecision`, `SSEEventType`
- Pydantic models use `PascalCase` with descriptive suffix: `DrugDetailResponse`, `ConflictCheckResponse`, `HybridSearchResult`
- TypedDicts use `PascalCase`: `GraphState`, `AgentState`
- `snake_case` for all functions: `embed_query`, `stable_point_id`, `get_password_hash`
- Private helpers prefixed with `_`: `_contains_drug_names`, `_extract_drug_names_from_message`, `_get_memory_client`, `_calculate_expiry`
- Async node functions suffixed with `_node`: `triage_node`, `agent_node`, `conflict_guard_node`
- `UPPER_SNAKE_CASE` for module-level constants: `ALGORITHM`, `BGE_QUERY_PREFIX`, `COLLECTIONS`, `VECTOR_DIMENSION`, `DRUG_LIST`, `STOP_WORDS`
- `snake_case` for local variables and instance attributes
- `PascalCase` for interfaces: `SSEEventData`, `UserConstitution`, `ToolCall`, `ConflictWarning`
- Imports use `type` keyword for type-only imports: `import type { ToolCall, ConflictWarning }`
## Code Style
- Tool: `ruff format`
- Line length: 88 characters (configured in `backend/pyproject.toml`)
- Quote style: double quotes
- Indent style: spaces (4-space indentation)
- Tool: `ruff check`
- Enabled rules: `E` (pycodestyle errors), `F` (pyflakes), `I` (isort)
- No explicit formatter config detected; follows Vue 3 Composition API conventions
- 2-space indentation in `.ts` and `.vue` files
## Import Organization
- None configured — relative imports used throughout the frontend
- Backend uses `app.*` absolute package paths (installed via `uv`)
## Error Handling
- FastAPI `HTTPException` for client errors with explicit HTTP status codes:
- JWT errors caught specifically as `JWTError`, not bare `Exception`
- `try/except Exception as e` with structured logging, then return safe fallback (empty model or `False`):
- Services never raise to caller on third-party failures — degrade gracefully and log
- Inner event loop uses `except Exception` + `continue` to skip bad events without terminating the stream
- Outer generator catches `Exception` and emits `SSEEventType.ERROR` event
- `finally` block with `anyio.CancelScope(shield=True)` protects database writes from cancellation
- `AbortError` (DOMException) treated as user-initiated, not an error
- Other errors set `error.value` for UI display; stream reset via `finally` block:
- Axios interceptor handles 401 globally in `frontend/src/utils/request.js`
## Logging
- `text` format for development (human-readable)
- `json` format for production (pythonjsonlogger `CustomJsonFormatter`)
- String interpolation only used for positional `%s` args in warning/error (stdlib `logging` style)
- `extra={}` dict used for all contextual fields (user_id, session_id, collection, error)
## Comments
- Written in Chinese for business logic notes
- Written in English for technical implementation notes
- Decision/rationale comments reference ticket codes: `# D-09`, `# AGNT-02`, `# MEMO-06`
## Function Design
## Module Design
- `backend/app/tools/responses.py` — defines all tool response models with `source: Literal[...]` field
- Tools never return `None` — return empty model instances on not-found (e.g., `neo4j_id=-1`)
## Type Annotations
- `list[str]` not `List[str]`
- `dict[str, Any]` not `Dict[str, Any]`
- `tuple[str, str]` not `Tuple[str, str]`
<!-- GSD:conventions-end -->

<!-- GSD:architecture-start source:ARCHITECTURE.md -->
## Architecture

## Pattern Overview
- Stateful ReAct agent loop driven by LangGraph `StateGraph` with conditional routing
- Three-database hybrid retrieval: MySQL (relational), Neo4j (graph knowledge), Qdrant (vector semantics)
- RRF (Reciprocal Rank Fusion) merges vector and graph results before passing context to LLM
- SSE (Server-Sent Events) streaming with semantic event types decoupled from LangGraph internals
- All services use singleton pattern initialized at module load time
- Dual-graph design: Legacy `GraphState` graph (backward compat) + active `AgentState` ReAct graph
## Layers
- Purpose: Receive HTTP requests, enforce JWT auth, return StreamingResponse or JSON
- Location: `backend/app/routers/`
- Contains: FastAPI `APIRouter` modules — `auth.py`, `chat.py`, `drugs.py`, `graph.py`, `user.py`, `memory.py`
- Depends on: `deps.py` (auth), service singletons, agent graph, SSE event system
- Used by: Frontend fetch calls; no router calls another router
- Purpose: Translate LangGraph `astream_events` into typed SSE strings for the frontend
- Location: `backend/app/api/sse_events.py`
- Contains: `SSEEventType` enum, `sse_event()` serializer using `orjson`, `error_code()` mapper
- Depends on: Nothing (pure utility)
- Used by: `routers/chat.py` event generator loop
- Purpose: Orchestrate multi-step LLM reasoning with tool calls and safety guards
- Location: `backend/app/agent/`
- Contains:
- Depends on: `services/llm.py`, `services/graph_service.py`, `tools/`
- Used by: `routers/chat.py` (instantiates `build_react_agent_graph()` at module load)
- Purpose: Provide typed, validated tool functions that the ReAct agent can call
- Location: `backend/app/tools/`
- Contains:
- Depends on: `services/graph_service.py`, `services/hybrid_retrieval.py`, `models/user.py`
- Used by: `agent/nodes.py` agent_node; `agent/graph.py` via `ToolNode(ALL_TOOLS)`
- Purpose: Domain business logic; each service is a module-level singleton
- Location: `backend/app/services/`
- Contains:
- Depends on: `core/config.py` (settings), external databases
- Used by: Tools layer, routers directly (e.g., `graph.py` router calls `tcm_graph`)
- Purpose: Persistent structured storage via Tortoise ORM (async MySQL)
- Location: `backend/app/models/`
- Contains:
- Depends on: Nothing in app (pure ORM)
- Used by: Routers, tools (`user_tools.py`)
- Purpose: Application-wide config, security, and logging
- Location: `backend/app/core/`
- Contains:
- Depends on: Nothing else in app
- Used by: All other layers
- Purpose: Vue 3 SPA consuming the backend SSE stream and REST API
- Location: `frontend/src/`
- Contains: stores (Pinia), composables (SSE logic), views, components, api clients
- Depends on: Backend HTTP/SSE API
- Used by: End users in browser
## Data Flow
- Backend: `AgentState` TypedDict passed through LangGraph graph; mutable only via node return values
- Frontend: Pinia `chatStore` holds sessions, messages, `activeToolCalls`, `activeConflictWarnings`, `isStreaming`; `useSSEStream` composable drives mutations
## Key Abstractions
- Purpose: Carry all mutable state through the LangGraph ReAct loop
- Location: `backend/app/agent/state.py`
- Fields: `messages` (add_messages reducer), `iterations`, `max_iterations`, `tool_call_history`, `conflicts_checked`, `is_chat`, `entities`, `user_id`
- Purpose: Typed bridge between LangGraph internal events and frontend consumption
- Location: `backend/app/api/sse_events.py`
- Values: `agent_start`, `tool_call`, `tool_result`, `content`, `conflict_warning`, `done`, `error`
- Purpose: Ensure every tool returns a typed, serializable Pydantic model — no raw dicts
- Location: `backend/app/tools/responses.py`
- Models: `DrugDetailResponse`, `DrugsListResponse`, `ConflictCheckResponse`, `HybridSearchResponse`, `ConstitutionProfileResponse`
- Convention: All models include a `source` `Literal` field (`"graph"`, `"database"`, `"vector"/"graph"/"both"`)
- Purpose: Module-level instances shared across all requests; no per-request instantiation
- Pattern: `tcm_graph = TCMGraphService()`, `llm_service = LLMService()`, `hybrid_retrieval = HybridRetrievalService()`, `memory_service = MemoryService.get_instance()`
- Location: bottom of each `backend/app/services/*.py` file
## Entry Points
- Location: `backend/app/main.py`
- Triggers: `uvicorn app.main:app --reload --port 8000`
- Responsibilities: FastAPI app creation, CORS middleware, Tortoise ORM init in `lifespan`, router registration at `/api/*`
- Location: `backend/app/agent/graph.py::build_react_agent_graph()`
- Triggers: Called once at `routers/chat.py` module load (`react_agent = build_react_agent_graph()`)
- Responsibilities: Compile LangGraph `StateGraph` with all nodes and conditional edges
- Location: `frontend/src/main.ts` (implied), router: `frontend/src/router/`
- Triggers: Browser access, Vite dev server (`npm run dev`)
- Responsibilities: Vue app mount, Pinia store init, Vue Router with JWT route guards
## Error Handling
- LangGraph event loop: event-level `try/except` with `logger.warning` and `continue` — individual bad events do not abort the stream
- Stream-level `try/except`: catches any unhandled error, emits `SSEEventType.ERROR` SSE event
- `finally` block with `anyio.CancelScope(shield=True)`: guarantees MySQL save of final AI response even if client disconnects
- Tool layer: returns empty Pydantic model on "not found" rather than `None` (D-03 convention: `neo4j_id=-1`, empty lists)
- Service layer: `try/except` with `logger.error(...)` returns empty list/dict fallback
## Cross-Cutting Concerns
<!-- GSD:architecture-end -->

<!-- GSD:workflow-start source:GSD defaults -->
## GSD Workflow Enforcement

Before using Edit, Write, or other file-changing tools, start work through a GSD command so planning artifacts and execution context stay in sync.

Use these entry points:
- `/gsd:quick` for small fixes, doc updates, and ad-hoc tasks
- `/gsd:debug` for investigation and bug fixing
- `/gsd:execute-phase` for planned phase work

Do not make direct repo edits outside a GSD workflow unless the user explicitly asks to bypass it.
<!-- GSD:workflow-end -->

<!-- GSD:profile-start -->
## Developer Profile

> Profile not yet configured. Run `/gsd:profile-user` to generate your developer profile.
> This section is managed by `generate-claude-profile` -- do not edit manually.
<!-- GSD:profile-end -->
