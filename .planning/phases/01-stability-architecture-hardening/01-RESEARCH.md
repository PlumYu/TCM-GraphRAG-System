# Phase 1: Stability & Architecture Hardening - Research

**Researched:** 2026-04-04
**Domain:** FastAPI service DI, Redis caching, retry logic, RRF bug fix, source citations
**Confidence:** HIGH

## Summary

Phase 1 addresses five distinct work areas: (1) fixing the RRF neo4j_id=-1 bug that silently drops all graph results from hybrid retrieval, (2) refactoring module-level singletons to FastAPI lifespan-managed dependency injection, (3) adding Redis exact-match caching for retrieval results, (4) adding retry logic with exponential backoff to all external service calls, and (5) extending tool responses with structured source citations. A sixth cleanup task removes legacy dead code (`build_tcm_graph` and related nodes).

All five areas are well-understood with standard, battle-tested solutions. The RRF fix is a surgical code change. DI refactoring follows FastAPI's built-in `lifespan` + `app.state` + `Depends()` pattern. Caching uses `redis.asyncio` with cache-aside. Retry uses `tenacity` decorators. Citation extends existing Pydantic response models.

**Primary recommendation:** Execute in dependency order: RRF bug fix first (unblocks testing), then DI refactoring (unblocks everything else), then retry logic + caching + citations in parallel since they are independent.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** Refactor all singleton services (LLMService, TCMGraphService, VectorService, HybridRetrievalService, MemoryService) to lifespan-managed instances via FastAPI `lifespan` + `app.state`, injected through `Depends()`. No external DI library.
- **D-02:** Remove legacy `build_tcm_graph()`, `tcm_agent`, `extract_entities`, `retrieve_from_neo4j` dead code entirely. Do not deprecate -- delete.
- **D-03:** Ensure VectorService is a single shared instance globally -- eliminate the duplicate instantiation in `hybrid_retrieval.py` that loads the 1.2GB BGE model twice.
- **D-04:** Use Redis for exact-match query caching only. No semantic cache -- medical domain risk of returning wrong advice on near-miss matches.
- **D-05:** Cache the retrieval results layer only (after RRF fusion), not LLM-generated responses. Each unique query string maps to cached retrieval context.
- **D-06:** Cache TTL of 1 hour. Active invalidation on knowledge base updates (CRUD operations, document uploads in future phases).
- **D-07:** Source citations displayed as a structured collapsible card/block after the main answer text -- not inline, not footnotes. Separate from the answer prose.
- **D-08:** Each citation includes: knowledge base name (e.g., "知识图谱", "向量库"), entry/document name, and relevance score.
- **D-09:** Tool response models must be extended to carry specific source identifiers (drug name, graph node label, collection name) instead of just the generic `source: Literal["graph"/"vector"/"both"]`.
- **D-10:** All external service calls (LLM API, Neo4j, Qdrant, Mem0) get retry logic with tenacity library.
- **D-11:** Retry policy: max 3 attempts, exponential backoff (0.5s, 1s, 2s), with WARNING-level structured log on each retry.
- **D-12:** After all retries exhausted, surface a user-friendly error message ("服务暂时不可用，请稍后重试") with a retry button in the frontend. No more silent empty results.
- **D-13:** Fix the `done` event bug: ensure SSE `done` event is sent even on exception paths (move from `else` to `finally` block with proper guard).

### Claude's Discretion
- Exact Redis data structure for cache keys and values
- tenacity decorator configuration details (which exceptions to retry on)
- Citation card component styling and animation
- Whether to add health probe for LLM API key on startup
- Handling of `session_id = "default"` edge case

