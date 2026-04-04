---
phase: 01-stability-architecture-hardening
plan: 01
subsystem: backend/services, backend/routers
tags: [bugfix, rrf, sse, neo4j, streaming]
dependency_graph:
  requires: []
  provides: [real-neo4j-ids, reliable-sse-done]
  affects: [hybrid-retrieval, drug-tools, chat-streaming]
tech_stack:
  added: []
  patterns: [done_sent-flag-pattern]
key_files:
  created:
    - backend/tests/test_rrf_neo4j_id.py
    - backend/tests/test_sse_done_event.py
  modified:
    - backend/app/services/graph_service.py
    - backend/app/services/hybrid_retrieval.py
    - backend/app/tools/drug_tools.py
    - backend/app/routers/chat.py
    - backend/tests/test_drug_tools.py
    - backend/tests/fixtures/mock_services.py
decisions:
  - "Use id(d) in Cypher to get real Neo4j internal node IDs"
  - "Keep -1 skip logic in RRF for backward compat (only skip -1, not other negatives)"
  - "Use done_sent flag pattern instead of try/else for done event reliability"
metrics:
  duration: 452s
  completed: "2026-04-04T00:53:00Z"
  tasks: 2
  files_modified: 8
  files_created: 2
  tests_added: 8
  tests_total_passing: 98
---

# Phase 01 Plan 01: Fix RRF neo4j_id and SSE done event bugs Summary

Fixed the two most critical bugs in the system: RRF silently dropping all graph retrieval results due to hardcoded neo4j_id=-1, and SSE done event only sent on success path leaving frontend hanging on errors.

## Task Results

| Task | Name | Commits | Status |
|------|------|---------|--------|
| 1 | Fix RRF neo4j_id=-1 bug | 7083baa (RED), 61099ec (GREEN) | Done |
| 2 | Fix SSE done event bug | 80f020d | Done |

## What Changed

### Task 1: RRF neo4j_id=-1 bug

**Root cause:** `graph_service.find_drugs_by_symptom()` returned plain string lists (`["人参", "黄芪"]`), then `hybrid_retrieval.py` created graph result dicts with hardcoded `neo4j_id: -1`. The RRF algorithm correctly skips `-1` IDs as invalid, so all graph results were silently dropped from fusion output. "Hybrid" retrieval was vector-only.

**Fix chain:**
1. `graph_service.py`: Added `id(d) AS neo4j_id` to both `find_drugs_by_symptom` and `get_drug_details` Cypher queries. Changed return types from `list[str]` to `list[dict[str, str | int]]` and from `dict` to `dict` with `neo4j_id` key.
2. `hybrid_retrieval.py`: Changed from `"neo4j_id": -1` placeholder to `item["neo4j_id"]` from real Cypher results.
3. `drug_tools.py`: Updated both `search_drug_by_name` and `search_drugs_by_symptom` to use real `neo4j_id` from graph service instead of hardcoded `-1`.
4. `chat.py`: Adapted non-streaming path to handle new dict return format from `find_drugs_by_symptom`.

### Task 2: SSE done event bug

**Root cause:** The `event_generator()` in `chat.py` used a `try/except/else/finally` pattern where the `done` event was only emitted in the `else` block (success path). On exception, only `error` event was sent -- no `done`. Frontend stayed in loading state forever.

**Fix:** Replaced `else` block with `done_sent` flag pattern:
- `done_sent = False` before try
- On exception: emit ERROR then DONE (with `error: True`), set `done_sent = True`
- In finally: emit DONE only `if not done_sent` (covers success path)

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Fixed non-streaming chat path for new return format**
- **Found during:** Task 1
- **Issue:** `chat.py` non-streaming endpoint called `find_drugs_by_symptom()` and used `', '.join(drugs)` which would break with the new dict return format
- **Fix:** Changed to extract `drug_name` from dicts before joining
- **Files modified:** `backend/app/routers/chat.py`
- **Commit:** 61099ec

**2. [Rule 3 - Blocking] Updated existing test mocks**
- **Found during:** Task 1
- **Issue:** `test_drug_tools.py` and `mock_services.py` mocked `find_drugs_by_symptom` returning strings; `test_search_drug_by_name` mocked `get_drug_details` without `neo4j_id`
- **Fix:** Updated all mocks to match new return signatures
- **Files modified:** `backend/tests/test_drug_tools.py`, `backend/tests/fixtures/mock_services.py`
- **Commit:** 61099ec

## Verification Results

- `pytest tests/test_rrf_neo4j_id.py -v`: 5/5 passed
- `pytest tests/test_sse_done_event.py -v`: 3/3 passed
- `pytest tests/ --ignore=test_embedding_benchmark.py --ignore=test_conflict_guard.py --ignore=test_react_integration.py`: 90 passed, 1 failed (pre-existing: test_sse_stream needs OPENAI_API_KEY)
- `ruff check` on modified services: only pre-existing warnings (long Chinese comment lines)

## Known Stubs

None. All changes are wired to real data sources.

## Self-Check: PASSED
