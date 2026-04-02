---
phase: 03-tools-hybrid-retrieval
plan: 02
subsystem: tools
tags: [langchain, rrf, hybrid-retrieval, async]
requires: [Phase 02 - VectorService, Plan 03-01]
provides: [get_constitution_profile, HybridRetrievalService, reciprocal_rank_fusion]
affects: [Phase 04 - Agent Tools Registry]
tech-stack:
  added: []
  patterns: [RRF algorithm, async @tool, singleton service]
key-files:
  created:
    - path: backend/app/tools/user_tools.py
      description: User constitution tool (TOOL-04)
    - path: backend/app/services/hybrid_retrieval.py
      description: HybridRetrievalService with RRF fusion
    - path: backend/app/services/rrf.py
      description: Pure RRF algorithm module
    - path: backend/tests/test_user_tools.py
      description: User tool tests (3 tests)
    - path: backend/tests/test_hybrid_retrieval.py
      description: RRF algorithm tests (6 tests)
  modified: []
key-decisions:
  - decision: RRF algorithm extracted to pure module (rrf.py)
    rationale: Avoids service initialization during test imports
  - decision: RRF_K = 60 (empirically validated per RESEARCH.md)
    rationale: Standard value for Reciprocal Rank Fusion
  - decision: get_constitution_profile is async tool
    rationale: Tortoise ORM requires async database access
requirements-completed: [TOOL-04, RETR-03]
duration: 5 min
completed: 2026-04-02T13:10:00Z
---

# Phase 03 Plan 02: User Tool + Hybrid Retrieval Summary

Implemented user constitution tool (TOOL-04) and HybridRetrievalService with RRF algorithm (RETR-03). The service merges vector and graph search results using Reciprocal Rank Fusion with source annotation.

## What Was Built

- **User tool** (`backend/app/tools/user_tools.py`):
  - `get_constitution_profile`: async @tool for user TCM constitution lookup

- **RRF algorithm** (`backend/app/services/rrf.py`):
  - Pure function `reciprocal_rank_fusion(vector_results, graph_results, k=60)`
  - RRF formula: score(d) = sum(1/(k + rank_i(d)))
  - Source annotation: vector/graph/both

- **HybridRetrievalService** (`backend/app/services/hybrid_retrieval.py`):
  - `hybrid_retrieve(query)` - combines VectorService + TCMGraphService via RRF
  - Returns HybridSearchResponse with ranked results

- **Tests**: 9 tests pass (3 user tool + 6 RRF algorithm)

## Files Modified

| File | Changes |
|------|---------|
| backend/app/tools/user_tools.py | Created with async @tool |
| backend/app/services/rrf.py | Created pure RRF module |
| backend/app/services/hybrid_retrieval.py | Created with HybridRetrievalService |
| backend/tests/test_user_tools.py | Created with 3 async tests |
| backend/tests/test_hybrid_retrieval.py | Created with 6 RRF tests |

## Deviations from Plan

- RRF algorithm extracted to separate pure module to avoid service initialization during test imports

## Next Steps

Ready for Plan 03-03: Retrieval tool + Registry (TOOL-05, TOOL-06)