---
phase: 02-retrieval-quality-observability
plan: 02
subsystem: graph-expansion
tags: [neo4j, knowledge-graph, cypher, tcm-domain]
dependency_graph:
  requires: []
  provides: [get_reasoning_path, find_formulas_by_symptoms, graph-seed-data]
  affects: [hybrid_retrieval, agent-tools]
tech_stack:
  added: []
  patterns: [5-hop-cypher-traversal, constitution-filtering, MERGE-idempotent-import]
key_files:
  created:
    - backend/scripts/data/syndrome_types.json
    - backend/scripts/data/treatment_methods.json
    - backend/scripts/data/formulas.json
    - backend/scripts/data/constitutions.json
    - backend/scripts/import_graph_expansion.py
    - backend/tests/test_graph_expansion.py
  modified:
    - backend/app/services/graph_service.py
    - backend/app/core/config.py
decisions:
  - "D-09: 5-hop fixed chain Cypher for deterministic reasoning path traversal"
  - "D-10: Symptom->Syndrome->Treatment->Formula matching with collect(DISTINCT)"
  - "D-11: Constitution-based filtering via CONTRAINDICATED_FOR relationship"
metrics:
  duration: 1m
  completed: "2026-04-04T18:05:00Z"
  tasks: 2
  files: 8
---

# Phase 02 Plan 02: Graph Knowledge Expansion Summary

Neo4j knowledge graph expanded with 4 new node types and 5 new relationship types; two new TCMGraphService methods provide 5-hop reasoning path traversal and constitution-aware formula recommendation.

## What Was Done

### Task 1: Seed data files and import script (cherry-picked from previous executor)

Created 4 JSON seed data files with authentic TCM domain content:
- `syndrome_types.json`: 20 common TCM syndrome types (qi/blood/yin/yang deficiency, phlegm-dampness, etc.)
- `treatment_methods.json`: Treatment methods mapped to syndromes via APPLIES relationship
- `formulas.json`: 20 classical formulas (Si Jun Zi Tang, Si Wu Tang, etc.) with drug compositions
- `constitutions.json`: 9 TCM constitutional types with contraindicated drugs

Created `import_graph_expansion.py` following `import_risk_data.py` pattern with MERGE-based idempotent import.

### Task 2: Graph service methods (GREEN phase)

Added two new methods to `TCMGraphService`:

1. **`get_reasoning_path(symptom: str) -> list[dict]`** -- 5-hop chain Cypher query traversing `Symptom->SyndromeType->TreatmentMethod->Formula->Drug` paths. Returns structured dicts with all five path segments.

2. **`find_formulas_by_symptoms(symptoms: list[str], constitution: str | None) -> list[dict]`** -- Matches symptoms to formulas via syndrome/treatment chain. When constitution is provided, filters out formulas containing drugs with CONTRAINDICATED_FOR relationships to the given constitution.

Both methods follow the existing split-except pattern (transient errors re-raised for tenacity, non-transient caught with structured logging) and have `@_neo4j_retry` decorator.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Config alignment with zhq_dev**
- **Found during:** Task 2
- **Issue:** Worktree had old config.py without Neo4j settings fields; `from app.core.config import settings` failed during import
- **Fix:** Checked out zhq_dev version of config.py with all required settings fields
- **Files modified:** backend/app/core/config.py

**2. [Rule 3 - Blocking] Test fixture mock strategy**
- **Found during:** Task 2
- **Issue:** `patch("app.services.graph_service.settings")` triggered module import before mock was applied, causing pydantic ValidationError
- **Fix:** Used `patch.dict(sys.modules)` to mock `app.core.config` module before importing `graph_service`, and `patch.object(TCMGraphService, "__init__")` to bypass driver initialization
- **Files modified:** backend/tests/test_graph_expansion.py

## Verification Results

- All 5 tests pass: `pytest tests/test_graph_expansion.py -v` (5 passed in 1.70s)
- All 4 JSON files valid (json.load succeeds)
- Import script syntax valid (ast.parse succeeds)
- 20 syndrome types, 20 formulas, 9 constitutions in seed data
- Both methods have `@_neo4j_retry` decorator (6 total in file)
- Both methods follow split-except pattern
- Cypher queries contain INDICATES, APPLIES, PRESCRIBES, COMPOSED_OF, CONTRAINDICATED_FOR

## Commits

| Commit | Message | Files |
|--------|---------|-------|
| 28bb929 | feat(02-02): add graph expansion seed data and import script | 5 created |
| 71fe689 | test(02-02): add failing tests for graph expansion methods | 1 created |
| 60f62ab | feat(02-02): add reasoning path and formula query methods | 3 modified |

## Self-Check: PASSED

- All 8 key files exist on disk
- All 3 commits found in git history (28bb929, 71fe689, 60f62ab)
