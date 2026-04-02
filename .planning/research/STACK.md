# Stack Research

**Domain:** AI Agent system — ReAct pattern, persistent memory, hybrid retrieval, multi-model LLM — layered onto existing FastAPI + LangGraph + Neo4j TCM system
**Researched:** 2026-04-01
**Confidence:** MEDIUM (web access denied; findings based on training data through August 2025 + existing codebase inspection; version numbers verified against existing requirements.txt where possible)

---

## Context: What Already Exists

The existing system runs:
- FastAPI 0.128.0 + SQLAlchemy 2.0.48 + aiomysql + PyMySQL
- LangGraph 1.1.3 + langgraph-prebuilt 1.0.8 + LangChain 1.2.13
- langchain-openai 1.1.12 + openai 2.29.0
- Neo4j 5.15.0 (Docker) + neo4j driver 6.1.0
- Vue 3.5.24 + vue-router 4.6.4 + Vite (rolldown-vite 7.2.5)
- Python package management: requirements.txt + pip

This document only covers **what needs to be added or replaced**.

---

## Recommended Stack — New Additions

### 1. ReAct Agent (LangGraph Prebuilt)

| Technology | Version | Purpose | Why Recommended |
|------------|---------|---------|-----------------|
| `langgraph-prebuilt` | 1.0.8 (already installed) | `create_react_agent` replaces hand-rolled StateGraph | Zero extra installation; `create_react_agent` wraps the ReAct loop (tool call → observe → next action) natively; no custom routing logic needed for standard cases |
| `langchain-core` | 1.2.22 (already installed) | `@tool` decorator for Function Call tool definitions | Tools defined with `@tool` + docstring are auto-converted to JSON schema for LLM function calling |

**API pattern (HIGH confidence — verified against existing langgraph-prebuilt 1.0.8):**

```python
from langgraph.prebuilt import create_react_agent
from langchain_core.tools import tool

@tool
def search_drug(drug_name: str) -> str:
    """Search for a TCM drug by name in the knowledge graph."""
    ...

agent = create_react_agent(
    model=llm,
    tools=[search_drug, check_conflicts, query_constitution],
    # Optional: inject memory / system prompt
    state_modifier=lambda state: [SystemMessage(content=system_prompt)] + state["messages"],
)
```

**Migration from existing fixed pipeline:**
- The existing `StateGraph` with manual `triage_node → extract_entities → retrieve_from_neo4j` nodes becomes a set of `@tool` functions
- The triage/intent detection can either become a tool the agent optionally calls, or a pre-agent guard layer outside the ReAct loop
- Keep the ReAct agent for the "professional medical query" branch; retain fast-path for pure chat to avoid unnecessary tool calls

**Confidence: HIGH** — `create_react_agent` is stable in langgraph-prebuilt since 0.x; current version 1.0.8 is already in the project.

---

### 2. Mem0 — Persistent Memory

| Technology | Version | Purpose | Why Recommended |
|------------|---------|---------|-----------------|
| `mem0ai` | `>=0.1.0` (latest stable ~0.1.x as of Aug 2025) | Persistent user memory: constitution, preferences, allergies, past queries | Only production-grade persistent memory library with LangChain-native integration; supports vector + graph + SQLite backends |

**Self-hosted vs Cloud:**

| Mode | When to Use | Limitation |
|------|-------------|------------|
| **Self-hosted OSS** (`MemoryClient` with local config) | Development, privacy-sensitive medical data | Requires Qdrant (or other vector store) + optionally Neo4j for graph memory |
| **Cloud (api.mem0.ai)** | Quick prototyping, no infra management | Data leaves the system — problematic for medical/health data in China |

**Recommendation: Self-hosted OSS.** Medical user data (constitution, health history) must not be sent to external cloud APIs. Use local Qdrant for vector storage + existing Neo4j for graph memory layer.

**Integration pattern:**

