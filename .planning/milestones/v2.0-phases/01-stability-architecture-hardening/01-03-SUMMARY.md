---
phase: 01-stability-architecture-hardening
plan: 03
subsystem: services
tags: [tenacity, retry, exponential-backoff, resilience, neo4j, qdrant, llm, mem0]

# Dependency graph
requires:
  - phase: 01-02
    provides: DI-managed service singletons with lifespan management
provides:
  - tenacity retry decorators on all 4 external service classes
  - _neo4j_retry, _qdrant_retry, _llm_retry, _mem0_retry reusable decorators
  - _is_retryable_llm_error predicate for HTTP status-aware LLM retry
  - split except blocks pattern for transient vs non-transient error handling
affects: [01-04, 01-05]

# Tech tracking
tech-stack:
  added: [tenacity>=9.0.0]
  patterns: [retry-with-exponential-backoff, split-except-for-transient-errors, before-sleep-log-warning]

key-files:
  modified:
    - backend/app/services/graph_service.py
    - backend/app/services/vector_service.py
    - backend/app/services/llm.py
    - backend/app/services/memory_service.py
    - backend/pyproject.toml
  created:
    - backend/tests/test_retry_logic.py

key-decisions:
  - "Do not apply retry to async generator (stream method) -- tenacity does not support async generators"
  - "Qdrant retry tests use standalone decorated function instead of importing VectorService (conftest mocks the module)"
  - "embed_texts and embed_query not retried -- they are local GPU operations, not network I/O"

patterns-established:
  - "Split except pattern: catch transient errors first with bare raise, then catch-all for non-transient"
  - "Reusable module-level retry decorator (e.g., _neo4j_retry) to avoid repeating config per method"
  - "before_sleep_log(logger, WARNING) for structured retry logging"

requirements-completed: [STAB-02]

# Metrics
duration: 17min
completed: 2026-04-04
---

# Phase 01 Plan 03: Retry Logic Summary

**Tenacity retry with exponential backoff on all 4 external services (Neo4j, Qdrant, LLM, Mem0) with 16 passing tests**

## Performance

- **Duration:** 17 min
- **Started:** 2026-04-04T01:32:37Z
- **Completed:** 2026-04-04T01:49:43Z
- **Tasks:** 2
- **Files modified:** 7

## Accomplishments
- All 4 external service classes (TCMGraphService, VectorService, LLMService, MemoryService) decorated with tenacity retry
- Retry policy: 3 attempts, exponential backoff 0.5s -> 1s -> 2s, WARNING-level structured logs
- Non-transient errors bypass retry via split except pattern (e.g., ClientError, 401 HTTP)
- 16 tests covering transient retry, non-transient skip, max exhaustion, and log verification

## Task Commits

Each task was committed atomically:

1. **Task 1: Install tenacity and add retry decorators** - `8a24e38` (feat)
2. **Task 2: Write tests for retry behavior** - `58a7e4c` (test)

## Files Created/Modified
- `backend/pyproject.toml` - Added tenacity>=9.0.0 dependency
- `backend/uv.lock` - Updated lockfile
- `backend/app/services/graph_service.py` - _neo4j_retry on 4 methods, split except blocks
- `backend/app/services/vector_service.py` - _qdrant_retry on 4 network methods
- `backend/app/services/llm.py` - _llm_retry on call(), _is_retryable_llm_error predicate
- `backend/app/services/memory_service.py` - _mem0_retry on 5 async methods, split except blocks
- `backend/tests/test_retry_logic.py` - 16 tests across all 4 services

## Decisions Made
- Did not apply retry to LLMService.stream() -- tenacity does not support async generators; the streaming path has its own error handling in the chat router's event loop
- Qdrant retry tests use standalone decorated function rather than importing VectorService because conftest.py mocks the module in sys.modules to avoid CUDA initialization
- embed_texts/embed_query excluded from retry -- they run on local GPU, not network I/O

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Fixed line-too-long comment in graph_service.py**
- **Found during:** Task 1
- **Issue:** Chinese comment exceeded 88-char line length limit
- **Fix:** Shortened the comment text
- **Files modified:** backend/app/services/graph_service.py
- **Committed in:** 8a24e38

**2. [Rule 3 - Blocking] Fixed Qdrant test approach due to conftest module mock**
- **Found during:** Task 2
- **Issue:** conftest.py replaces `app.services.vector_service` with MagicMock in sys.modules, breaking `VectorService.__new__()` 
- **Fix:** Rewrote Qdrant tests to construct retry decorator directly and test on standalone functions
- **Files modified:** backend/tests/test_retry_logic.py
- **Committed in:** 58a7e4c

---

**Total deviations:** 2 auto-fixed (1 bug, 1 blocking)
**Impact on plan:** Both fixes necessary for correctness. No scope creep.

## Issues Encountered
- uv install took several minutes downloading torch (109MB) in the worktree venv. Worked around by installing tenacity directly via `uv pip install` while waiting.

## User Setup Required
None - no external service configuration required.

## Known Stubs
None - all retry decorators are fully wired to real service methods.

## Next Phase Readiness
- All external services now resilient to transient failures
- Ready for Plan 04 (likely further stability work)
- Pre-existing lint error in rrf.py (line too long) noted but out of scope

---
*Phase: 01-stability-architecture-hardening*
*Completed: 2026-04-04*

## Self-Check: PASSED

- All 7 key files: FOUND
- Commit 8a24e38 (Task 1): FOUND
- Commit 58a7e4c (Task 2): FOUND
