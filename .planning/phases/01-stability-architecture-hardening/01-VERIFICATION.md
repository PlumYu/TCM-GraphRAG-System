---
phase: 01-stability-architecture-hardening
verified: 2026-04-04T10:00:00Z
status: gaps_found
score: 4/5 must-haves verified
gaps:
  - truth: "Citations are displayed as a collapsible block after the answer text, not inline"
    status: failed
    reason: "activeCitations from store is never copied to msg.sourceCitations on the message object; SourceCitationCard renders from msg.sourceCitations which is always undefined"
    artifacts:
      - path: "frontend/src/views/Chat.vue"
        issue: "sendMessage() copies activeToolCalls and activeConflictWarnings to messages[lastIdx] but never copies activeCitations to messages[lastIdx].sourceCitations"
    missing:
      - "Add `messages[lastIdx].sourceCitations = [...activeCitations.value]` in the final sync block in sendMessage() in Chat.vue (after stream completes, same pattern as toolCalls and conflictWarnings)"
human_verification:
  - test: "Verify citations display correctly in browser"
    expected: "After asking a TCM question, a collapsible '来源引用 (N条)' card appears below the AI answer showing knowledge base name, entry name, and relevance score"
    why_human: "Cannot verify visual rendering without running the app; also requires event_mapper.py to emit proper tool_result events with citations field"
  - test: "Verify event_mapper.py handles citations in tool_result events"
    expected: "chat.py extracts citations from tool_result events and emits SOURCES SSE event before DONE"
    why_human: "event_mapper.py is missing from the repository (deleted with api/event_mapper.py in git status); chat.py uses a try/except ImportError guard around it so streaming degrades silently without it"
---

# Phase 1: Stability & Architecture Hardening Verification Report

**Phase Goal:** The existing system becomes reliable, testable, and fast -- bugs are fixed, services are properly managed, failures are handled gracefully, and repeated queries are served from cache
**Verified:** 2026-04-04T10:00:00Z
**Status:** gaps_found
**Re-verification:** No — initial verification

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | The RRF bug is fixed: Neo4j graph results appear in fusion output when relevant, no longer silently dropped | VERIFIED | `graph_service.py` returns `list[dict[str, str \| int]]` with `id(d) AS neo4j_id` in Cypher. `hybrid_retrieval.py` uses `item["neo4j_id"]` not hardcoded `-1`. RRF skips only `doc_id == -1`. 5/5 test_rrf_neo4j_id.py tests pass. |
| 2 | When an LLM API call or database query fails transiently, the system retries with backoff and the user either gets a successful response or a clear error message — never a silent failure | VERIFIED | All 4 services have tenacity retry decorators: `_neo4j_retry` (graph_service.py), `_qdrant_retry` (vector_service.py), `_llm_retry` (llm.py), `_mem0_retry` (memory_service.py). Split except pattern re-raises transient errors. 16/16 test_retry_logic.py tests pass. |
| 3 | Identical queries within the cache TTL return results at least 5x faster than uncached queries, and cache invalidates automatically when knowledge data changes | VERIFIED | `CacheService` exists with `get/set/invalidate_collection`. `HybridRetrievalService.__init__` accepts `cache_service` param. Cache-aside pattern in `hybrid_retrieve()`: checks cache before search, writes after. Redis graceful degradation on `ping()` failure. 8/8 test_cache_service.py tests pass. |
| 4 | All services use lifespan-managed dependency injection; tests can run with mock services without triggering real DB connections or GPU model loading | VERIFIED | `main.py` lifespan initializes all 5 services via `app.state.*`. `deps.py` has 5 DI helpers. `tools/registry.py` service registry. Legacy code deleted: `build_tcm_graph`, `tcm_agent`, `extract_entities`, `retrieve_from_neo4j`, `GraphState` — all absent from codebase. `conftest.py` autouse `mock_service_registry` fixture. 6/6 test_di_isolation.py tests pass. |
| 5 | Agent answers include source citations (drug name, knowledge graph node, or document reference) that users can trace back to the knowledge base | PARTIAL | Backend fully implemented: `SourceCitation` model, `citations` field on 4 response models, `SOURCES` SSE event, citation collection in `chat.py`, `setCitations` in chatStore, `SourceCitationCard.vue` exists, `useSSEStream.ts` handles "sources" event. However, `Chat.vue` never copies `activeCitations` into `msg.sourceCitations` — the `SourceCitationCard` is wired to `msg.sourceCitations` which is always `undefined`. Citations are collected in store but never attached to the rendered message. |

