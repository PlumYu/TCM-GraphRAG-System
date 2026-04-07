---
phase: 07-performance
plan: 01
subsystem: database
tags: [neo4j, async, asyncgraphdatabase, performance, event-loop]

# Dependency graph
requires:
  - phase: 06-security
    provides: "Stable codebase with security hardening"
provides:
  - "Async Neo4j driver (AsyncGraphDatabase) for non-blocking event loop"
  - "All 7 TCMGraphService methods are async def"
  - "All 8 downstream callers use await"
  - "Async test mocking infrastructure (AsyncMock, AsyncIterableResult)"
affects: [07-02, hybrid-retrieval, agent-tools]

# Tech tracking
tech-stack:
  added: [neo4j.AsyncGraphDatabase]
  patterns: ["async with driver.session() for Neo4j queries", "AsyncIterableResult test helper for mock async Neo4j results"]

key-files:
  created: []
  modified:
    - backend/app/services/graph_service.py
    - backend/app/main.py
    - backend/app/services/drug_management_service.py
    - backend/app/tools/drug_tools.py
    - backend/app/tools/retrieval_tools.py
    - backend/app/tools/image_tools.py
    - backend/app/routers/graph.py
    - backend/app/services/hybrid_retrieval.py
    - backend/app/routers/chat.py
    - backend/tests/test_retry_logic.py
    - backend/tests/test_drug_tools.py
    - backend/tests/conftest.py
    - backend/tests/fixtures/mock_services.py

key-decisions:
  - "In-place migration of TCMGraphService (no new class), tenacity retry decorator unchanged (natively supports async)"
  - "AsyncGraphDatabase.driver() is synchronous (returns AsyncDriver), no await needed in __init__"
  - "get_drug_details split .single() chain into two-step: result = await session.run(...) then record = await result.single()"
  - "Dead tcm_graph singleton import in chat.py replaced with get_service DI pattern"
  - "find_drugs_by_symptom return type fix in non-streaming endpoint (list[dict] not list[str])"

patterns-established:
  - "Async Neo4j pattern: async with self.driver.session() as session, await session.run(), async for record in result"
  - "AsyncIterableResult: reusable test helper for mocking Neo4j async query results"

requirements-completed: [PERF-01]

# Metrics
duration: 36min
completed: 2026-04-07
---

# Phase 07 Plan 01: Neo4j Async Driver Migration Summary

**Neo4j sync GraphDatabase migrated to AsyncGraphDatabase with all 7 methods async, 8 downstream callers updated, and 21 tests passing with async mocking**

## Performance

- **Duration:** 36 min
- **Started:** 2026-04-07T08:15:49Z
- **Completed:** 2026-04-07T08:51:49Z
- **Tasks:** 3
- **Files modified:** 13

## Accomplishments
- Eliminated event loop blocking on all Neo4j queries by migrating from sync GraphDatabase to AsyncGraphDatabase
- Updated all 8 downstream callers (3 drug tools, 2 retrieval tools, 1 image tool, 1 graph router, 1 hybrid retrieval service) to use await
- Removed run_in_executor workaround from graph router (now direct await)
- Eliminated dead tcm_graph singleton import from chat.py, replaced with DI-based get_service
- Fixed find_drugs_by_symptom return format bug in non-streaming chat endpoint (was joining dicts as strings)
- Migrated all Neo4j-related tests to async mocking with AsyncMock and AsyncIterableResult helper

## Task Commits

Each task was committed atomically:

1. **Task 1: Migrate graph_service.py to async + update main.py + fix DrugManagementService** - `d679117` (feat)
2. **Task 2: Update all downstream callers to await async graph_service methods** - `2f8a2b4` (feat)
3. **Task 3: Migrate Neo4j-related tests to async mocking** - `5449eba` (test)

## Files Created/Modified
- `backend/app/services/graph_service.py` - AsyncGraphDatabase driver, all 7 methods async def
- `backend/app/main.py` - await graph_service.close() in lifespan shutdown
- `backend/app/services/drug_management_service.py` - async with for all 3 direct driver.session() calls
- `backend/app/tools/drug_tools.py` - 3 tool functions converted to async def with await
- `backend/app/tools/retrieval_tools.py` - Added await to get_reasoning_path and find_formulas_by_symptoms
- `backend/app/tools/image_tools.py` - Added await to get_drug_details call
- `backend/app/routers/graph.py` - Removed run_in_executor, direct await, removed asyncio/functools imports
- `backend/app/services/hybrid_retrieval.py` - Added await to find_drugs_by_symptom call
- `backend/app/routers/chat.py` - Replaced tcm_graph with get_service DI, all calls use await, fixed return format
- `backend/tests/test_retry_logic.py` - 5 Neo4j tests converted to async with AsyncMock
- `backend/tests/test_drug_tools.py` - 5 tests converted to async with ainvoke
- `backend/tests/conftest.py` - mock_graph changed to AsyncMock
- `backend/tests/fixtures/mock_services.py` - mock_graph_service changed to AsyncMock

## Decisions Made
- In-place migration of TCMGraphService rather than creating a parallel async class -- tenacity's retry decorator natively supports async coroutines, so no wrapper needed
- AsyncGraphDatabase.driver() returns an AsyncDriver synchronously, so TCMGraphService.__init__ does NOT need to be async
- Split get_drug_details `.single()` chain into two steps (`result = await session.run(...)` then `record = await result.single()`) per neo4j async driver requirements
- Replaced dead `tcm_graph` singleton import in chat.py with `get_service("graph_service")` DI pattern
- Fixed `find_drugs_by_symptom` return format in non-streaming endpoint: method returns `list[dict]` not `list[str]`, so join expression updated to `d["drug_name"] for d in drugs`

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Fixed find_drugs_by_symptom return format in chat.py**
- **Found during:** Task 2 (updating chat.py)
- **Issue:** Non-streaming endpoint joined `drugs` as strings but `find_drugs_by_symptom` returns `list[dict[str, str | int]]` not `list[str]`
- **Fix:** Changed `', '.join(drugs)` to `', '.join(d["drug_name"] for d in drugs)`
- **Files modified:** backend/app/routers/chat.py
- **Verification:** Code review confirms correct dict access pattern
- **Committed in:** 2f8a2b4 (Task 2 commit)

---

**Total deviations:** 1 auto-fixed (1 bug fix)
**Impact on plan:** Bug fix necessary for correctness. No scope creep.

## Issues Encountered
None

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- Neo4j driver fully async, ready for concurrent request throughput improvements
- All downstream callers updated, no sync Neo4j calls remain in codebase
- Test infrastructure migrated to async mocking, ready for Plan 02 (N+1 query fix, additional tests)

## Self-Check: PASSED

- All 13 modified files exist on disk
- All 3 task commits verified (d679117, 2f8a2b4, 5449eba)
- All 21 tests pass (test_retry_logic + test_drug_tools)

---
*Phase: 07-performance*
*Completed: 2026-04-07*
