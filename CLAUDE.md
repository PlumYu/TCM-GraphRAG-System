# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

**本草·循证 (TCM-GraphRAG-System)** — 基于 GraphRAG 的中医药可解释性智能诊疗系统。通过双数据库架构（MySQL + Neo4j 知识图谱）消除 LLM 幻觉，提供有依据的中药推荐，并内置"十八反/十九畏"配伍禁忌检测。

## 常用命令

### 启动服务

```bash
# 启动 Neo4j（项目根目录）
docker-compose up -d

# 启动后端（backend 目录下）
cd backend
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000

# 启动前端（frontend 目录下）
cd frontend
npm install
npm run dev          # 开发服务器 http://localhost:5173
npm run build        # 生产构建
```

### 数据库初始化（首次或数据重建时执行）

```bash
cd backend
python scripts/init_db_data.py       # 中药说明书数据 -> MySQL + Neo4j
python scripts/import_risk_data.py   # 配伍禁忌规则 -> Neo4j + MySQL
python sync_mysql_to_neo4j.py        # MySQL 数据同步到 Neo4j
```

### 测试 & 调试

- 项目当前无测试框架，手动测试通过 FastAPI Swagger UI：`http://localhost:8000/docs`
- Neo4j 浏览器：`http://localhost:7474`（neo4j / tcm_password_123）

## 核心架构

### 双数据库 + LangGraph Agent 流水线

```
用户提问 -> POST /api/chat/stream (SSE)
         -> LangGraph StateGraph 工作流：
            1. triage_node    — 意图分流（闲聊 / 模糊追问 / 专业问药）
            2. extract_entities — LLM 结构化输出提取中医实体
            3. retrieve_from_neo4j — Cypher 模糊匹配查询知识图谱
         -> 风控雷达：detect_conflicts_in_text() 检测配伍禁忌
         -> Qwen LLM 流式生成回答（严格基于图谱检索结果，防幻觉 Prompt）
         -> SSE 逐字推送前端
```

- **MySQL**（SQLAlchemy 2.0 Async + aiomysql）：用户、中药字典、聊天历史、风控规则
- **Neo4j**（Docker 容器，5.15.0）：Drug/Ingredient/Symptom 节点，CONTAINS/TREATS/CONFLICTS_WITH 关系
- **LLM**：阿里云通义千问 Qwen，通过 `langchain-openai` 的 OpenAI 兼容接口调用

### 前端架构

Vue 3 + Vite（rolldown-vite），使用原生 Fetch API 解析 SSE 流。Vite 开发服务器将 `/api` 代理到后端 `http://127.0.0.1:8000`。

### 关键设计决策

- **GraphState**（`agent/state.py`）：TypedDict 在工作流节点间传递状态，字段包括 `question`、`entities`、`graph_context`、`is_chat`、`needs_clarification`
- **三分支路由**（`agent/graph.py`）：triage 结果决定走闲聊陪聊、追问澄清、还是完整的图谱检索+回答流程
- **风控注入**：检测到 CONFLICTS_WITH 关系时，系统级红色警告强制注入 LLM system prompt
- **防幻觉 Prompt**：LLM 只允许基于图谱检索结果回答，禁止使用预训练知识补全
- **AI 人设**："小元"，16 岁中医世家小师妹，结合用户体质（constitutions JSON 字段）个性化回答

## 环境配置

后端需要 `backend/.env` 文件：

```env
DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=root
DB_PASSWORD=root
DB_NAME=tcm_rag
SECRET_KEY=<JWT 密钥>
DASHSCOPE_API_KEY=sk-<通义千问 API Key>
```

Neo4j 连接硬编码在 `agent/nodes.py` 和 `services/graph_service.py` 中（默认 `neo4j://localhost:7687`，密码 `tcm_password_123`）。

## 注意事项

- `graph_service.py` 中的 Neo4j 连接参数是硬编码的，与 `nodes.py` 中独立维护了另一份连接——修改时两处都要改
- 后端依赖管理用 `requirements.txt`，无 pyproject.toml
- FastAPI 启动时通过 lifespan 自动执行 `Base.metadata.create_all` 建表
- 前端无状态管理库（无 Pinia/Vuex），状态在组件内管理