### Deferred Ideas (OUT OF SCOPE)
None -- discussion stayed within phase scope.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| STAB-01 | Agent 回答中显示具体来源引用（药典条目、知识图谱节点、上传文档段落） | D-07/D-08/D-09: Extend tool response models with source identifiers, add `sources` SSE event, frontend renders citation card |
| STAB-02 | LLM 调用和数据库操作支持指数退避重试，失败时记录结构化错误日志 | D-10/D-11/D-12: tenacity decorators on service methods, WARNING-level structured logs, user-facing error message |
| STAB-04 | 相同查询命中 Redis 缓存时响应延迟降低 90%，知识库更新时自动失效 | D-04/D-05/D-06: redis.asyncio cache-aside on HybridRetrievalService, 1h TTL, collection-scoped invalidation |
| STAB-06 | 修复 RRF neo4j_id=-1 bug，确保图谱检索结果不被丢弃 | Extend Cypher queries with `id(d) AS neo4j_id`, propagate through graph_service -> tools -> rrf |
| STAB-07 | 单例服务重构为 lifespan 管理的依赖注入，支持测试隔离 | D-01/D-02/D-03: FastAPI lifespan + app.state + Depends() pattern, remove legacy graph code |
</phase_requirements>

## Project Constraints (from CLAUDE.md)

These directives from CLAUDE.md apply to all Phase 1 work:

- **Strict types:** All function return values, variables, collections must have type annotations. No `Any`, no bare dicts.
- **Pydantic models for data structures**, not raw dicts.
- **ruff format + ruff check** before commit. Line length 88.
- **Structured logging** with `extra={}` dict, no string interpolation in log messages.
- **asyncio** for async code, no sync blocking.
- **pathlib.Path** for file paths.
- **pytest** for tests in `tests/` directory, naming `test_<module>.py`.
- **No silent error swallowing**: `except: pass` is forbidden.
- **pyproject.toml** for dependency management via `uv`.
- **Minimal diff**: only modify code relevant to the task.

## Standard Stack

### Core (New Dependencies for Phase 1)

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| tenacity | 9.1.4 | Retry with exponential backoff | De facto Python retry library. Native async support. Used by LangChain itself internally. |
| redis | 7.4.0 | Async Redis client for caching | `redis.asyncio` is the official async Redis client (merged from deprecated `aioredis`). |

### Supporting (Already Installed)

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| orjson | (installed) | Fast JSON serialization for cache values | Already used by `sse_events.py`. Use for Redis value serialization. |
| pydantic | >= 2.0.0 | Response model extensions | Already used. Extend existing tool response models. |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| tenacity | backoff (library) | tenacity has broader adoption, more flexible retry predicates, native async. backoff is simpler but less configurable. |
| tenacity | Custom retry decorator | Reinventing tested logic. tenacity handles edge cases (jitter, async sleep, callback hooks). |
| redis (Python) | memcached | Redis supports richer data structures, pattern-based key deletion for invalidation. Also serves as future arq broker (Phase 3). |

**Installation:**
```bash
cd backend
uv add "tenacity>=9.0.0" "redis>=5.0.0"
```

**Version verification:** Both versions confirmed via `pip index versions` on 2026-04-04.

## Architecture Patterns

### Recommended Project Structure Changes

```
backend/app/
├── main.py                 # MODIFY: Extend lifespan for service DI + Redis
├── deps.py                 # MODIFY: Add service DI helper functions
├── core/
│   └── config.py           # MODIFY: Add REDIS_URL setting
├── services/
│   ├── cache_service.py    # NEW: Redis exact-match cache
│   ├── graph_service.py    # MODIFY: Return neo4j_id from Cypher, add retry
│   ├── hybrid_retrieval.py # MODIFY: Remove self.vector_service, use DI, add cache
│   ├── llm.py              # MODIFY: Add retry to LLM calls
│   ├── memory_service.py   # MODIFY: Add retry to Mem0 calls
│   └── vector_service.py   # MODIFY: Add retry to Qdrant calls
├── agent/
│   ├── graph.py            # MODIFY: Remove build_tcm_graph, remove legacy imports
│   ├── nodes.py            # MODIFY: Remove extract_entities/retrieve_from_neo4j, use DI for services
│   └── state.py            # UNCHANGED
├── tools/
│   └── responses.py        # MODIFY: Extend source fields with specific identifiers
├── api/
│   ├── sse_events.py       # MODIFY: Add SOURCES event type
│   └── sse_models.py       # MODIFY: Add SourceCitation model
└── routers/
    └── chat.py             # MODIFY: Fix done event bug, emit sources event
```