```python
from mem0 import Memory

config = {
    "vector_store": {
        "provider": "qdrant",
        "config": {
            "collection_name": "tcm_user_memory",
            "host": "localhost",
            "port": 6333,
        },
    },
    "llm": {
        "provider": "openai",  # OpenAI-compatible, works with Qwen
        "config": {
            "api_key": os.getenv("DASHSCOPE_API_KEY"),
            "openai_base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
            "model": "qwen-plus",
        },
    },
    "embedder": {
        "provider": "openai",
        "config": {
            "api_key": os.getenv("DASHSCOPE_API_KEY"),
            "openai_base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
            "model": "text-embedding-v3",  # Qwen embedding model
        },
    },
}

memory = Memory.from_config(config)

# Add user memory
memory.add("User has Yang-deficiency constitution and prefers warming herbs", user_id=str(user_id))

# Search relevant memories before agent call
memories = memory.search("cold intolerance", user_id=str(user_id))
```

**LangGraph integration:** Inject retrieved memories as system prompt prefix before the ReAct agent run. Do NOT pass raw memory objects into the agent state — format them as a `SystemMessage` string.

**Confidence: MEDIUM** — Mem0 API shape was stable through August 2025; self-hosted config syntax verified against public docs patterns. Version numbers may have changed post-August 2025.

---

### 3. Vector Database — Qdrant (recommended over Milvus/Chroma)

| Technology | Version | Purpose | Why Recommended |
|------------|---------|---------|-----------------|
| **Qdrant** | `>=1.9.0` server; `qdrant-client>=1.9.0` Python client | Semantic search for TCM drug descriptions, symptoms, and Mem0 vector storage | Rust-based, single binary Docker deployment, native async Python client, best-in-class filtered vector search (needed for constitution-aware retrieval) |

**Why Qdrant over alternatives:**

| Option | Verdict | Reason |
|--------|---------|--------|
| **Qdrant** | RECOMMENDED | Single Docker container, async-native Python client, payload filtering (filter by user_constitution), Mem0's default self-hosted backend |
| Chroma | NOT recommended | Good for prototyping but lacks production-grade persistence guarantees; no built-in payload filtering; SQLite backend at scale is problematic |
| Milvus | Overkill | Requires etcd + MinIO + multiple containers; designed for 100M+ vector scale; operational complexity far exceeds this project's needs |
| Weaviate | Not recommended | Heavier footprint than Qdrant, schema-first design adds friction for flexible medical knowledge |
| pgvector | Consider only if avoiding extra services | Requires PostgreSQL; you're on MySQL, so switching DB or adding another DB just for vectors is wasteful |

**Docker deployment:**
```yaml
# Add to docker-compose.yml
qdrant:
  image: qdrant/qdrant:v1.9.0
  ports:
    - "6333:6333"
    - "6334:6334"
  volumes:
    - qdrant_data:/qdrant/storage
```

**Python client:**
```bash
uv add qdrant-client langchain-qdrant
```

**Hybrid retrieval pattern (vector + Neo4j):**
```python
# 1. Vector search for semantic similarity
vector_results = qdrant_client.search(
    collection_name="tcm_drugs",
    query_vector=embedding,
    query_filter=Filter(must=[FieldCondition(key="constitution", match=MatchValue(value=user_constitution))]),
    limit=10,
)

# 2. Graph search for structured relationships
cypher_results = neo4j_service.query_by_entities(extracted_entities)

# 3. Merge and rerank (simple union + deduplicate by drug_id)
combined = merge_results(vector_results, cypher_results)
```

**Confidence: MEDIUM-HIGH** — Qdrant architecture and API are well-established; Docker image names verified; Python client async support is a documented feature.

---

### 4. Embedding Model

| Technology | Version | Purpose | Why Recommended |
|------------|---------|---------|-----------------|
| `text-embedding-v3` (Qwen/DashScope) | via `langchain-community` DashScope embeddings or OpenAI-compat | Convert TCM text to vectors for Qdrant | Already using DashScope API; same key, no extra cost center; Chinese medical text optimized better than OpenAI `text-embedding-ada-002` |

**Alternative:** `BAAI/bge-large-zh-v1.5` self-hosted via `sentence-transformers` — zero API cost, runs locally, excellent Chinese embedding quality. Use if API cost is a concern.

```bash
uv add sentence-transformers  # for local embeddings
# OR
uv add langchain-community    # for DashScope embeddings
```

**Confidence: MEDIUM** — DashScope text-embedding-v3 existence and model name verified from training data; bge-large-zh-v1.5 is a well-known BAAI model.

---