<!-- GSD:project-start source:PROJECT.md -->
## Project

**TCM-GraphRAG-System v2**

基于 GraphRAG 的中医药可解释性智能诊疗系统的全面架构重构。将现有的固定 LangGraph 流水线升级为 ReAct Agent 架构，集成 Mem0 持久化记忆、向量+图谱混合检索、Function Call 工具调用和多模型支持，前后端全面重做，目标是做成一个完整的对外产品。

**Core Value:** 用户能通过自然对话获得有知识图谱依据的中医药建议，AI 能记住用户体质和历史偏好，自主调用工具（查药、查禁忌、查体质），给出可解释、可溯源的回答。

### Constraints

- **包管理**: uv + pyproject.toml — 用户习惯
- **后端框架**: FastAPI + LangChain + LangGraph — 保持不变
- **前端框架**: Vue 3 — 保持不变
- **记忆系统**: Mem0 — 已确定
- **ORM**: Tortoise ORM — 替换 SQLAlchemy
- **LLM API**: 通义千问为主，需支持多模型切换
- **数据库**: MySQL + Neo4j 保留，新增向量库
<!-- GSD:project-end -->

<!-- GSD:stack-start source:codebase/STACK.md -->
## Technology Stack

## Languages
- Python 3.10+ - Backend services, data processing, LLM integration
- JavaScript/TypeScript - Frontend UI and client logic
- Cypher - Neo4j graph queries
- SQL - MySQL relational queries
## Runtime
- Python 3.10+ (backend)
- Node.js 16+ (frontend)
- Docker (Neo4j containerization)
- pip (Python) - Lockfile: `requirements.txt`
- npm (Node.js) - Lockfile: `package-lock.json`
## Frameworks
- FastAPI 0.128.0 - High-performance async web framework for backend API
- Vue 3 5.5.24 - Progressive frontend framework
- Vite (rolldown-vite 7.2.5) - Frontend build tool and dev server
- LangChain 1.2.13 - LLM orchestration framework
- LangGraph 1.1.3 - Agentic workflow framework
- LangGraph Prebuilt 1.0.8 - Pre-built agent components
- LangGraph SDK 0.3.12 - SDK for LangGraph operations
- Typer 0.20.0 - CLI framework for scripts
## Key Dependencies
- openai 2.29.0 - OpenAI API client (compatibility layer)
- dashscope - Alibaba Qwen LLM API client (primary LLM provider)
- langsmith 0.7.22 - LangChain observability and debugging
- SQLAlchemy 2.0.48 - Async ORM for MySQL
- aiomysql 0.3.2 - Async MySQL driver
- PyMySQL 1.1.2 - MySQL connector
- neo4j 6.1.0 - Neo4j graph database driver
- pandas 3.0.1 - Data manipulation and analysis
- numpy 2.4.3 - Numerical computing
- scikit-learn 1.8.0 - Machine learning utilities
- scipy 1.17.1 - Scientific computing
- jieba 0.42.1 - Chinese text tokenization
- regex 2026.2.28 - Advanced regex patterns
- python-docx 1.2.0 - Word document parsing
- lxml 6.0.2 - XML/HTML parsing
- axios 1.13.5 - HTTP client for API calls
- echarts 6.0.0 - Data visualization library
- markdown-it 14.1.1 - Markdown parser
- highlight.js 11.11.1 - Syntax highlighting
- github-markdown-css 5.9.0 - GitHub markdown styling
- vue-router 4.6.4 - Vue routing
- httpx 0.28.1 - Async HTTP client
- requests-toolbelt 1.0.0 - HTTP utilities
- tenacity 9.1.4 - Retry logic
- tiktoken 0.12.0 - Token counting for LLMs
- orjson 3.11.7 - Fast JSON serialization
- ormsgpack 1.12.2 - MessagePack serialization
- python-dateutil 2.9.0.post0 - Date utilities
- pytz 2026.1.post1 - Timezone handling
- PyYAML 6.0.3 - YAML parsing
## Configuration
- `.env` file in `backend/` directory
- Required variables: `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`, `SECRET_KEY`, `DASHSCOPE_API_KEY`
- Configuration loaded via Pydantic `BaseSettings` in `app/core/config.py`
- `vite.config.js` - Frontend build configuration
- `docker-compose.yml` - Neo4j container orchestration
## Platform Requirements
- Docker (for Neo4j 5.15.0)
- MySQL 5.7+ (local or remote)
- Python 3.10+
- Node.js 16+
- Docker Compose for Neo4j deployment
- MySQL database server
- Python ASGI server (uvicorn)
- Node.js for frontend build artifacts
<!-- GSD:stack-end -->