### Pattern 1: FastAPI Lifespan DI

**What:** Initialize all services in `lifespan()`, store on `app.state`, inject via `Depends()`.
**When to use:** Every service that currently exists as a module-level singleton.

```python
# main.py
from contextlib import asynccontextmanager
from fastapi import FastAPI
import redis.asyncio as aioredis

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Initialize services
    app.state.vector_service = VectorService()
    app.state.graph_service = TCMGraphService()
    app.state.llm_service = LLMService()
    app.state.hybrid_retrieval = HybridRetrievalService(
        vector_service=app.state.vector_service,
        graph_service=app.state.graph_service,
    )
    app.state.memory_service = MemoryService()
    app.state.redis = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
    app.state.cache_service = CacheService(app.state.redis)

    # ... Tortoise ORM init ...
    yield

    # Shutdown: Close connections
    app.state.graph_service.close()
    app.state.vector_service.close()
    await app.state.redis.close()
    await Tortoise.close_connections()

# deps.py
from fastapi import Request

def get_graph_service(request: Request) -> TCMGraphService:
    return request.app.state.graph_service

def get_vector_service(request: Request) -> VectorService:
    return request.app.state.vector_service

def get_hybrid_retrieval(request: Request) -> HybridRetrievalService:
    return request.app.state.hybrid_retrieval

def get_cache_service(request: Request) -> CacheService:
    return request.app.state.cache_service
```

**Test isolation:**
```python
# tests/conftest.py
from unittest.mock import AsyncMock, MagicMock

@fixture
def app_with_mocks():
    app.state.graph_service = MagicMock(spec=TCMGraphService)
    app.state.vector_service = MagicMock(spec=VectorService)
    # No real DB connections, no GPU model loading
    return app
```

### Pattern 2: Tenacity Retry Decorator

**What:** Apply `@retry` to all external service call methods.
**When to use:** Any method that makes network I/O to LLM API, Neo4j, Qdrant, or Mem0.

```python
import logging
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
    before_sleep_log,
)

logger = logging.getLogger(__name__)

# Neo4j retry: retry on connection errors, not on bad queries
@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=0.5, min=0.5, max=2),
    retry=retry_if_exception_type((ConnectionError, OSError)),
    before_sleep=before_sleep_log(logger, logging.WARNING),
    reraise=True,
)
def find_drugs_by_symptom(self, symptom_name: str) -> list[str]:
    # existing implementation
    ...
```

**Exception types per service:**
| Service | Retry On | Do NOT Retry |
|---------|----------|--------------|
| Neo4j (`graph_service.py`) | `ServiceUnavailable`, `SessionExpired`, `ConnectionError`, `OSError` | `ClientError` (bad Cypher), `AuthError` |
| Qdrant (`vector_service.py`) | `UnexpectedResponse`, `ConnectionError`, `TimeoutError` | `InvalidArgumentException` (bad query params) |
| LLM API (`llm.py`) | `httpx.TimeoutException`, `httpx.HTTPStatusError` (429, 5xx) | 400/401/403 (non-transient) |
| Mem0 (`memory_service.py`) | `ConnectionError`, `TimeoutError` | `ValueError` (bad input) |

### Pattern 3: Cache-Aside with Redis

**What:** Check Redis before expensive retrieval. Write to Redis after computation. Invalidate by collection.
**When to use:** `HybridRetrievalService.hybrid_retrieve()` calls.

```python
import hashlib
import orjson
import redis.asyncio as aioredis

class CacheService:
    def __init__(self, redis_client: aioredis.Redis) -> None:
        self._redis = redis_client

    def _cache_key(self, query: str, collection: str) -> str:
        normalized = query.strip().lower()
        query_hash = hashlib.sha256(normalized.encode()).hexdigest()[:16]
        return f"tcm:retrieval:{collection}:{query_hash}"

    async def get(self, query: str, collection: str) -> dict | None:
        key = self._cache_key(query, collection)
        raw = await self._redis.get(key)
        if raw is None:
            return None
        return orjson.loads(raw)

    async def set(self, query: str, collection: str, data: dict, ttl: int = 3600) -> None:
        key = self._cache_key(query, collection)
        await self._redis.set(key, orjson.dumps(data), ex=ttl)

    async def invalidate_collection(self, collection: str) -> int:
        pattern = f"tcm:retrieval:{collection}:*"
        count = 0
        async for key in self._redis.scan_iter(match=pattern, count=100):
            await self._redis.delete(key)
            count += 1
        return count
```