### 5. Tortoise ORM (replacing SQLAlchemy)

| Technology | Version | Purpose | Why Recommended |
|------------|---------|---------|-----------------|
| `tortoise-orm` | `>=0.21.0` | Async ORM for MySQL replacing SQLAlchemy 2.0 | Django-inspired declarative model syntax; async-first design (no sync session pollution); simpler than SQLAlchemy for CRUD-heavy FastAPI apps |
| `aerich` | `>=0.7.2` | Database migration tool for Tortoise ORM | Same role as Alembic for SQLAlchemy; handles schema migrations with `aerich migrate` + `aerich upgrade` |
| `asyncmy` | `>=0.2.9` | Async MySQL driver for Tortoise ORM | Pure-async MySQL driver; Tortoise ORM's recommended MySQL backend (replaces aiomysql + PyMySQL) |

**FastAPI integration:**
```python
from tortoise.contrib.fastapi import register_tortoise

register_tortoise(
    app,
    db_url="mysql+asyncmy://root:root@127.0.0.1:3306/tcm_rag",
    modules={"models": ["app.models.user", "app.models.drug", "app.models.history"]},
    generate_schemas=False,  # Use aerich migrations in production
    add_exception_handlers=True,
)
```

**Migration from SQLAlchemy:**
- SQLAlchemy `Column` → Tortoise `fields.*` (e.g., `fields.CharField`, `fields.DatetimeField`)
- SQLAlchemy `async with session` → Tortoise model methods directly (`await User.create(...)`, `await User.filter(...)`)
- No more `AsyncSession` dependency injection — Tortoise uses a connection pool globally initialized at startup

**CAUTION on Tortoise ORM:** Tortoise ORM is less mature than SQLAlchemy 2.0. It has fewer complex query capabilities (e.g., window functions, complex joins are awkward). For this project's relatively simple CRUD models (User, Drug, History, Session), it is appropriate. If query complexity grows, SQLAlchemy 2.0 is the safer long-term choice.

```bash
uv add tortoise-orm aerich asyncmy
```

**Confidence: MEDIUM** — Tortoise ORM 0.21.x was the stable release line as of August 2025; aerich integration pattern is the standard approach per official docs; asyncmy is the documented replacement for aiomysql with Tortoise.

---

### 6. Multi-Model LLM Support

| Technology | Version | Purpose | Why Recommended |
|------------|---------|---------|-----------------|
| `langchain-openai` | 1.1.12 (already installed) | Qwen, DeepSeek, any OpenAI-compatible model | All three target models (Qwen, GLM, DeepSeek) expose OpenAI-compatible APIs; one client handles all via `base_url` switching |
| `langchain-community` | `>=0.3.0` | ZhipuAI (GLM) native client if OpenAI-compat is insufficient | GLM-4 has OpenAI-compat mode; only need native client if advanced features (embedding, vision) are required |

**Multi-model switching pattern:**

```python
from langchain_openai import ChatOpenAI
from typing import Literal

ModelProvider = Literal["qwen", "deepseek", "glm"]

_MODEL_CONFIGS: dict[ModelProvider, dict] = {
    "qwen": {
        "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "api_key_env": "DASHSCOPE_API_KEY",
        "default_model": "qwen-plus",
    },
    "deepseek": {
        "base_url": "https://api.deepseek.com/v1",
        "api_key_env": "DEEPSEEK_API_KEY",
        "default_model": "deepseek-chat",
    },
    "glm": {
        "base_url": "https://open.bigmodel.cn/api/paas/v4",
        "api_key_env": "ZHIPUAI_API_KEY",
        "default_model": "glm-4",
    },
}

def get_llm(provider: ModelProvider = "qwen", model: str | None = None) -> ChatOpenAI:
    cfg = _MODEL_CONFIGS[provider]
    return ChatOpenAI(
        api_key=os.environ[cfg["api_key_env"]],
        base_url=cfg["base_url"],
        model=model or cfg["default_model"],
        temperature=0,
    )
```

**No extra packages needed** — `langchain-openai` already handles all three via `base_url`.

**Confidence: HIGH** — DeepSeek and GLM-4 both expose OpenAI-compatible endpoints; this pattern is well-documented and confirmed in training data. Qwen already uses this approach in the existing codebase.

