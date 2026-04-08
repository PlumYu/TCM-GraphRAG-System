---
phase: 10-preexisting-test-fix
plan: 01
subsystem: tests
tags: [pytest, agent, chinese-drug-names, mock]

requires:
  - phase: 08-react-session-endpoints
    provides: test_react_integration.py test suite

provides:
  - All 15 react integration tests passing with Chinese drug names
  - Correct async mock pattern for agent_node tests

affects: []

tech-stack:
  patterns:
    - "Mock agent_node via app.tools.get_service (service registry DI)"
    - "Use AsyncMock for async ainvoke calls"
    - "Use make_agent_state() helper for all test states"

key-files:
  modified:
    - backend/tests/test_react_integration.py

key-decisions:
  - "Patch target changed from nonexistent app.services.llm.llm_service to app.tools.get_service (service registry pattern)"
  - "Assertions updated to match actual agent_node return structure (no tool_call_history in return)"

requirements-completed: [GAP-05]

duration: 8min
completed: 2026-04-08
---

# Phase 10 Plan 01: Preexisting Test Fix Summary

**Replaced English drug names with Chinese and fixed mock patterns in react integration tests**

## Performance

- **Duration:** 8 min
- **Tasks:** 1
- **Files modified:** 1

## Accomplishments
- Replaced all English drug names ("Ren shen"/"Fu zi"/"Huang qi"/"Bu qi") with Chinese equivalents ("人参"/"附子"/"黄芪"/"补气")
- Fixed patch target: `app.services.llm.llm_service.get_llm` → `app.tools.get_service` (module has no `llm_service` instance)
- Used `AsyncMock` for `ainvoke` (async function can't return plain MagicMock)
- Used `make_agent_state()` helper in all tests (ensures all 11 AgentState fields present)
- Updated assertions to match actual `agent_node` return structure (returns `messages`/`iterations`/`metrics`, not `tool_call_history`)
- All 15 tests passing, zero English drug names remaining

## Task Commits

1. **Task 1: Fix English drug names + async mock** - `97a7f48` (fix)

## Files Modified
- `backend/tests/test_react_integration.py` — 45 insertions, 78 deletions

## Deviations from Plan

### Additional fixes beyond plan scope

**1. Mock pattern completely rewritten**
- **Plan expected:** Simple string replacement of drug names
- **Actual:** Patch target was wrong (`app.services.llm.llm_service` doesn't exist), function is async (needs AsyncMock), and assertions checked nonexistent return field
- **Impact:** More thorough fix; test now correctly mirrors production code paths

---

**Total deviations:** 1 (scope expansion — test was broken beyond just drug names)

## Verification
- `pytest tests/test_react_integration.py -v` — 15/15 passed
- `grep -ci "Ren shen\|Fu zi\|Huang qi\|Bu qi" tests/test_react_integration.py` — 0 matches

---
*Phase: 10-preexisting-test-fix*
*Completed: 2026-04-08*