**Redis key design:**
- Pattern: `tcm:retrieval:{collection}:{sha256_hash[:16]}`
- Example: `tcm:retrieval:tcm_drugs:a1b2c3d4e5f67890`
- Value: orjson-serialized `HybridSearchResponse.model_dump()`
- TTL: 3600 seconds (1 hour, per D-06)

### Pattern 4: Source Citation Extension

**What:** Extend tool response models to carry specific source identifiers.
**When to use:** All tool responses that return knowledge-base data.

Current state: `source: Literal["graph"] = "graph"` -- a static label.

Target state:
```python
class SourceCitation(BaseModel):
    """Single source citation for traceability."""
    source_type: Literal["graph", "vector", "database"]
    source_name: str  # e.g., "知识图谱", "向量库(tcm_drugs)"
    entry_name: str   # e.g., "人参", "黄芪"
    neo4j_id: int | None = None  # Graph node ID for graph sources
    collection_name: str | None = None  # Qdrant collection for vector sources
    relevance_score: float | None = None  # Score if available

class DrugDetailResponse(BaseModel):
    neo4j_id: int = Field(default=-1)
    name: str
    ingredients: list[str] = Field(default_factory=list)
    symptoms: list[str] = Field(default_factory=list)
    source: Literal["graph"] = "graph"
    # NEW: Specific source identifiers
    citations: list[SourceCitation] = Field(default_factory=list)
```

### Anti-Patterns to Avoid

- **Caching LLM responses (D-05 locked):** Medical advice must be regenerated each time based on fresh context. Cache only retrieval results.
- **Semantic/fuzzy cache matching (D-04 locked):** "headache treatment" and "migraine treatment" are close in embedding space but have different herb recommendations. Exact-match only.
- **Global `except Exception` in retry:** Only retry transient errors. Retrying a bad Cypher query 3 times wastes time and logs confusing warnings.
- **Breaking import-time compatibility during DI refactor:** The refactor must be incremental. Remove module-level singletons only after all consumers are updated to use DI.
- **Placing retry decorators on sync methods bridged via asyncio.to_thread:** The retry must wrap the outermost async boundary, not the inner sync function, to ensure backoff sleeps are async-safe.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Retry with backoff | Custom sleep/loop retry | `tenacity` 9.x | Handles jitter, async sleep, logging hooks, conditional retry. Production-tested in thousands of projects. |
| Redis client | Raw socket connection | `redis.asyncio` (redis-py 7.x) | Connection pooling, pipeline support, proper async. `aioredis` is deprecated/merged. |
| JSON serialization for cache | `json.dumps` | `orjson.dumps` | 3-10x faster than stdlib json. Already used in `sse_events.py`. |
| Cache key hashing | Custom hash function | `hashlib.sha256` | Standard, collision-resistant. 16 hex chars (64 bits) is sufficient for ~10K unique queries. |
| SSE event formatting | Manual string building | Existing `sse_event()` function | Already handles orjson serialization and SSE format. |

## Common Pitfalls

### Pitfall 1: DI Refactor Breaks Import Chain

**What goes wrong:** Removing `tcm_graph = TCMGraphService()` from `graph_service.py` breaks every file that does `from app.services.graph_service import tcm_graph` -- including `drug_tools.py`, `retrieval_tools.py`, `nodes.py`, `hybrid_retrieval.py`, and `chat.py`.
**Why it happens:** Module-level singletons are imported by name in 8+ files. A rename/removal cascades through the entire import chain.
**How to avoid:** Refactor incrementally:
1. First add lifespan initialization AND keep the module-level singleton as a fallback.
2. Then update all consumers one by one to accept injected services.
3. Only after ALL consumers are updated, remove the module-level singleton.
4. Run tests after each consumer is updated.
**Warning signs:** `ImportError` or `AttributeError: module has no attribute 'tcm_graph'` at import time.

