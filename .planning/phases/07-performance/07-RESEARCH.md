# Phase 7: 性能优化 - Research

**Researched:** 2026-04-07
**Domain:** Neo4j async driver migration, Tortoise ORM query optimization, SentenceTransformer configuration
**Confidence:** HIGH

## Summary

Phase 7 addresses three well-defined performance bottlenecks: (1) Neo4j synchronous driver blocking the asyncio event loop, (2) N+1 session listing query, and (3) progress bar noise in production. All three issues have clear, verified solutions using existing dependencies -- no new libraries needed.

The Neo4j async migration (PERF-01) is the largest change. The installed `neo4j==5.28.3` fully supports `AsyncGraphDatabase` with `async with driver.session()` and `await session.run()` patterns. The key complication is that `DrugManagementService` (KNOW-04) bypasses `TCMGraphService` methods and directly accesses `self.graph_service.driver.session()` in 3 places (create/update/delete). Additionally, `chat.py` still imports a nonexistent `tcm_graph` module-level singleton for the non-streaming `/chat` endpoint. Both must be fixed as part of the migration.

The N+1 query (PERF-02) can be solved with Tortoise ORM's `group_by()` + `annotate(Max(...), Min(...))` API (verified available in v0.25.4). The progress bar fix (PERF-03) is a one-field config change.

**Primary recommendation:** Migrate graph_service.py to AsyncGraphDatabase in-place, fix all 8 downstream callers (including DrugManagementService's direct driver access and chat.py's dead `tcm_graph` import), update tests from sync to async mocking.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** 原地迁移 `TCMGraphService` -- `GraphDatabase.driver` 改为 `AsyncGraphDatabase.driver`，7 个方法全部加 `async`，`with self.driver.session()` 改为 `async with self.driver.session()`。不新建类。
- **D-02:** 对齐 DI 模式 -- 与 Phase 5 VectorService 一致，放到 `app.state` 中，通过 `get_service()` 获取，移除模块级单例。
- **D-03:** tenacity retry 装饰器保持不变 -- tenacity 原生支持异步函数，不需要换库或改装饰器逻辑。
- **D-04:** 在 FastAPI lifespan shutdown 中调用 `await driver.close()`，确保异步连接池干净释放。
- **D-05:** 使用 Tortoise ORM `.group_by()` + `annotate()` 改写 `get_chat_sessions`，一条查询完成 session 分组和标题/时间提取，替代当前「查所有消息 + Python 去重」。
- **D-06:** 标题逻辑优先使用 `session_title` 字段（ChatHistory 模型已有此字段），无自定义标题时 fallback 到第一条消息截断 15 字符。
- **D-07:** 添加 `SHOW_EMBEDDING_PROGRESS` 环境变量到 config.py Settings 类，默认值 `False`。`vector_service.py` 中 `embed_texts()` 的 `show_progress_bar` 参数从硬编码改为读取此配置。开发环境可在 `.env` 中设为 `True`。