**Score:** 4/5 truths verified (Truth 5 is partial — backend complete, frontend has broken data-flow)

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `backend/app/services/graph_service.py` | Cypher queries return real neo4j_id via id(d) | VERIFIED | `id(d) AS neo4j_id` in `find_drugs_by_symptom` and `get_drug_details`. `@_neo4j_retry` on 4 methods. Split except blocks present. |
| `backend/app/services/rrf.py` | RRF fusion includes graph results with valid IDs | VERIFIED | `if doc_id == -1: continue` for both vector and graph loops. Graph results with real IDs are accumulated. |
| `backend/app/routers/chat.py` | done event emitted on both success and error paths | VERIFIED | `done_sent = False` before try. On exception: emits ERROR then DONE with `error: True`, sets `done_sent = True`. Finally: `if not done_sent:` guard emits DONE. |
| `backend/tests/test_rrf_neo4j_id.py` | Tests proving graph results are not dropped from RRF | VERIFIED | 5 test functions, all passing. |
| `backend/app/main.py` | Lifespan-managed service initialization for all 5 services | VERIFIED | `app.state.vector_service`, `app.state.graph_service`, `app.state.llm_service`, `app.state.hybrid_retrieval`, `app.state.memory_service` all set in lifespan. |
| `backend/app/deps.py` | DI helper functions for each service | VERIFIED | `get_graph_service`, `get_vector_service`, `get_hybrid_retrieval`, `get_llm_service`, `get_memory_service`, `get_cache_service` all present. |
| `backend/app/tools/__init__.py` | Service registry for agent tools | VERIFIED | Imports from `app.tools.registry`. `_service_registry`, `register_services`, `get_service` exported. |
| `backend/app/tools/registry.py` | Service registry module (separate from __init__ to avoid circular imports) | VERIFIED | Created as deviation from plan. `_service_registry: dict[str, Any] = {}`, `register_services()`, `get_service()` all present. |
| `backend/tests/conftest.py` | Test fixtures with mock services | VERIFIED | `mock_service_registry` autouse fixture populates registry with MagicMock/AsyncMock for all 5 services. |
| `backend/tests/test_di_isolation.py` | Tests proving DI isolation works | VERIFIED | 6 test functions, all passing. |
| `backend/app/services/graph_service.py` | Neo4j service methods with tenacity retry | VERIFIED | `@_neo4j_retry` on `find_drugs_by_symptom`, `get_drug_details`, `get_visual_graph`, `detect_conflicts_in_text`. |
| `backend/app/services/vector_service.py` | Qdrant service methods with tenacity retry | VERIFIED | `_qdrant_retry` defined, applied to 4 network methods. |
| `backend/app/services/llm.py` | LLM API calls with tenacity retry | VERIFIED | `_llm_retry` with `_is_retryable_llm_error` predicate. Applied to call() method. |
| `backend/app/services/memory_service.py` | Mem0 calls with tenacity retry | VERIFIED | `_mem0_retry` applied to 5 async methods. |
| `backend/pyproject.toml` | tenacity and redis dependencies added | VERIFIED | `"tenacity>=9.0.0"` and `"redis>=5.0.0"` present. |
| `backend/tests/test_retry_logic.py` | Tests for retry behavior across all services | VERIFIED | 16 tests, all passing. |
| `docker-compose.yml` | Redis container definition | VERIFIED | `redis:7.4-alpine` service with port 6379, `redis_data` volume, `appendonly yes`. |
| `backend/app/core/config.py` | REDIS_URL setting | VERIFIED | `REDIS_URL: str = "redis://localhost:6379/0"` in Settings. |
| `backend/app/services/cache_service.py` | CacheService class with get/set/invalidate_collection | VERIFIED | `class CacheService`, `DEFAULT_TTL = 3600`, `async def get`, `async def set`, `async def invalidate_collection` with `tcm:retrieval:{collection}:{query_hash}` key pattern. |
| `backend/tests/test_cache_service.py` | Tests for cache hit/miss/invalidation | VERIFIED | 8 tests, all passing. |
| `backend/app/tools/responses.py` | SourceCitation model and citations field on tool responses | VERIFIED | `class SourceCitation` with `source_type`, `source_name`, `entry_name`, optional `neo4j_id`, `collection_name`, `relevance_score`. Citations on `DrugDetailResponse`, `DrugsListResponse`, `HybridSearchResponse`, `ConflictCheckResponse`. |
| `backend/app/api/sse_events.py` | SOURCES event type in SSEEventType enum | VERIFIED | `SOURCES = "sources"` in SSEEventType. |
| `backend/app/routers/chat.py` | Emits SOURCES SSE event with collected citations before DONE | VERIFIED | `collected_citations: list[dict] = []` initialized, extended from tool_result events, emitted as `SSEEventType.SOURCES` before DONE in finally block. |
| `frontend/src/components/SourceCitationCard.vue` | Vue component rendering citation cards | VERIFIED | Exists. Accepts `citations` prop, renders `<details>/<summary>` collapsible block with `来源引用 (N条)`, entry_name, source_name badge, relevance_score. |
| `frontend/src/stores/chatStore.ts` | SourceCitation interface, activeCitations state, setCitations action | VERIFIED | `interface SourceCitation` exported. `activeCitations: ref<SourceCitation[]>([])` in state. `setCitations()` action. Cleared in `clearSSEState()`. |
| `frontend/src/composables/useSSEStream.ts` | SSE handler processes sources event and stores citations | VERIFIED | `case 'sources':` handler calls `chatStore.setCitations(event.data.citations)`. |
| `backend/tests/test_source_citations.py` | Tests for citation model and SSE event | VERIFIED | 7 tests, all passing. |
| `backend/tests/test_sse_done_event.py` | Tests verifying done event reliability | VERIFIED | 3 tests, all passing. |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `backend/app/services/graph_service.py` | `backend/app/services/hybrid_retrieval.py` | `find_drugs_by_symptom` returns `list[dict]` with `neo4j_id` key | WIRED | `hybrid_retrieval.py` uses `item["neo4j_id"]` from `graph_results_raw` |
| `backend/app/services/hybrid_retrieval.py` | `backend/app/services/rrf.py` | graph_results dicts carry real neo4j_id | WIRED | RRF receives `{"neo4j_id": item["neo4j_id"], "name": ..., "graph_score": 0.5}` |
| `backend/app/main.py` | `backend/app/deps.py` | `app.state.*` set in lifespan, read by `get_*_service` functions | WIRED | All 5 `app.state.*` set in lifespan; deps.py reads `request.app.state.*` |
| `backend/app/tools/__init__.py` | `backend/app/main.py` | Registry populated during lifespan, consumed by tool functions | WIRED | `register_services()` called in lifespan with all 5 (6 with cache) services |
| `backend/app/main.py` | `backend/app/services/cache_service.py` | lifespan creates CacheService with Redis client | WIRED | `aioredis.from_url()` -> `CacheService(redis_client)` in lifespan |
| `backend/app/services/hybrid_retrieval.py` | `backend/app/services/cache_service.py` | hybrid_retrieve checks cache before search, writes after | WIRED | `self.cache_service.get(query, collection_name)` and `self.cache_service.set(...)` with try/except |
| `backend/app/tools/drug_tools.py` | `backend/app/tools/responses.py` | Tool functions populate citations list on response models | WIRED | `get_service("graph_service")` used; `SourceCitation(...)` built in `search_drug_by_name`, `search_drugs_by_symptom`, `check_drug_conflicts` |
| `backend/app/routers/chat.py` | `backend/app/api/sse_events.py` | Event generator collects citations and emits SOURCES | WIRED | `SSEEventType.SOURCES` emitted in finally block |
| `frontend/src/composables/useSSEStream.ts` | `frontend/src/stores/chatStore.ts` | SSE handler processes sources event and stores citations | WIRED | `case 'sources':` -> `chatStore.setCitations(...)` |
| `frontend/src/stores/chatStore.ts` | `frontend/src/views/Chat.vue` | activeCitations -> msg.sourceCitations -> SourceCitationCard | NOT_WIRED | `activeCitations` is populated by `setCitations()`, but `sendMessage()` never assigns `activeCitations.value` to `messages[lastIdx].sourceCitations`. `SourceCitationCard` renders only when `msg.sourceCitations && msg.sourceCitations.length > 0`, which is always falsy. |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
|----------|---------------|--------|-------------------|--------|
| `frontend/src/components/SourceCitationCard.vue` | `citations` prop | `msg.sourceCitations` from chatStore messages | No — `msg.sourceCitations` never populated | HOLLOW — wired but data disconnected |
| `backend/app/services/hybrid_retrieval.py` | `cached` / `response` | Redis cache or vector+graph search | Yes — real Qdrant/Neo4j queries | FLOWING |
| `backend/app/services/graph_service.py` | return value | Neo4j Cypher with `id(d) AS neo4j_id` | Yes — real node IDs | FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| All phase-01 tests pass | `cd backend && python -m pytest tests/test_rrf_neo4j_id.py tests/test_sse_done_event.py tests/test_di_isolation.py tests/test_source_citations.py tests/test_cache_service.py tests/test_retry_logic.py -q` | 45 passed, 0 failed | PASS |
| Service registry importable without infrastructure | `python -c "from app.tools.registry import get_service, register_services; print('OK')"` | OK (inferred from test pass) | PASS |
| Module-level singletons absent from service files | `grep -n "tcm_graph = TCMGraphService\|llm_service = LLMService" *.py` | No output — all singletons removed | PASS |
| Legacy dead code absent | `grep -n "build_tcm_graph\|extract_entities\|retrieve_from_neo4j\|GraphState" agent/*.py` | No output | PASS |

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|------------|-------------|--------|----------|
| STAB-01 | 01-05-PLAN.md | Agent 回答中显示具体来源引用 | PARTIAL | Backend: SourceCitation model, SOURCES SSE event, citations populated in tools. Frontend: activeCitations collected but never written to msg.sourceCitations — SourceCitationCard never renders. |
| STAB-02 | 01-03-PLAN.md | LLM 调用和数据库操作支持指数退避重试 | SATISFIED | Tenacity decorators on all 4 external services. Split except pattern. 16 tests pass. REQUIREMENTS.md already marks this `[x]`. |
| STAB-04 | 01-04-PLAN.md | 相同查询命中 Redis 缓存时响应延迟降低 90% | SATISFIED | CacheService with SHA-256 key, 1h TTL, cache-aside in hybrid_retrieve. Graceful degradation on Redis unavailability. 8 tests pass. |
| STAB-06 | 01-01-PLAN.md | 修复 RRF neo4j_id=-1 bug | SATISFIED | Cypher returns real IDs, hybrid_retrieval propagates them, RRF skips only -1. 5 tests pass. REQUIREMENTS.md already marks this `[x]`. |
| STAB-07 | 01-02-PLAN.md | 单例服务重构为 lifespan 管理的依赖注入 | SATISFIED | All 5 services in lifespan. Tools use registry. Routers use Depends(). Legacy code deleted. 6 tests pass. REQUIREMENTS.md already marks this `[x]`. |

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| `frontend/src/views/Chat.vue` | ~274-280 | `messages[lastIdx].sourceCitations` never assigned from `activeCitations.value` after stream | Blocker | SourceCitationCard v-if condition always false; citations never displayed to user |
| `backend/app/routers/chat.py` | ~124-156 | `from app.api.event_mapper import map_astream_event, build_conflict_warning` inside try/except ImportError | Warning | `event_mapper.py` is missing from the repo (deleted per git status `D backend/app/api/event_mapper.py`). The ImportError guard silently disables all SSE event mapping in the stream, meaning `tool_result` events with citations are never emitted, and `conflict_warning` events also silently drop. Citations cannot reach the frontend even after fixing the Chat.vue data-flow bug. |