### Pitfall 2: Agent Tools Cannot Accept Injected Dependencies

**What goes wrong:** LangChain `@tool` decorated functions are called by `ToolNode`, which does not support FastAPI `Depends()`. You cannot inject `graph_service` into a `@tool` function via standard DI.
**Why it happens:** `ToolNode` calls tools directly with the arguments from the LLM's tool call. It has no concept of dependency injection.
**How to avoid:** Tools must access services through a shared reference. Options:
1. Use a module-level registry dict (simplest): `_services = {}` populated during lifespan, accessed by tools.
2. Use `functools.partial` to bind services to tool functions at graph-build time.
3. Keep tools as thin wrappers that call service methods, and make services accessible via a module-level registry.
**Recommendation:** Use a lightweight service registry pattern -- a simple dict populated during lifespan, accessed by tools. This avoids coupling tools to FastAPI's Request object while still enabling test overrides.

### Pitfall 3: Neo4j `id()` Function Deprecation

**What goes wrong:** Using `id(d)` in Cypher returns Neo4j's internal node ID. This ID is NOT guaranteed stable across database restarts or compactions in Neo4j 5.x. Neo4j has been deprecating `id()` in favor of `elementId()`.
**Why it happens:** Neo4j 5.x introduced `elementId()` as the stable alternative. The `id()` function still works but may return different values after a restart.
**How to avoid:** Use `elementId(d)` instead of `id(d)`, and store/compare as string, not int. Alternatively, since the RRF dedup only needs a unique identifier per result (not a permanent reference), `id(d)` is acceptable for within-session dedup. The key fix is propagating ANY valid ID instead of `-1`.
**Recommendation for this phase:** Use `id(d) AS neo4j_id` (returns int) for the RRF fix. This is sufficient for deduplication during a single retrieval operation. If persistent cross-session IDs are needed later, switch to `elementId(d)`.

### Pitfall 4: Redis Not Available Blocks Startup

**What goes wrong:** If Redis is not running when the app starts, the `lifespan()` function fails at `aioredis.from_url()`, preventing FastAPI from starting at all.
**Why it happens:** The `from_url()` call itself does not connect immediately, but the first operation will fail. However, if you do `await redis.ping()` in lifespan for health checking, a missing Redis blocks startup.
**How to avoid:** Make cache optional with a graceful degradation path:
1. Wrap Redis initialization in a try/except.
2. If Redis is unavailable, set `app.state.cache_service = None`.
3. In `HybridRetrievalService`, skip cache check/write when `cache_service is None`.
4. Log a WARNING at startup: "Redis not available, caching disabled."
**Warning signs:** Application won't start in dev without Docker Redis container.

### Pitfall 5: done Event Fix Creates Double-Emission

**What goes wrong:** Moving the `done` event from `else` to `finally` can cause it to be emitted twice: once in the `else` (success path) and once in `finally`.
**Why it happens:** Python's `try/except/else/finally` semantics: `else` runs only when no exception occurs, `finally` always runs.
**How to avoid:** Use a boolean flag:
```python
done_sent = False
try:
    # ... stream events ...
except Exception as e:
    yield sse_event(SSEEventType.ERROR, {...})
    yield sse_event(SSEEventType.DONE, {
        "session_id": session_id, "max_steps_reached": False, "error": True
    })
    done_sent = True
finally:
    if not done_sent:
        yield sse_event(SSEEventType.DONE, {
            "session_id": session_id, "max_steps_reached": False
        })
    # DB save with CancelScope...
```

## Code Examples

### RRF Bug Fix: Propagate neo4j_id from Cypher

