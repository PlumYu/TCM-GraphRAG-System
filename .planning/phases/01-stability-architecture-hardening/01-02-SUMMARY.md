---
phase: 01-stability-architecture-hardening
plan: 02
subsystem: architecture
tags: [dependency-injection, fastapi-lifespan, service-registry, singleton-removal]

requires:
  - phase: 01-01
    provides: "Fixed RRF neo4j_id and SSE done event"
provides:
  - "Lifespan-managed DI for all 5 services (VectorService, TCMGraphService, LLMService, HybridRetrievalService, MemoryService)"
  - "Service registry (app.tools.registry) for agent tool service access"
  - "DI helper functions in deps.py for router Depends() injection"
  - "Legacy dead code removed (build_tcm_graph, tcm_agent, extract_entities, retrieve_from_neo4j, GraphState)"
affects: [01-03, 01-04, 01-05]

tech-stack:
  added: []
  patterns:
    - "Lifespan-managed DI via app.state.* for all services"
    - "Service registry pattern (tools/registry.py) for non-Depends contexts"
    - "Constructor injection for cross-service dependencies (HybridRetrievalService)"

key-files:
  created:
    - "backend/app/tools/registry.py"
    - "backend/tests/test_di_isolation.py"
  modified:
    - "backend/app/main.py"
    - "backend/app/deps.py"
    - "backend/app/tools/__init__.py"
    - "backend/app/services/hybrid_retrieval.py"
    - "backend/app/services/graph_service.py"
    - "backend/app/services/llm.py"
    - "backend/app/services/memory_service.py"
    - "backend/app/tools/drug_tools.py"
    - "backend/app/tools/retrieval_tools.py"
    - "backend/app/agent/graph.py"
    - "backend/app/agent/nodes.py"
    - "backend/app/agent/state.py"
    - "backend/app/routers/chat.py"
    - "backend/app/routers/graph.py"
    - "backend/app/routers/memory.py"
    - "backend/tests/conftest.py"
    - "backend/tests/test_drug_tools.py"
    - "backend/tests/test_retrieval_tools.py"
    - "backend/tests/test_llm_provider.py"

key-decisions:
  - "Created tools/registry.py to break circular import between tools/__init__.py and tool modules"
  - "Used constructor injection for HybridRetrievalService (accepts VectorService and TCMGraphService)"
  - "Removed GraphState and all legacy graph code (build_tcm_graph, tcm_agent, extract_entities, retrieve_from_neo4j)"

patterns-established:
  - "Service access in tools: from app.tools.registry import get_service; svc = get_service('name')"
  - "Service access in routers: Depends(get_graph_service) from deps.py"
  - "Service access in agent nodes: lazy import get_service inside function body"

requirements-completed: [STAB-07]

duration: 16min
completed: 2026-04-04
---

# Phase 01 Plan 02: Lifespan DI Summary

**All 5 services refactored from module-level singletons to FastAPI lifespan-managed DI with service registry for agent tools and Depends() for routers**

## Performance

- **Duration:** 16 min
- **Started:** 2026-04-04T01:04:24Z
- **Completed:** 2026-04-04T01:20:24Z
- **Tasks:** 2
- **Files modified:** 20

## Accomplishments
- All 5 services (VectorService, TCMGraphService, LLMService, HybridRetrievalService, MemoryService) initialized in lifespan, eliminating duplicate BGE model loading
- Module-level singletons removed from all service files; VectorService instantiated exactly once
- Legacy dead code deleted: build_tcm_graph, tcm_agent, extract_entities, retrieve_from_neo4j, GraphState, route_triage
- Tests run with mock services only -- 6 DI isolation tests + 19 tool/llm tests all passing without real DB/GPU

## Task Commits

Each task was committed atomically:

1. **Task 1: Create service registry, lifespan DI, and deps helpers** - `6615c87` (feat)
2. **Task 2: Migrate all consumers to use DI and delete legacy dead code** - `986809d` (feat)