---

### 7. Package Management — uv + pyproject.toml

| Technology | Version | Purpose | Why Recommended |
|------------|---------|---------|-----------------|
| `uv` | latest (`pip install uv` or system install) | Fast Python package manager replacing pip | 10-100x faster than pip; resolves dependencies correctly; supports pyproject.toml natively |
| `pyproject.toml` | PEP 517/518 standard | Replaces `requirements.txt` | Single source of truth: dev/prod deps, ruff config, mypy config, pytest config in one file |

**Migration from requirements.txt:**
```bash
# Install uv
pip install uv

# Initialize pyproject.toml from existing requirements.txt
uv init --no-workspace
uv add $(cat requirements.txt | grep -v '^#' | grep -v '^$' | tr '\n' ' ')

# Install all deps
uv sync

# Add new dependency
uv add mem0ai qdrant-client tortoise-orm aerich asyncmy
```

**pyproject.toml structure for this project:**
```toml
[project]
name = "tcm-graphrag-backend"
version = "2.0.0"
requires-python = ">=3.10"
dependencies = [
    "fastapi>=0.128.0",
    "uvicorn[standard]>=0.40.0",
    "tortoise-orm>=0.21.0",
    "aerich>=0.7.2",
    "asyncmy>=0.2.9",
    "langchain>=1.2.13",
    "langgraph>=1.1.3",
    "langgraph-prebuilt>=1.0.8",
    "langchain-openai>=1.1.12",
    "neo4j>=6.1.0",
    "mem0ai>=0.1.0",
    "qdrant-client>=1.9.0",
    "langchain-qdrant>=0.2.0",
    "jieba>=0.42.1",
    "tenacity>=9.1.4",
    "orjson>=3.11.7",
    "pydantic-settings>=2.0.0",
    "python-jose[cryptography]>=3.3.0",
    "passlib[bcrypt]>=1.7.4",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0.0",
    "pytest-asyncio>=0.23.0",
    "ruff>=0.4.0",
    "mypy>=1.10.0",
]

[tool.ruff]
line-length = 88
target-version = "py310"

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B"]
```

**Confidence: HIGH** — uv is a well-established tool (Astral, same team as ruff); pyproject.toml migration path is standard Python packaging.

---

### 8. Frontend — Vue 3 + Pinia + UI Library

| Technology | Version | Purpose | Why Recommended |
|------------|---------|---------|-----------------|
| `pinia` | `>=2.1.0` | State management replacing in-component state | Official Vue 3 state manager; modular stores for user auth, chat, memory status; replaces ad-hoc prop drilling in current UI |
| `Element Plus` | `>=2.7.0` | Chinese-market UI component library | Best-documented Chinese-language UI lib; components for medical forms (date pickers, cascader for body part selection, descriptions for drug info), actively maintained by Element team |
| `@vueuse/core` | `>=10.0.0` | Vue 3 composable utilities | SSE stream handling (`useEventSource`), local storage for auth token, debounce for search inputs — prevents reinventing wheel |
| `vue-router` | 4.6.4 (already installed) | Client-side routing | Already in project; no change needed |

**Why Element Plus over alternatives:**

| Option | Verdict | Reason |
|--------|---------|--------|
| **Element Plus** | RECOMMENDED | Mature, stable, excellent Chinese documentation, medical/form-heavy use case fits perfectly |
| Ant Design Vue | Alternative | Also suitable for medical apps; slightly larger bundle; choose if team prefers Ant Design's design language |
| Naive UI | Too opinionated | Good DX but smaller ecosystem; fewer ready-made medical form components |
| shadcn-vue | Not yet | Radix-based headless components; excellent but requires more styling work for medical professional appearance |
| Vuetify 3 | Not recommended | Material Design aesthetic not appropriate for traditional Chinese medicine professional UI |

**Pinia store pattern:**
```typescript
// stores/chat.ts
import { defineStore } from 'pinia'

export const useChatStore = defineStore('chat', () => {
  const messages = ref<Message[]>([])
  const isStreaming = ref(false)
  const sessionId = ref<string>(generateSessionId())

  async function sendMessage(question: string) { ... }

  return { messages, isStreaming, sessionId, sendMessage }
})
```

