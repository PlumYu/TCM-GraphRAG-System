---
phase: 03-tools-hybrid-retrieval
plan: 01
subsystem: tools
tags: [langchain, pydantic, tools, response-models, tdd]
requires: [Phase 02 - VectorService]
provides: [DrugDetailResponse, DrugsListResponse, ConflictCheckResponse, search_drug_by_name, search_drugs_by_symptom, check_drug_conflicts]
affects: [Phase 04 - Agent Tools Registry]
tech-stack:
  added:
    - langchain-core @tool decorator
    - Pydantic BaseModel response models
  patterns:
    - TDD (RED-GREEN-REFACTOR)
    - Empty model pattern (D-03)
    - neo4j_id traceability field (D-02)
key-files:
  created:
    - backend/app/tools/__init__.py
    - backend/app/tools/responses.py
    - backend/app/tools/drug_tools.py
    - backend/tests/test_responses.py
    - backend/tests/test_drug_tools.py
  modified:
    - backend/pyproject.toml (pytest markers)
key-decisions:
  - decision: HybridSearchResult neo4j_id default=-1 for optional field
    rationale: Pydantic validation requires explicit default for optional fields
  - decision: LangChain @tool decorator for all tool functions
    rationale: Standard LangChain pattern for Agent consumption
  - decision: pytest markers registered (unit, integration)
    rationale: Avoid pytest unknown mark warnings
  - decision: neo4j_id placeholder (-1) until Neo4j query updated to return node IDs
    rationale: Current get_drug_details does not return Neo4j internal ID
  - decision: Constitution filtering placeholder (always returns constitution_safe=True)
    rationale: Neo4j lacks CONTRAINDICATED_FOR relationships for constitutions
  - decision: Conflict severity mapping from existing type field (禁忌→CRITICAL, 慎用→WARNING, 注意→INFO)
    rationale: Mapping existing Neo4j conflict types to severity enum
requirements-completed: [RETR-04, TOOL-01, TOOL-02, TOOL-03]
duration: 8 min
completed: 2026-04-02T12:49:00Z
---

# Phase 03 Plan 01: Response Models + Drug Tools Summary

Implemented Pydantic response models with neo4j_id traceability and LangChain @tool functions for drug search, symptom-based filtering, and conflict detection. All tools return structured Pydantic models, never None per D-03 pattern.

## What Was Built

- **Response models** (`backend/app/tools/responses.py`):
  - DrugDetailResponse, DrugSummary, DrugsListResponse
  - ConflictInfo, ConflictCheckResponse
  - HybridSearchResult, HybridSearchResponse
  - ConstitutionProfileResponse
  - All models have neo4j_id field (RETR-04)

- **Drug tools** (`backend/app/tools/drug_tools.py`):
  - `search_drug_by_name`: TOOL-01 - drug lookup by Chinese name
  - `search_drugs_by_symptom`: TOOL-02 - symptom-based drug search with constitution filter placeholder
  - `check_drug_conflicts`: TOOL-03 - 十八反/十九畏 conflict detection with severity mapping

- **Tests**: 10 tests pass (5 response model + 5 drug tool tests)
  - test_responses.py: Validates RETR-04, D-01, D-03, D-04
  - test_drug_tools.py: Mock-based unit tests with patch fixture

## Files Modified

| File | Changes |
|------|---------|
| backend/app/tools/__init__.py | Created (empty package init) |
| backend/app/tools/responses.py | Created with 8 Pydantic models |
| backend/app/tools/drug_tools.py | Created with 3 @tool functions |
| backend/tests/test_responses.py | Created with 5 unit tests |
| backend/tests/test_drug_tools.py | Created with 5 mock-based tests |
| backend/pyproject.toml | Added pytest markers (unit, integration) |

## Commits

| Hash | Message |
|------|---------|
| 1c8521c | test(03-01): add response models with neo4j_id field |
| a51b1aa | feat(03-01): implement drug tools with @tool decorator |
| 5b99ee6 | test(03-01): complete response model and tool tests |

## Deviations from Plan

None - plan executed exactly as written.

## Known Stubs

1. **neo4j_id placeholder (-1)**: TCMGraphService.get_drug_details does not return Neo4j node IDs yet. Requires Neo4j query update in future plan.
2. **Constitution filtering placeholder**: Neo4j lacks CONTRAINDICATED_FOR relationships for constitution compatibility. Returns all drugs unfiltered.

## Verification

```bash
# Run all tests
cd backend && python -m pytest tests/test_responses.py tests/test_drug_tools.py -v
# Result: 10 passed, 1 warning

# Verify imports
python -c "from app.tools.drug_tools import search_drug_by_name, search_drugs_by_symptom, check_drug_conflicts"
# Result: OK
```

## Self-Check: PASSED

- backend/app/tools/__init__.py exists
- backend/app/tools/responses.py exists
- backend/app/tools/drug_tools.py exists
- backend/tests/test_responses.py exists
- backend/tests/test_drug_tools.py exists
- All commits verified in git log

## Next Steps

Ready for Plan 03-02: User tool + HybridRetrievalService