## Files Created/Modified
- `backend/app/tools/registry.py` - Service registry module (register_services/get_service)
- `backend/app/main.py` - Extended lifespan with all 5 service initializations + register_services
- `backend/app/deps.py` - Added 5 DI helper functions (get_graph_service, etc.)
- `backend/app/services/hybrid_retrieval.py` - Constructor injection for VectorService + TCMGraphService
- `backend/app/services/graph_service.py` - Removed module-level tcm_graph singleton
- `backend/app/services/llm.py` - Removed module-level llm_service singleton
- `backend/app/services/memory_service.py` - Removed module-level memory_service singleton
- `backend/app/tools/drug_tools.py` - Migrated to get_service("graph_service")
- `backend/app/tools/retrieval_tools.py` - Migrated to get_service("hybrid_retrieval")
- `backend/app/agent/nodes.py` - Removed all module-level singleton imports, lazy service access
- `backend/app/agent/graph.py` - Deleted legacy build_tcm_graph, tcm_agent, route_triage
- `backend/app/agent/state.py` - Deleted GraphState TypedDict
- `backend/app/routers/chat.py` - Migrated to Depends(get_graph_service), fixed BaseModel import
- `backend/app/routers/graph.py` - Migrated to Depends(get_graph_service)
- `backend/app/routers/memory.py` - Migrated to Depends(get_memory_service)
- `backend/tests/conftest.py` - Added autouse mock_service_registry fixture
- `backend/tests/test_di_isolation.py` - 6 new tests proving DI isolation works
- `backend/tests/test_drug_tools.py` - Updated to use registry mocks instead of patch
- `backend/tests/test_retrieval_tools.py` - Updated to use registry mocks instead of patch
- `backend/tests/test_llm_provider.py` - Updated to verify no module-level singleton

## Decisions Made
- Created `tools/registry.py` as a separate module to avoid circular imports between `tools/__init__.py` (imports tool modules) and tool modules (import get_service). This is cleaner than deferred imports.
- Removed `GraphState` entirely since no code imports it after legacy graph deletion.
- Fixed missing `BaseModel` import in `chat.py` (pre-existing bug, Rule 1 auto-fix).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Created tools/registry.py to break circular import**
- **Found during:** Task 2 (consumer migration)
- **Issue:** `tools/__init__.py` imports `drug_tools`, which imports `get_service` from `tools` -- circular import at module level
- **Fix:** Extracted registry into `app/tools/registry.py`, all consumers import from there
- **Files modified:** `backend/app/tools/registry.py` (new), `backend/app/tools/__init__.py`
- **Verification:** `python -c "from app.tools import register_services, get_service"` succeeds
- **Committed in:** `986809d`

**2. [Rule 1 - Bug] Fixed missing BaseModel import in chat.py**
- **Found during:** Task 2 (router migration)
- **Issue:** `RenameSessionRequest(BaseModel)` used but `BaseModel` never imported
- **Fix:** Added `from pydantic import BaseModel` to imports
- **Files modified:** `backend/app/routers/chat.py`
- **Committed in:** `986809d`

**3. [Rule 1 - Bug] Updated test files for new DI pattern**
- **Found during:** Task 2 (test fixtures)
- **Issue:** `test_drug_tools.py` and `test_retrieval_tools.py` used `patch("...tcm_graph")` and `patch("...hybrid_retrieval")` targeting removed singletons
- **Fix:** Updated tests to use registry-based mocking via `register_services()`
- **Files modified:** `backend/tests/test_drug_tools.py`, `backend/tests/test_retrieval_tools.py`, `backend/tests/test_llm_provider.py`
- **Committed in:** `986809d`

---

**Total deviations:** 3 auto-fixed (1 blocking, 2 bugs)
**Impact on plan:** All auto-fixes necessary for correctness. The registry module is a minimal addition that follows the same pattern the plan intended. No scope creep.

## Issues Encountered
- 8 pre-existing test failures (conflict_guard using English drug names, memory_service TTL assertion bugs, prompts.py syntax error). Documented in `deferred-items.md`. None caused by our changes.

## Known Stubs
None - all DI paths are wired to real service instances in lifespan and mock instances in tests.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- DI foundation complete. All future services can follow the same lifespan -> registry -> Depends() pattern.
- Pre-existing test failures should be addressed in a future plan (documented in deferred-items.md).
- Agent graph imports cleanly without any infrastructure connections.

## Self-Check: PASSED

- All key files verified present: `registry.py`, `test_di_isolation.py`, `main.py`, `deps.py`
- All commits verified: `6615c87` (Task 1), `986809d` (Task 2)

---
*Phase: 01-stability-architecture-hardening*
*Completed: 2026-04-04*