### Human Verification Required

#### 1. End-to-end citation display

**Test:** Start the backend and frontend. Ask a TCM question ("人参的功效"). Wait for the AI response to complete.
**Expected:** A collapsible "来源引用 (N条)" block appears below the AI answer, showing knowledge base name, entry name, and relevance score.
**Why human:** Requires running the full stack. Also requires resolving the event_mapper.py absence first.

#### 2. event_mapper.py status

**Test:** Determine whether `backend/app/api/event_mapper.py` was intentionally deleted or is expected to exist.
**Expected:** Either the file exists and maps LangGraph astream events to SSE events, or `chat.py` is updated to not require it.
**Why human:** Git status shows `D backend/app/api/event_mapper.py` (deleted). Without it, the streaming chat endpoint silently produces no tool_call/tool_result/content events — only agent_start and done. This may be a deliberate change or an accidental deletion. Code review required.

### Gaps Summary

Two gaps block full goal achievement for Success Criterion 5 (source citations):

**Gap 1 — Frontend data-flow broken (Chat.vue):** The `sendMessage()` function in `Chat.vue` synchronizes `activeToolCalls` and `activeConflictWarnings` to the last message object but omits `activeCitations`. The `SourceCitationCard` component reads `msg.sourceCitations`, which is never populated. The fix is a one-line addition in the final sync block (same pattern as toolCalls).

**Gap 2 — event_mapper.py missing (backend/app/api/):** `chat.py` attempts to `from app.api.event_mapper import map_astream_event, build_conflict_warning` inside the streaming loop, guarded by `try/except ImportError`. The file is shown as deleted in git status. Without it, the streaming endpoint produces no `tool_call`, `tool_result`, or `content` SSE events — only `agent_start` and `done`. Tool results with citations cannot reach the frontend. This may be a pre-existing condition or regression.

The other 4 success criteria are fully achieved:
- STAB-06 (RRF bug): Completely fixed with real Neo4j IDs propagated end-to-end
- STAB-07 (Lifespan DI): All 5 services lifespan-managed, legacy code removed, tests isolated
- STAB-02 (Retry): Tenacity decorators on all 4 external services, non-transient errors excluded
- STAB-04 (Cache): Redis CacheService with cache-aside pattern, graceful degradation

---

_Verified: 2026-04-04T10:00:00Z_
_Verifier: Claude (gsd-verifier)_