```python
# graph_service.py -- Modified Cypher queries

def find_drugs_by_symptom(self, symptom_name: str) -> list[dict[str, str | int]]:
    """Return drug names WITH their Neo4j node IDs."""
    query = """
    MATCH (d:Drug)-[:TREATS]->(s:Symptom)
    WHERE s.name CONTAINS $symptom
    RETURN DISTINCT d.name AS drug_name, id(d) AS neo4j_id
    LIMIT 10
    """
    try:
        with self.driver.session() as session:
            result = session.run(query, symptom=symptom_name)
            return [
                {"drug_name": record["drug_name"], "neo4j_id": record["neo4j_id"]}
                for record in result
            ]
    except Exception as e:
        logger.error("图谱查询出错", extra={"error": str(e), "symptom": symptom_name})
        return []

def get_drug_details(self, drug_name: str) -> dict | None:
    """Return drug details WITH Neo4j node ID."""
    query = """
    MATCH (d:Drug)
    WHERE d.name CONTAINS $drug_name
    OPTIONAL MATCH (d)-[:CONTAINS]->(i:Ingredient)
    OPTIONAL MATCH (d)-[:TREATS]->(s:Symptom)
    RETURN d.name AS drug, id(d) AS neo4j_id,
           collect(DISTINCT i.name) AS ingredients,
           collect(DISTINCT s.name) AS symptoms
    LIMIT 1
    """
    # ... existing error handling ...
    # Return dict now includes neo4j_id
```

```python
# hybrid_retrieval.py -- Propagate real IDs

graph_results_raw = self.graph_service.find_drugs_by_symptom(query)
graph_results = [
    {
        "neo4j_id": item["neo4j_id"],  # Real ID, not -1
        "name": item["drug_name"],
        "graph_score": 0.5,
    }
    for item in graph_results_raw[:graph_limit]
]
```

### Cache Service Integration

```python
# In hybrid_retrieval.py (after DI refactor)

class HybridRetrievalService:
    def __init__(
        self,
        vector_service: VectorService,
        graph_service: TCMGraphService,
        cache_service: CacheService | None = None,
    ) -> None:
        self.vector_service = vector_service
        self.graph_service = graph_service
        self.cache_service = cache_service

    async def hybrid_retrieve(self, query: str, collection_name: str = "tcm_drugs", ...) -> HybridSearchResponse:
        # Check cache first
        if self.cache_service is not None:
            cached = await self.cache_service.get(query, collection_name)
            if cached is not None:
                logger.info("Cache hit", extra={"query": query, "collection": collection_name})
                return HybridSearchResponse(**cached)

        # ... existing retrieval logic ...
        response = HybridSearchResponse(...)

        # Store in cache
        if self.cache_service is not None:
            await self.cache_service.set(query, collection_name, response.model_dump())

        return response
```

### Source Citation SSE Event

```python
# sse_events.py -- New event type
class SSEEventType(str, Enum):
    # ... existing ...
    SOURCES = "sources"  # Source citations for traceability

# chat.py event_generator -- After streaming completes, emit sources
# Collect citations from tool results during streaming,
# then emit a single SOURCES event before DONE.
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Module-level singletons | FastAPI lifespan + app.state | FastAPI 0.93+ (2023) | Testable, lifecycle-managed services |
| `aioredis` library | `redis.asyncio` (redis-py) | redis-py 4.2+ (2022) | aioredis deprecated, merged into redis-py |
| Custom retry loops | `tenacity` decorators | Stable since 2018 | Standard library, async-native since 6.0 |
| Neo4j `id()` | `elementId()` (Neo4j 5.0+) | 2023 | `id()` still works but officially deprecated |

**Deprecated/outdated:**
- `aioredis`: Merged into redis-py. Do not install separately.
- `@app.on_event("startup"/"shutdown")`: Replaced by `lifespan` context manager.
- `build_tcm_graph()`: Legacy graph in this codebase. Being deleted per D-02.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Docker | Redis container | Yes | (running) | -- |
| Redis server | Caching (STAB-04) | No (not in docker-compose yet) | -- | Add to docker-compose.yml |
| Python 3.11+ | All code | Yes | >= 3.11 | -- |
| CUDA GPU | VectorService BGE model | Yes | (configured) | -- |
| tenacity | Retry logic (STAB-02) | No (not installed) | -- | `uv add tenacity>=9.0.0` |
| redis (Python) | Cache service (STAB-04) | No (not installed) | -- | `uv add redis>=5.0.0` |
| Neo4j 5.15 | Graph queries | Yes | 5.15.0 (Docker) | -- |
| Qdrant 1.17 | Vector search | Yes | 1.17.1 (Docker) | -- |
| MySQL 5.7 | ORM storage | Yes | 5.7 (Docker) | -- |

**Missing dependencies with no fallback:**
- Redis server must be added to `docker-compose.yml`
- `tenacity` and `redis` Python packages must be added to `pyproject.toml`

**Missing dependencies with fallback:**
- None. All missing items are straightforward to add.

**docker-compose.yml addition needed:**
```yaml
redis:
  image: redis:7.4-alpine
  container_name: tcm_redis
  restart: unless-stopped
  ports:
    - "6379:6379"
  volumes:
    - redis_data:/data
  command: redis-server --appendonly yes