**Installation:**
```bash
npm install pinia element-plus @vueuse/core
npm install -D @element-plus/icons-vue
```

**Confidence: MEDIUM-HIGH** — Pinia is the official Vue 3 state manager (documented by Vue team); Element Plus version 2.x is the stable release line for Vue 3; @vueuse/core is well-established.

---

## Supporting Libraries Summary

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| `langchain-qdrant` | `>=0.2.0` | LangChain retriever for Qdrant | Wrap Qdrant as a LangChain `VectorStore` for `as_retriever()` in hybrid RAG |
| `sentence-transformers` | `>=3.0.0` | Local Chinese text embeddings (BAAI/bge-large-zh) | When DashScope embedding API cost needs to be eliminated; offline operation |
| `pydantic-settings` | `>=2.0.0` | Load `.env` into typed config object | Already pattern-matched in existing codebase; upgrade from raw `os.getenv` |
| `python-jose[cryptography]` | `>=3.3.0` | JWT creation and validation | Likely already used; explicit dependency needed in pyproject.toml |
| `passlib[bcrypt]` | `>=1.7.4` | Password hashing | Likely already used; explicit dependency needed |
| `pytest-asyncio` | `>=0.23.0` | Async test support for pytest | Required for testing FastAPI endpoints and Tortoise ORM queries |
| `httpx` | 0.28.1 (already installed) | Async HTTP client + FastAPI test client | Already in project; `TestClient` for integration tests |

---

## Development Tools

| Tool | Purpose | Notes |
|------|---------|-------|
| `ruff` | Lint + format (replaces black + isort + flake8) | `ruff check` + `ruff format`; configure in `pyproject.toml` |
| `mypy` or `ty` | Static type checking | `ty` is Astral's new type checker (same team as uv/ruff); faster than mypy but less mature; use mypy for now |
| `aerich` | Tortoise ORM database migrations | `aerich init -t app.db.config.TORTOISE_ORM` then `aerich migrate` per schema change |
| `pytest` + `pytest-asyncio` | Testing framework | `pytest tests/ -v --asyncio-mode=auto` |

---

## What NOT to Use

| Avoid | Why | Use Instead |
|-------|-----|-------------|
| `SQLAlchemy` (after migration) | Two ORM systems in one codebase creates confusion; migration goal is to eliminate it | `tortoise-orm` |
| `aiomysql` / `PyMySQL` (after migration) | Replaced by `asyncmy` as Tortoise's MySQL driver | `asyncmy` |
| `Chroma` for vector storage | Lacks payload filtering; SQLite backend; not suitable for Mem0 production self-hosting | `qdrant` |
| `Milvus` | Multi-container deployment (etcd + MinIO) is excessive for this scale | `qdrant` |
| Mem0 Cloud (`api.mem0.ai`) | Medical health data should not be sent to external cloud; potential PIPL compliance issues in China | Self-hosted Mem0 + Qdrant |
| `requirements.txt` (after migration) | No dependency resolution; no separation of dev/prod deps; slow pip | `pyproject.toml` + `uv` |
| `print()` for logging | No structure, no filtering, no production log aggregation | `logging` module with `structlog` or standard `logging.getLogger` |
| Vuetify 3 | Material Design doesn't fit TCM professional medical aesthetic | Element Plus |

---

## Alternatives Considered

| Recommended | Alternative | When to Use Alternative |
|-------------|-------------|------------------------|
| Qdrant | pgvector | Only if strictly avoiding new services and switching to PostgreSQL was already planned |
| Qdrant | Weaviate | If you need built-in BM25 hybrid search without manual implementation |
| Element Plus | Ant Design Vue | If team has existing Ant Design experience or prefers Ant's design language |
| Tortoise ORM | SQLAlchemy 2.0 (keep current) | If query complexity grows or if Tortoise migration cost exceeds value — SQLAlchemy 2.0 async is excellent; the user specifically requested Tortoise ORM |
| `mem0ai` self-hosted | Custom Redis/vector memory | If Mem0 API stabilizes poorly post-0.1.x; can replace with custom `user_id → vector search` pattern using Qdrant directly |
| `sentence-transformers` (local) | DashScope text-embedding-v3 | For zero API cost and offline operation; slightly slower to start (model download) but free inference |

