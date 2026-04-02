---
phase: 03-tools-hybrid-retrieval
plan: 01
subsystem: tools
tags: [langchain, pydantic, tools]
requires: []
provides: [search_drug_by_name, search_drugs_by_symptom, check_drug_conflicts, response_models]
affects: []
tech-stack:
  added: [langchain-core]
  patterns: [langchain @tool decorator, pydantic models]
key-files:
  created:
    - path: backend/app/tools/responses.py
      description: Pydantic response models for all tools
    - path: backend/app/tools/drug_tools.py
      description: Drug tools with @tool decorator
  modified:
    - path: backend/tests/test_responses.py
      description: Response model validation tests
    - path: backend/tests/test_drug_tools.py
      description: Drug tool tests with mocks
key-decisions:
  - decision: neo4j_id placeholder (-1) until Neo4j query updated to return node IDs
    rationale: Current get_drug_details does not return Neo4j internal ID
  - decision: Constitution filtering placeholder (always returns constitution_safe=True)
    rationale: Neo4j lacks CONTRAINDICATED_FOR relationships for constitutions
  - decision: Conflict severity mapping from existing type field (禁忌→CRITICAL, 慎用→WARNING, 注意→INFO)
    rationale: Mapping existing Neo4j conflict types to severity enum
requirements-completed: [RETR-04, TOOL-01, TOOL-02, TOOL-03]
duration: 3 min
completed: 2026-04-02T12:50:00Z
---

# Phase 03 Plan 01: Response Models + Drug Tools Summary

Implemented Pydantic response models and LangChain @tool functions for drug-related operations. All tools return structured Pydantic models with neo4j_id field, never None.

## What Was Built

- **Response models** (`backend/app/tools/responses.py`):
  - DrugDetailResponse, DrugSummary, DrugsListResponse
  - ConflictInfo, ConflictCheckResponse
  - HybridSearchResult, HybridSearchResponse
  - ConstitutionProfileResponse

- **Drug tools** (`backend/app/tools/drug_tools.py`):
  - `search_drug_by_name`: TOOL-01 - drug lookup by Chinese name
  - `search_drugs_by_symptom`: TOOL-02 - symptom-based drug search
  - `check_drug_conflicts`: TOOL-03 - 十八反/十九畏 conflict detection

- **Tests**: 10 tests pass (5 response model + 5 drug tool tests)

## Files Modified

| File | Changes |
|------|---------|
| backend/app/tools/responses.py | Created with 8 Pydantic models |
| backend/app/tools/drug_tools.py | Created with 3 @tool functions |
| backend/tests/test_responses.py | Fixed HybridSearchResult source field |
| backend/tests/test_drug_tools.py | Tests already implemented |

## Deviations from Plan

- neo4j_id uses placeholder -1 (Neo4j queries don't return node IDs yet)
- Constitution filtering is placeholder (Neo4j lacks CONTRAINDICATED_FOR relationships)

## Next Steps

Ready for Plan 03-02: User tool + HybridRetrievalService