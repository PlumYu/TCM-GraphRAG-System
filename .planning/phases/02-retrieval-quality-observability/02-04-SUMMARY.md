---
phase: 02-retrieval-quality-observability
plan: 04
subsystem: tools
tags: [langchain, pydantic, neo4j, reasoning-path, formula, constitution]

requires:
  - phase: 02-02
    provides: "get_reasoning_path() and find_formulas_by_symptoms() in graph_service"
provides:
  - "get_reasoning_path agent tool (GRPH-01)"
  - "find_formulas agent tool (GRPH-02)"
  - "ReasoningPathResponse and FormulaRecommendationResponse Pydantic models"
  - "Real constitution filtering via CONTRAINDICATED_FOR in search_drugs_by_symptom"
affects: [agent-graph, prompts, frontend-tool-display]

tech-stack:
  added: []
  patterns:
    - "Graph service methods wrapped as async @tool functions with typed Pydantic responses"
    - "Constitution filtering via explicit tool parameter (no AgentState access)"

key-files:
  created:
    - backend/tests/test_reasoning_path_tools.py
  modified:
    - backend/app/tools/responses.py
    - backend/app/tools/retrieval_tools.py
    - backend/app/tools/__init__.py
    - backend/app/tools/drug_tools.py
    - backend/app/services/graph_service.py
    - backend/tests/test_tools_registry.py

key-decisions:
  - "D-11 constitution filtering uses user_constitutions tool parameter -- no AgentState access needed"
  - "get_contraindicated_drugs_for_constitution returns set[str] for O(1) membership test"

patterns-established:
  - "Graph service -> tool wrapper -> Pydantic response: standard 3-layer pattern for all graph tools"

requirements-completed: [GRPH-01, GRPH-02]

duration: 5min
completed: 2026-04-04
---

# Phase 02 Plan 04: Reasoning Path & Formula Tools Summary

**Two new agent tools (get_reasoning_path, find_formulas) exposing 5-hop graph traversal and constitution-aware formula recommendations via typed Pydantic responses**

## Performance

- **Duration:** 5 min
- **Started:** 2026-04-04T18:27:18Z
- **Completed:** 2026-04-04T18:32:28Z
- **Tasks:** 2
- **Files modified:** 7

## Accomplishments
- Created get_reasoning_path tool wrapping 5-hop Cypher chain query (symptom->syndrome->treatment->formula->drugs)
- Created find_formulas tool with optional constitution-based filtering via CONTRAINDICATED_FOR
- Replaced hardcoded constitution_safe=True placeholder with real Neo4j CONTRAINDICATED_FOR queries
- Registered 7 total tools in ALL_TOOLS (was 5)

## Task Commits

Each task was committed atomically:

1. **Task 1: Create response models and tool functions** - `59f8b63` (feat)
2. **Task 2: Update constitution filtering with CONTRAINDICATED_FOR** - `bc880de` (feat)

## Files Created/Modified
- `backend/app/tools/responses.py` - Added ReasoningPathEntry, ReasoningPathResponse, FormulaEntry, FormulaRecommendationResponse
- `backend/app/tools/retrieval_tools.py` - Added get_reasoning_path and find_formulas tool functions
- `backend/app/tools/__init__.py` - Registered 2 new tools in ALL_TOOLS
- `backend/app/tools/drug_tools.py` - Replaced constitution_safe placeholder with CONTRAINDICATED_FOR query
- `backend/app/services/graph_service.py` - Added get_contraindicated_drugs_for_constitution()
- `backend/tests/test_reasoning_path_tools.py` - 5 tests for new tools
- `backend/tests/test_tools_registry.py` - Updated expectations for 7 tools

## Decisions Made
- Constitution filtering uses the existing `user_constitutions` tool parameter (LLM agent passes it from user profile context). No AgentState access needed -- LangGraph @tool functions cannot access state directly.
- `get_contraindicated_drugs_for_constitution` returns `set[str]` for efficient O(1) membership checks when filtering drug lists.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Updated test_tools_registry.py expectations**
- **Found during:** Task 1 (tool registration)
- **Issue:** Existing registry tests hardcoded ALL_TOOLS count as 5, now 7
- **Fix:** Updated test assertions and expected_order to include get_reasoning_path and find_formulas
- **Files modified:** backend/tests/test_tools_registry.py
- **Verification:** All 16 tests pass
- **Committed in:** 59f8b63 (Task 1 commit)

---

**Total deviations:** 1 auto-fixed (1 blocking)
**Impact on plan:** Necessary update to existing test expectations. No scope creep.

## Issues Encountered
None

## User Setup Required
None - no external service configuration required.

## Known Stubs
None - all tool functions are fully wired to graph_service methods.

## Next Phase Readiness
- All 7 agent tools registered and tested
- Constitution filtering is live (depends on CONTRAINDICATED_FOR data in Neo4j from 02-02 seed data)
- Ready for 02-05 (if any) or Phase 03

---
*Phase: 02-retrieval-quality-observability*
*Completed: 2026-04-04*

## Self-Check: PASSED

All 7 files verified present. Both task commits (59f8b63, bc880de) confirmed in git log.