<!-- GSD:conventions-start source:CONVENTIONS.md -->
## Conventions

## Naming Patterns
- Python modules: `snake_case` (e.g., `llm.py`, `graph_service.py`)
- Router files: `snake_case` (e.g., `auth.py`, `chat.py`)
- Model files: `snake_case` (e.g., `user.py`, `drug.py`)
- JavaScript files: `camelCase` (e.g., `chat.js`, `user.js`)
- Python: `snake_case` (e.g., `call_qwen_multi_turn`, `extract_entities`, `retrieve_from_neo4j`)
- JavaScript: `camelCase` (e.g., `eventGenerator`)
- Python: `snake_case` (e.g., `user_msg`, `graph_context`, `past_messages`)
- Python constants: `UPPER_SNAKE_CASE` (e.g., `STOP_WORDS`, `NEO4J_URI`)
- Python: `PascalCase` (e.g., `User`, `ChatHistory`, `TriageDecision`, `TCMEntities`)
- Pydantic models: `PascalCase` (e.g., `UserCreate`, `UserLogin`, `Token`)
## Code Style
- No explicit formatter configured (black/ruff not detected)
- Indentation: 4 spaces (Python standard)
- Line length: No strict limit observed, but generally kept reasonable
- No linting configuration detected (.eslintrc, .prettierrc absent)
- Code follows PEP 8 conventions informally
- Relative imports from `app` package root (e.g., `from app.db.session import get_db`)
- No explicit path alias configuration detected
## Error Handling
- FastAPI `HTTPException` for API errors with status codes and detail messages
- Try-except blocks with specific error messages (e.g., in `llm.py`)
- Graceful degradation: return error strings instead of raising (e.g., `"❌ AI 调用失败: {response.code}"`)
- Exception handling in streaming contexts uses `anyio.CancelScope(shield=True)` for cleanup
## Logging
- Debug output with emoji prefixes (e.g., `print(f"🔍 原始分词: {cut_words}")`)
- Status messages with emoji indicators (e.g., `"🌱 系统启动"`, `"✅ 表结构校验完成"`)
- Agent node logging: `print(f"--- [Agent Node] {node_name} --- {message}")`
## Comments
- Inline comments explain non-obvious logic (e.g., `# 👈 核心改动：逐个提取实体进行模糊包含匹配`)
- Section headers with emoji and dashes (e.g., `# ==========================================`)
- Chinese comments for business logic and domain-specific explanations
- Not detected in codebase
- Python docstrings used minimally (e.g., in `llm.py` functions)
## Function Design
- Explicit parameter types with type hints (e.g., `question: str`, `db: AsyncSession`)
- Dependency injection via FastAPI `Depends()` for database and authentication
- Pydantic models for request validation
- Explicit return type hints (e.g., `-> dict`, `-> str`)
- Functions return dictionaries for state updates in LangGraph nodes
- Streaming functions use generators with `yield`
## Module Design
- Router modules export `router` object (e.g., `router = APIRouter()`)
- Service modules export functions and class instances (e.g., `tcm_graph`, `tcm_agent`)
- Configuration modules export singleton instances (e.g., `settings = Settings()`)
- Not used; imports are direct from specific modules
## Type Annotations
- SQLAlchemy `Mapped` type hints for ORM models (e.g., `id: Mapped[int]`)
- Pydantic `BaseModel` for request/response schemas
- Optional types: `Optional[str]`, `str | None` (Python 3.10+ union syntax not observed)
- List types: `List[str]` from `typing`
## Async/Await Patterns
- FastAPI route handlers are async (e.g., `async def register(...)`)
- Database operations use `await` with `AsyncSession`
- LLM calls wrapped in `asyncio.to_thread()` for sync-to-async bridging
## Configuration Management
- Loaded via Pydantic `BaseSettings` in `backend/app/core/config.py`
- `.env` file support with `env_file=".env"`
- Optional fields with defaults (e.g., `DASHSCOPE_API_KEY: Optional[str] = None`)
<!-- GSD:conventions-end -->

