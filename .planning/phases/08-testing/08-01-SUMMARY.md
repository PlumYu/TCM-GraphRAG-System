---
phase: 08-testing
plan: 01
subsystem: testing
tags: [constitution, unit-test, pure-function, dataclass, boundary-value]

# Dependency graph
requires:
  - phase: none
    provides: existing constitution scoring logic in routers/user.py
provides:
  - Pure constitution scoring function (calculate_constitution)
  - Frozen ConstitutionResult dataclass
  - 28 boundary-value unit tests covering all 9 constitution types
affects: [08-02, routers-user]

# Tech tracking
tech-stack:
  added: []
  patterns: [pure-function-extraction, frozen-dataclass-result, boundary-value-testing]

key-files:
  created:
    - backend/app/services/constitution.py
    - backend/tests/test_constitution.py
  modified:
    - backend/app/routers/user.py

key-decisions:
  - "Extracted scoring logic as module-level pure functions (_calculate_pro, _calculate_simple) with public entry point"
  - "Used frozen dataclass instead of Pydantic model for ConstitutionResult -- no validation overhead needed for internal data"
  - "Kept HTTPException guard in router (belt-and-suspenders with ValueError in pure function)"

patterns-established:
  - "Pure function extraction: business logic in services/, HTTP concerns in routers/"
  - "Boundary-value testing with helper for answer distribution across question IDs"

requirements-completed: [TEST-02]

# Metrics
duration: 5min
completed: 2026-04-08
---

# Phase 08 Plan 01: Constitution Scoring Summary

**Pure function extraction of constitution scoring with 28 boundary-value unit tests covering all 9 TCM constitution types in pro (60q) and simple (9q) modes**

## Performance

- **Duration:** 5 min
- **Started:** 2026-04-08T03:08:20Z
- **Completed:** 2026-04-08T03:13:59Z
- **Tasks:** 2
- **Files modified:** 3

## Accomplishments
- Extracted constitution scoring logic from router into pure function with zero external dependencies
- Created ConstitutionResult frozen dataclass with typed fields (constitutions + optional scores)
- 28 unit tests covering boundary values for confirmed (>=40), tendency (30-39), and no-constitution (<30) thresholds
- All 9 constitution types tested: qi_xu, yang_xu, yin_xu, tan_shi, shi_re, xue_yu, qi_yu, te_bing, pinghe

## Task Commits

Each task was committed atomically:

1. **Task 1: Extract constitution scoring into pure function** - `71ff944` (feat)
2. **Task 2: Write exhaustive constitution scoring unit tests** - `f428552` (test)

## Files Created/Modified
- `backend/app/services/constitution.py` - Pure scoring function with TYPE_IDS, SIMPLE_MAP constants and ConstitutionResult dataclass
- `backend/tests/test_constitution.py` - 28 unit tests (337 lines) with boundary-value coverage
- `backend/app/routers/user.py` - Replaced inline scoring with `calculate_constitution()` delegation

## Decisions Made
- Used frozen dataclass (not Pydantic) for ConstitutionResult -- pure data container with no validation needed
- Kept HTTPException in router alongside ValueError in pure function for clean 400 responses at HTTP layer
- Module-level constants TYPE_IDS and SIMPLE_MAP for testability and documentation

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Fixed _make_answers test helper distributing scores incorrectly**
- **Found during:** Task 2 (running tests)
- **Issue:** Helper only set some question IDs, leaving others to default to 1 in the scoring function, causing raw_sum mismatch
- **Fix:** Changed helper to explicitly set all question IDs to 1 first, then increment to reach target raw_sum
- **Files modified:** backend/tests/test_constitution.py
- **Verification:** All 28 tests pass
- **Committed in:** f428552 (Task 2 commit)

---

**Total deviations:** 1 auto-fixed (1 bug in test helper)
**Impact on plan:** Test helper fix was necessary for correct boundary-value testing. No scope creep.

## Issues Encountered
- Worktree was on old branch (9d6cd7c) -- merged zhq_dev to get current codebase
- Worktree missing .env file -- copied from main repo for test runner (conftest.py imports Settings)

## User Setup Required
None - no external service configuration required.

## Known Stubs
None - all code is fully functional.

## Next Phase Readiness
- Constitution scoring is now testable in isolation
- Router delegates to pure function, ready for 08-02 (session endpoint tests)
- Pattern established for extracting other business logic from routers

## Self-Check: PASSED

- FOUND: backend/app/services/constitution.py
- FOUND: backend/tests/test_constitution.py
- FOUND: commit 71ff944
- FOUND: commit f428552
- FOUND: 08-01-SUMMARY.md

---
*Phase: 08-testing*
*Completed: 2026-04-08*