### Claude's Discretion
- Neo4j 异步迁移中下游调用方（tools/*.py、routers/graph.py）的具体 await 适配方式
- Tortoise ORM annotate 的具体写法（Max/Min/Subquery 选择）
- config.py 中 SHOW_EMBEDDING_PROGRESS 字段的命名和类型定义

### Deferred Ideas (OUT OF SCOPE)
None -- discussion stayed within phase scope
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| PERF-01 | Neo4j 同步驱动迁移为 `neo4j.AsyncGraphDatabase` 异步驱动 | AsyncGraphDatabase verified in neo4j 5.28.3; full API audit complete; all 7+3 sync call sites identified |
| PERF-02 | `get_chat_sessions` N+1 查询优化为单条 SQL | Tortoise ORM group_by/annotate/Max/Min verified in v0.25.4; session_title field confirmed in ChatHistory model |
| PERF-03 | 生产环境关闭 SentenceTransformer `show_progress_bar` | Single-line config change; pydantic-settings bool field pattern established |
</phase_requirements>

## Standard Stack

No new dependencies required. All changes use existing installed packages.

### Core (existing, verified)
| Library | Version | Purpose | Verification |
|---------|---------|---------|--------------|
| neo4j | 5.28.3 | AsyncGraphDatabase driver | `uv run python -c "from neo4j import AsyncGraphDatabase"` -- OK |
| tortoise-orm | 0.25.4 | group_by + annotate for N+1 fix | `QuerySet.group_by`, `annotate`, `Max`, `Min` all available |
| tenacity | 9.x | Retry decorators (unchanged) | `inspect.iscoroutinefunction(decorated_async_fn)` returns True |
| pydantic-settings | 2.x | SHOW_EMBEDDING_PROGRESS config field | Existing pattern established |

## Architecture Patterns

### Pattern 1: Neo4j Async Session Usage (PERF-01)
**What:** Replace sync `with self.driver.session() as session` with `async with self.driver.session() as session`
**When to use:** All 7 TCMGraphService methods

**Key API differences (verified against neo4j 5.28.3):**

```python
# BEFORE (sync)
from neo4j import GraphDatabase

driver = GraphDatabase.driver(uri, auth=(user, password))
with driver.session() as session:
    result = session.run(query, **params)
    records = [record for record in result]  # sync iteration
    single = result.single()  # sync
driver.close()  # sync

# AFTER (async)
from neo4j import AsyncGraphDatabase

driver = AsyncGraphDatabase.driver(uri, auth=(user, password))
async with driver.session() as session:
    result = await session.run(query, **params)
    records = [record async for record in result]  # async iteration
    single = await result.single()  # async
await driver.close()  # async
```

**Verified API facts (HIGH confidence):**
- `AsyncGraphDatabase.driver(uri, *, auth=...)` returns `AsyncDriver`
- `AsyncDriver.session(**config)` returns `AsyncSession` (supports `async with`)
- `AsyncSession.run(query, **params)` is a coroutine returning `AsyncResult`
- `AsyncResult` supports `async for` iteration and `await result.single()`
- `AsyncDriver.close()` is a coroutine

### Pattern 2: Tenacity with Async (D-03)
**What:** tenacity transparently wraps async functions -- same decorator, no changes needed
**Verified:** `@retry(...)` applied to an `async def` produces a coroutine function

```python
# No changes needed -- this already works
@_neo4j_retry
async def find_drugs_by_symptom(self, symptom_name: str) -> list[dict[str, str | int]]:
    async with self.driver.session() as session:
        result = await session.run(query, symptom=symptom_name)
        return [{"drug_name": r["drug_name"], "neo4j_id": r["neo4j_id"]} async for r in result]
```

### Pattern 3: Tortoise ORM Group-By Annotate (PERF-02)
**What:** Single-query session listing with group_by + annotate
**Available functions:** `Max`, `Min`, `Count` (Subquery not available in Tortoise 0.25.4)

```python
from tortoise.functions import Max, Min

# Option A: group_by + annotate for latest update time per session
sessions = (
    await ChatHistory.filter(user_id=user_id, role="user")
    .annotate(latest=Max("created_at"))
    .group_by("session_id", "session_title")
    .values("session_id", "session_title", "latest")
)
```

**Important limitation:** Tortoise ORM `group_by` + `annotate` with `.values()` returns dicts, not model instances. The `session_title` field can be NULL, so fallback logic still needs a second query or raw SQL for fetching first message content. 

**Recommended approach:** Since `session_title` (D-06) already exists on `ChatHistory` but is set only when a session is renamed, the cleanest path is:
1. `group_by("session_id")` + `annotate(latest=Max("created_at"))` to get session IDs and timestamps
2. For sessions without `session_title`, use `Min("id")` to identify the first message, then batch-fetch those specific messages

Alternative: Use raw SQL with a window function via `ChatHistory.raw()` for a true single-query solution.

### Pattern 4: Pydantic Settings Bool Field (PERF-03)
**What:** Add configurable flag for show_progress_bar

```python
# config.py
SHOW_EMBEDDING_PROGRESS: bool = False

# vector_service.py
embeddings = self.model.encode(
    texts,
    batch_size=settings.EMBEDDING_BATCH_SIZE,
    show_progress_bar=settings.SHOW_EMBEDDING_PROGRESS,
    normalize_embeddings=True,
)
```

### Anti-Patterns to Avoid
- **Mixing sync/async Neo4j calls:** After migration, never use `GraphDatabase.driver` anywhere. `DrugManagementService` currently does this.
- **Using `run_in_executor` for async driver:** The whole point of migrating is to eliminate executor bridging. `routers/graph.py` currently wraps sync calls in executor -- this should become a direct `await`.
- **Iterating AsyncResult synchronously:** `for record in result` will fail on `AsyncResult`. Must use `async for record in result` or `await result.data()`.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Async Neo4j sessions | Thread pool executor wrapper | `AsyncGraphDatabase` native async | Eliminates thread pool overhead, correct cancellation semantics |
| Session deduplication | Python set-based dedup on all messages | `group_by` + `annotate` in ORM | Single SQL query vs N+1 round trips |
| Config toggle for progress bar | Environment variable parsing | pydantic-settings `bool` field | Automatic type coercion, validation, .env integration |

## Common Pitfalls

### Pitfall 1: DrugManagementService Directly Accesses driver.session()
**What goes wrong:** `DrugManagementService` bypasses `TCMGraphService` methods in 3 places (`create_drug`, `update_drug`, `delete_drug`), calling `self.graph_service.driver.session()` directly. After migration, `driver` becomes `AsyncDriver` and `driver.session()` returns `AsyncSession` -- sync `with` context manager fails silently or raises.
**Why it happens:** Service was written to perform multi-statement transactions (MERGE + relationship creation) not covered by existing `TCMGraphService` methods.
**How to avoid:** Must update `DrugManagementService` to use `async with self.graph_service.driver.session() as session:` and `await session.run(...)` in all 3 methods. Or better: add async helper methods to `TCMGraphService` for these operations.
**Warning signs:** `with self.graph_service.driver.session()` anywhere in the codebase.

### Pitfall 2: chat.py Imports Nonexistent tcm_graph Singleton
**What goes wrong:** `chat.py` line 20 imports `from app.services.graph_service import tcm_graph` which no longer exists (the module-level singleton was removed in Phase 5). The non-streaming `/chat` endpoint (lines 159-284) uses `tcm_graph` in 3 places and is currently broken.
**Why it happens:** Dead code from pre-DI era not cleaned up.
**How to avoid:** Replace `tcm_graph` with DI-injected `graph_service` via `get_graph_service` dependency or `get_service("graph_service")`. All calls must become `await` calls after migration.
**Warning signs:** `ImportError: cannot import name 'tcm_graph'` at module load time.

### Pitfall 3: AsyncResult Iteration Requires async for
**What goes wrong:** `[record for record in result]` list comprehensions silently fail or return nothing with `AsyncResult`. Must use `[record async for record in result]`.
**Why it happens:** Mechanical replacement of `session.run` to `await session.run` without updating the iteration pattern.
**How to avoid:** Every `for record in result` must become `async for record in result`. Every `result.single()` must become `await result.single()`.
**Warning signs:** Empty return values from queries that should return data.

### Pitfall 4: Existing Tests Mock Sync Context Managers
**What goes wrong:** `test_retry_logic.py` (lines 32-46) mocks `ctx.__enter__` and `ctx.__exit__` for sync context manager. After migration, this needs `ctx.__aenter__` and `ctx.__aexit__`, and tests must be `async def`.
**Why it happens:** Tests mirror the sync production code pattern.
**How to avoid:** Update test mocks to use `AsyncMock` for session context manager and make test functions async with `@pytest.mark.asyncio`.
**Warning signs:** `TypeError: 'MagicMock' object is not an async iterator` in tests.

### Pitfall 5: Tortoise ORM group_by Requires .values() to Work
**What goes wrong:** Calling `.group_by()` without `.values()` returns full model instances but with ambiguous field values (last-wins from the group). Must use `.values()` or `.values_list()` with `group_by`.
**Why it happens:** ORM group_by semantics differ from raw SQL.
**How to avoid:** Always chain `.values("field1", "field2")` after `.group_by()` to get clean dict results.
**Warning signs:** Unexpected field values in grouped results.

### Pitfall 6: Sync Tool Functions Calling Async Graph Service
**What goes wrong:** `drug_tools.py` has 3 sync tool functions (`search_drug_by_name`, `search_drugs_by_symptom`, `check_drug_conflicts`) that call `graph_service.get_drug_details()`, `graph_service.find_drugs_by_symptom()`, etc. After migration these methods are async, but the `@tool` functions are sync.
**Why it happens:** LangChain `@tool` can be either sync or async, but these were written as sync.
**How to avoid:** Convert these 3 `drug_tools.py` functions to `async def` and add `await` to all graph_service calls. LangChain `@tool` decorator supports both sync and async tool functions. `retrieval_tools.py` is already async, so it just needs `await` added.
**Warning signs:** `RuntimeWarning: coroutine 'X' was never awaited`.

## Code Examples

### Example 1: Async graph_service.py method (PERF-01)

```python
# Source: verified against neo4j 5.28.3 AsyncGraphDatabase API
from neo4j import AsyncGraphDatabase

class TCMGraphService:
    def __init__(self) -> None:
        self.driver = AsyncGraphDatabase.driver(
            settings.NEO4J_URI,
            auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD),
        )

    async def close(self) -> None:
        await self.driver.close()

    @_neo4j_retry
    async def find_drugs_by_symptom(self, symptom_name: str) -> list[dict[str, str | int]]:
        query = """
        MATCH (d:Drug)-[:TREATS]->(s:Symptom)
        WHERE s.name CONTAINS $symptom
        RETURN DISTINCT d.name AS drug_name, id(d) AS neo4j_id
        LIMIT 10
        """
        try:
            async with self.driver.session() as session:
                result = await session.run(query, symptom=symptom_name)
                return [
                    {"drug_name": record["drug_name"], "neo4j_id": record["neo4j_id"]}
                    async for record in result
                ]
        except (ServiceUnavailable, SessionExpired, ConnectionError, OSError):
            raise
        except Exception as e:
            logger.error("图谱查询出错", extra={"error": str(e), "symptom": symptom_name})
            return []
```

### Example 2: Lifespan async close (D-04)

```python
# In main.py lifespan shutdown
async def lifespan(app: FastAPI):
    # ... startup ...
    app.state.graph_service = TCMGraphService()
    # ...
    yield
    # Shutdown
    await app.state.graph_service.close()  # D-04: async close
    if app.state.redis is not None:
        await app.state.redis.close()
    await Tortoise.close_connections()
```

### Example 3: Drug tools async migration

```python
# drug_tools.py -- convert from sync to async
@tool
async def search_drug_by_name(drug_name: str) -> DrugDetailResponse:
    graph_service = get_service("graph_service")
    result = await graph_service.get_drug_details(drug_name)  # Add await
    # ... rest unchanged ...
```

### Example 4: DrugManagementService async migration

```python
# drug_management_service.py -- update direct driver access
async def create_drug(self, data: DrugCreateRequest) -> tuple[Drug, str]:
    # ...
    try:
        async with self.graph_service.driver.session() as session:
            result = await session.run(
                "MERGE (d:Drug {name: $name}) ...",
                name=drug.name, ...
            )
            record = await result.single()
            neo4j_id = record["neo4j_id"] if record else -1
            # ...
    except Exception as e:
        # ...
```

### Example 5: Session query optimization (PERF-02)

```python
from tortoise.functions import Max

@router.get("/chat/sessions")
async def get_chat_sessions(current_user: User = Depends(get_current_user)):
    # Single query: group by session_id, get latest timestamp and title
    sessions_raw = (
        await ChatHistory.filter(user_id=current_user.id, role="user")
        .annotate(latest=Max("created_at"))
        .group_by("session_id", "session_title")
        .order_by("-latest")
        .values("session_id", "session_title", "latest")
    )

    sessions = []
    needs_title = []
    for s in sessions_raw:
        if s["session_title"]:
            sessions.append({
                "id": s["session_id"],
                "title": s["session_title"],
                "updated_at": s["latest"],
            })
        else:
            needs_title.append(s)

    # Batch fetch first messages for sessions without explicit titles
    if needs_title:
        session_ids = [s["session_id"] for s in needs_title]
        first_msgs = (
            await ChatHistory.filter(
                user_id=current_user.id,
                session_id__in=session_ids,
                role="user",
            )
            .order_by("created_at")
            .values("session_id", "content")
        )
        # Take first message per session
        title_map: dict[str, str] = {}
        for msg in first_msgs:
            sid = msg["session_id"]
            if sid not in title_map:
                content = msg["content"]
                title_map[sid] = (content[:15] + "...") if len(content) > 15 else content

        for s in needs_title:
            title = title_map.get(s["session_id"], "未命名会话")
            sessions.append({
                "id": s["session_id"],
                "title": title,
                "updated_at": s["latest"],
            })

    # Sort by latest (already ordered from first query)
    return sessions
```

## Downstream Call Site Inventory

Complete list of all code locations that call `TCMGraphService` methods or access `driver` directly. All must be updated to `await` calls.

### Via get_service("graph_service") (tools layer)
| File | Function | Method Called | Currently Async |
|------|----------|-------------|-----------------|
| `tools/drug_tools.py` | `search_drug_by_name` | `get_drug_details` | No -- must convert |
| `tools/drug_tools.py` | `search_drugs_by_symptom` | `find_drugs_by_symptom` + `get_contraindicated_drugs_for_constitution` | No -- must convert |
| `tools/drug_tools.py` | `check_drug_conflicts` | `detect_conflicts_in_text` | No -- must convert |
| `tools/retrieval_tools.py` | `get_reasoning_path` | `get_reasoning_path` | Yes -- add await |
| `tools/retrieval_tools.py` | `find_formulas` | `find_formulas_by_symptoms` | Yes -- add await |
| `tools/image_tools.py` | `identify_herb_image` | `get_drug_details` | Yes -- add await |

### Via constructor injection (service layer)
| File | Class/Method | Method Called | Currently Async |
|------|-------------|-------------|-----------------|
| `services/hybrid_retrieval.py` | `hybrid_retrieve` | `find_drugs_by_symptom` | Yes -- add await |

### Via DI dependency (router layer)
| File | Function | Method Called | Currently Async |
|------|----------|-------------|-----------------|
| `routers/graph.py` | `get_graph_visualization` | `get_visual_graph` | Yes -- remove executor wrapper, direct await |

### Direct driver access (MUST FIX)
| File | Method | Access Pattern | Fix |
|------|--------|---------------|-----|
| `services/drug_management_service.py` | `create_drug` | `with self.graph_service.driver.session()` + `session.run` | `async with` + `await session.run` |
| `services/drug_management_service.py` | `update_drug` | `with self.graph_service.driver.session()` + `session.run` (x5) | `async with` + `await session.run` |
| `services/drug_management_service.py` | `delete_drug` | `with self.graph_service.driver.session()` + `session.run` | `async with` + `await session.run` |

### Dead import (MUST FIX)
| File | Import | Fix |
|------|--------|-----|
| `routers/chat.py` line 20 | `from app.services.graph_service import tcm_graph` | Remove import, use DI |
| `routers/chat.py` lines 188, 195, 210 | `tcm_graph.find_drugs_by_symptom`, `tcm_graph.get_drug_details`, `tcm_graph.detect_conflicts_in_text` | Replace with DI + await |

### Lifespan (main.py)
| Operation | Current | After |
|-----------|---------|-------|
| `TCMGraphService()` init | `GraphDatabase.driver(...)` in constructor | `AsyncGraphDatabase.driver(...)` |
| Shutdown close | `app.state.graph_service.close()` (sync) | `await app.state.graph_service.close()` |

## Test Impact Assessment

### Tests that MUST be updated for async migration
| Test File | Change Required |
|-----------|----------------|
| `tests/test_retry_logic.py` `TestNeo4jRetry` | Convert 4 test methods to async; mock `__aenter__`/`__aexit__` instead of `__enter__`/`__exit__`; use `AsyncMock` for session.run |
| `tests/test_retry_logic.py` `TestRetryLogging` | Convert test to async; same mock changes |
| `tests/test_drug_tools.py` | Convert 5 test methods to async; change `.invoke()` to `.ainvoke()` for async tools |
| `tests/test_graph_expansion.py` | Likely needs async adaptation |
| `tests/conftest.py` | `mock_graph_service` methods should return awaitable values (use `AsyncMock`) |

### Tests that should NOT need changes
| Test File | Reason |
|-----------|--------|
| `tests/test_retrieval_tools.py` | Already async, uses mock registry |
| `tests/test_hybrid_retrieval.py` | Already async, mocks at service level |
| `tests/test_conflict_guard.py` | Tests node logic, not graph_service directly |

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `neo4j.GraphDatabase` (sync) | `neo4j.AsyncGraphDatabase` (async) | Available since neo4j-driver 5.0 | Native async, no executor bridging |
| `run_in_executor` for Neo4j | Direct `await` | This migration | Eliminates thread pool overhead |
| N+1 queries with Python dedup | ORM `group_by` + `annotate` | Available in Tortoise ORM 0.20+ | Single SQL round-trip |

## Open Questions

1. **Tortoise ORM group_by with session_title fallback**
   - What we know: `group_by("session_id")` + `annotate(Max("created_at"))` gives session IDs and timestamps. `session_title` can be NULL for most sessions (only set on rename).
   - What's unclear: Whether `.group_by("session_id", "session_title")` correctly handles NULL `session_title` across MySQL 8.4. Need to verify that GROUP BY with nullable column works as expected.
   - Recommendation: Test locally. If GROUP BY with nullable column causes issues, use a two-query approach (group_by for IDs, batch fetch for titles) which is still O(2) vs O(N).

2. **Non-streaming /chat endpoint viability**
   - What we know: `routers/chat.py` `/chat` POST endpoint (lines 159-284) imports a nonexistent `tcm_graph` singleton and makes 3 sync calls to it. It's currently broken at import time.
   - What's unclear: Whether this endpoint is actively used by the frontend or is dead code. The streaming `/chat/stream` endpoint appears to be the primary one.
   - Recommendation: Fix it during this phase (replace with DI + await) since it needs async graph_service anyway. If truly dead code, consider removing it entirely (but that's scope beyond PERF-01).

## Project Constraints (from CLAUDE.md)

- **uv** for Python package management
- **ruff format** for formatting; **ruff check** for linting
- Commit message format: `type(scope): description` in English
- Function length max 40 lines, class max 200 lines
- All functions must have type annotations
- No bare `Exception` raises -- use specific types
- No silent error suppression (`except: pass`)
- Tests in `tests/` directory, naming `test_<module>.py`
- Pure functions preferred; don't modify input parameters
- Async code uses `asyncio`, no mixing sync blocking calls
- `pathlib.Path` for file paths
- UPPER_SNAKE_CASE for module-level constants
- Comments in English for technical notes

## Sources

### Primary (HIGH confidence)
- neo4j Python driver 5.28.3 installed locally -- API verified via `inspect` and `dir()` on `AsyncGraphDatabase`, `AsyncDriver`, `AsyncSession`, `AsyncResult`
- Tortoise ORM 0.25.4 installed locally -- `QuerySet.group_by`, `annotate`, `Max`, `Min`, `Count` verified via import
- tenacity async support -- verified `inspect.iscoroutinefunction(decorated_async_fn)` returns True
- Source code audit of all 8 downstream callers of TCMGraphService
- Source code audit of `DrugManagementService` direct driver access (3 methods)

### Secondary (MEDIUM confidence)
- Tortoise ORM `group_by` + `values()` behavior with NULL columns -- established ORM pattern, but MySQL-specific behavior should be locally tested

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH -- all dependencies pre-installed, API verified locally
- Architecture: HIGH -- patterns verified against installed library APIs
- Pitfalls: HIGH -- exhaustive call site audit completed, all edge cases identified from source code
- N+1 query fix: MEDIUM -- Tortoise group_by with nullable columns needs local verification

**Research date:** 2026-04-07
**Valid until:** 2026-05-07 (stable domain, no rapidly evolving dependencies)