---

## Version Compatibility

| Package | Compatible With | Notes |
|---------|----------------|-------|
| `langgraph>=1.1.3` | `langchain-core>=1.2.x` | Already in project; no version conflict |
| `tortoise-orm>=0.21.0` | `asyncmy>=0.2.9` | asyncmy is the official async MySQL driver for Tortoise; do NOT use aiomysql with Tortoise |
| `mem0ai>=0.1.0` | `qdrant-client>=1.9.0` | Mem0 self-hosted mode uses Qdrant client internally; version must match |
| `langchain-qdrant>=0.2.0` | `qdrant-client>=1.9.0` | langchain-qdrant 0.2.x requires qdrant-client 1.9+ |
| `pinia>=2.1.0` | `vue>=3.3.0` | Pinia 2.x requires Vue 3.3+; current project has vue 3.5.24, no conflict |
| `element-plus>=2.7.0` | `vue>=3.2.0` | Element Plus 2.x targets Vue 3; current project has vue 3.5.24, no conflict |

---

## Installation

```bash
# Backend — migrate from requirements.txt to pyproject.toml
cd backend
pip install uv
uv init --no-workspace

# Add new dependencies
uv add mem0ai qdrant-client langchain-qdrant
uv add tortoise-orm aerich asyncmy
uv add pydantic-settings

# Add dev dependencies
uv add --dev pytest pytest-asyncio ruff mypy

# Initialize aerich for migrations
uv run aerich init -t app.db.config.TORTOISE_ORM
uv run aerich init-db

# Frontend — add Pinia + Element Plus
cd frontend
npm install pinia element-plus @vueuse/core
npm install -D @element-plus/icons-vue
```

---

## Stack Patterns by Scenario

**If vector search latency is critical (< 20ms p99):**
- Use Qdrant with HNSW index (default) and pre-filtered collections per constitution type
- Do not use on-the-fly filtering for high-traffic endpoints

**If Tortoise ORM migration is too risky for a milestone:**
- Keep SQLAlchemy for existing tables; add Tortoise only for new tables (memory_log, vector_index_metadata)
- This creates two ORM systems — acceptable as a transitional step, not a final state

**If Mem0 API changes break self-hosted setup:**
- Fall back to direct Qdrant + custom memory store: `user_id + timestamp` → vector → search by user_id filter
- Mem0 is a wrapper; the underlying primitives (Qdrant vector search) remain stable

**If DashScope embedding API is unavailable (rate limit or outage):**
- Switch to `BAAI/bge-large-zh-v1.5` via `sentence-transformers` — same vector dimension (1024), drop-in replacement for Qdrant collection

---

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| LangGraph ReAct (`create_react_agent`) | HIGH | In existing project at correct version; API shape well-known from LangGraph 0.x/1.x docs |
| Mem0 self-hosted config | MEDIUM | API stable through Aug 2025; exact config keys may have changed in later releases |
| Qdrant Docker + client | MEDIUM-HIGH | Qdrant architecture is stable; version 1.9.x documented feature set is established |
| Tortoise ORM + aerich | MEDIUM | Correct version range based on 2024-2025 release history; aerich CLI commands need verification against current docs |
| Multi-model via langchain-openai | HIGH | Already demonstrated in codebase; DeepSeek/GLM OpenAI-compat is well-established |
| uv + pyproject.toml | HIGH | uv is production-stable; pyproject.toml is the Python standard |
| Pinia + Element Plus | MEDIUM-HIGH | Both are stable, widely-used libraries; version ranges are conservative |

---

## Sources

- Existing codebase (`requirements.txt`, `package.json`, `agent/nodes.py`, `agent/graph.py`) — HIGH confidence for current versions
- Training data through August 2025 — MEDIUM confidence for ecosystem recommendations
- Version numbers flagged LOW if not derivable from codebase or highly stable published docs
- Web access denied during this research session — external verification not possible; flagged where version verification is critical

---

*Stack research for: TCM-GraphRAG-System v2 — ReAct Agent, Mem0, Hybrid Retrieval, Multi-model*
*Researched: 2026-04-01*
*Note: Verify Mem0, Qdrant, Tortoise ORM version numbers against PyPI before implementing, as training data cutoff is August 2025.*