```

## Open Questions

1. **Agent tool DI pattern**
   - What we know: LangChain `@tool` functions are called by `ToolNode`, which does not support FastAPI `Depends()`. Tools currently import module-level singletons directly.
   - What's unclear: The cleanest pattern for making tools access DI-managed services without coupling to FastAPI's Request object.
   - Recommendation: Use a module-level service registry dict (`_registry: dict[str, Any] = {}`) populated during lifespan. Tools access `_registry["graph_service"]`. Tests override `_registry` entries directly. This is the simplest pattern that satisfies both production DI and test isolation.

2. **Neo4j id() vs elementId() for RRF dedup**
   - What we know: `id(d)` returns int, `elementId(d)` returns string. `id()` is deprecated in Neo4j 5.x but still functional. RRF currently uses `int` for `doc_id`.
   - What's unclear: Whether Neo4j 5.15 will actually recycle `id()` values in normal operations.
   - Recommendation: Use `id(d)` returning `int` for this phase. It is sufficient for within-query deduplication. The RRF `doc_id` type remains `int`, minimizing code changes. Switch to `elementId()` if persistence is needed later.

3. **Cache warm-up on startup**
   - What we know: Cache starts empty on each restart. No prewarming is planned.
   - What's unclear: Whether common queries should be pre-cached during lifespan startup.
   - Recommendation: Skip warm-up for Phase 1. The cache will naturally populate during normal usage. Pre-warming adds complexity with minimal benefit for the current user scale.

## Sources

### Primary (HIGH confidence)
- Existing codebase analysis: `graph_service.py`, `rrf.py`, `hybrid_retrieval.py`, `main.py`, `deps.py`, all tool files
- `.planning/codebase/CONCERNS.md` -- All known bugs, especially RRF neo4j_id=-1 and singleton issues
- `.planning/research/PITFALLS.md` -- Singleton DI pitfall, RRF bug impact
- `.planning/research/STACK.md` -- Redis, caching stack recommendations
- `.planning/research/ARCHITECTURE.md` -- Component boundaries and build order

### Secondary (MEDIUM confidence)
- [FastAPI lifespan + app.state DI pattern](https://fastapi.tiangolo.com/advanced/events/) -- Official FastAPI docs
- [tenacity retry library](https://tenacity.readthedocs.io/) -- Official docs
- [redis.asyncio client](https://redis-py.readthedocs.io/en/stable/examples/asyncio_examples.html) -- Official docs

### Tertiary (LOW confidence)
- WebSearch: FastAPI DI best practices 2025 -- community patterns confirmed by official docs
- WebSearch: tenacity async patterns -- confirmed by library docs

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH -- tenacity and redis.asyncio are the undisputed standards for their domains
- Architecture: HIGH -- FastAPI lifespan DI is the officially recommended pattern
- RRF bug fix: HIGH -- the root cause is precisely identified in CONCERNS.md with line numbers
- Pitfalls: HIGH -- based on direct code analysis of the actual codebase, not hypothetical

**Research date:** 2026-04-04
**Valid until:** 2026-05-04 (stable domain, 30-day validity)