<!-- GSD:architecture-start source:ARCHITECTURE.md -->
## Architecture

## Pattern Overview
- Multi-stage intent routing (triage → entity extraction → graph retrieval)
- Streaming chat interface with real-time status updates
- Dual database backend: MySQL (relational) + Neo4j (knowledge graph)
- Structured LLM output using Pydantic models
- User profile-aware personalization (gender, TCM constitution)
## Layers
- Purpose: HTTP endpoints for client communication
- Location: `backend/app/routers/` (auth.py, chat.py, drugs.py, graph.py, user.py)
- Contains: FastAPI route handlers, request/response schemas
- Depends on: Services, database session, authentication
- Used by: Frontend clients
- Purpose: LangGraph workflow orchestration and intent routing
- Location: `backend/app/agent/` (graph.py, nodes.py, state.py)
- Contains: State machine definition, conditional routing logic, node implementations
- Depends on: LLM (Qwen), Neo4j driver, structured output models
- Used by: Chat router for intelligent request processing
- Purpose: Business logic and external integrations
- Location: `backend/app/services/` (graph_service.py, llm.py)
- Contains: Neo4j queries, LLM calls, conflict detection
- Depends on: Neo4j driver, LangChain, external APIs
- Used by: Routers and agent nodes
- Purpose: Database connectivity and session management
- Location: `backend/app/db/` (session.py, base.py)
- Contains: SQLAlchemy async engine, session factory
- Depends on: SQLAlchemy, database drivers
- Used by: All data-dependent services and routers
- Purpose: Data structure definitions
- Location: `backend/app/models/` (user.py, drug.py, history.py)
- Contains: SQLAlchemy ORM models with mixins
- Depends on: SQLAlchemy, base classes
- Used by: Data access layer, routers
## Data Flow
- GraphState (TypedDict) maintains workflow state across nodes
- Fields: question, entities, graph_context, needs_clarification, is_chat, clarify_msg, answer
- State flows through conditional edges based on routing decisions
## Key Abstractions
- Purpose: Unified state container for LangGraph workflow
- Examples: `backend/app/agent/state.py`
- Pattern: TypedDict with optional fields for each processing stage
- Purpose: Structured LLM outputs with validation
- Examples: `backend/app/agent/nodes.py` (lines 38-55)
- Pattern: Pydantic BaseModel with Field descriptions for LLM instruction
- Purpose: Encapsulates Neo4j operations
- Examples: `backend/app/services/graph_service.py`
- Pattern: Singleton instance with methods for symptom lookup, drug details, conflict detection
- Purpose: Persistent conversation storage with session isolation
- Examples: `backend/app/models/history.py`
- Pattern: SQLAlchemy ORM with user_id + session_id composite key
## Entry Points
- Location: `backend/app/main.py`
- Triggers: Server startup (uvicorn)
- Responsibilities: Initialize database tables, register routers, manage lifespan
- Location: `backend/app/routers/chat.py` (line 32)
- Triggers: POST /api/chat/stream
- Responsibilities: Orchestrate agent, stream responses, persist history
- Location: `backend/app/agent/graph.py` (line 30)
- Triggers: Called from chat router via `tcm_agent.invoke()`
- Responsibilities: Execute multi-stage workflow with conditional routing
## Error Handling
- Neo4j query failures return empty lists/dicts with error logging
- LLM call failures propagate as exceptions (no silent fallback)
- Stream interruption handled via `request.is_disconnected()` check
- Database errors caught in finally block with shield context manager
## Cross-Cutting Concerns
- Pydantic schemas for request/response
- Structured LLM output validation via `with_structured_output()`
- Email validation via EmailStr
- JWT token-based via `get_current_user` dependency
- Token creation in auth router, verification in deps.py
- User gender and TCM constitution injected into system prompt
- Constitution-aware drug recommendations and warnings
- Session-based conversation history for context continuity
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
