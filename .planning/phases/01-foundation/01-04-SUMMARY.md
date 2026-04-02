---
phase: 01-foundation
plan: 04
subsystem: infra
tags: [llm, neo4j, configuration, langchain, chatopenai]

# Dependency graph
requires:
  - phase: 01-foundation
    plan: 01
    provides: Settings class with LLM_* and NEO4J_* fields
provides:
  - Unified LLMService singleton with multi-provider support (qwen/glm/deepseek)
  - Centralized Neo4j configuration via Settings
  - ChatOpenAI abstraction replacing dashscope direct calls
affects: [agent, services, routers]

# Tech tracking
tech-stack:
  added: []
  patterns: [singleton-service, provider-switching, centralized-config]

key-files:
  created: []
  modified:
    - backend/app/services/llm.py
    - backend/app/agent/nodes.py
    - backend/app/services/graph_service.py

key-decisions:
  - "LLMService uses singleton pattern for single instance across app"
  - "Provider selection via LLM_PROVIDER env var with fallback to qwen"
  - "ChatOpenAI wrapper for all providers (OpenAI-compatible interface)"

patterns-established:
  - "Singleton service pattern: __new__ + _initialize for single instance"
  - "Provider config dict: PROVIDER_CONFIGS mapping provider -> base_url/default_model"

requirements-completed: [FOUN-02, FOUN-03]

# Metrics
duration: 3min
completed: 2026-04-02
---

# Phase 01 Plan 04: Unified LLM Service & Neo4j Config Summary

**Unified LLMService with ChatOpenAI wrapper supporting qwen/glm/deepseek provider switching, centralized Neo4j configuration eliminating hardcoded credentials**

## Performance

- **Duration:** 3 min
- **Started:** 2026-04-02T07:20:27Z
- **Completed:** 2026-04-02T07:23:26Z
- **Tasks:** 3
- **Files modified:** 3

## Accomplishments
- LLMService class with PROVIDER_CONFIGS dict for qwen/glm/deepseek
- Removed all dashscope direct imports and Generation.call usage
- Neo4j connection params now from Settings in nodes.py and graph_service.py
- No hardcoded credentials anywhere in codebase

## Task Commits

Each task was committed atomically:

1. **Task 1: Create unified LLMService with ChatOpenAI wrapper** - `8880507` (feat)
2. **Task 2: Remove hardcoded Neo4j params from nodes.py** - `650660c` (feat)
3. **Task 3: Remove hardcoded Neo4j params from graph_service.py** - `2f99fcb` (feat)

## Files Created/Modified
- `backend/app/services/llm.py` - Unified LLM service with ChatOpenAI, provider switching, call/stream methods
- `backend/app/agent/nodes.py` - Neo4j driver uses settings.NEO4J_URI/USER/PASSWORD
- `backend/app/services/graph_service.py` - TCMGraphService.__init__ uses Settings for Neo4j connection

## Decisions Made
- LLMService singleton pattern ensures single ChatOpenAI instance across application
- Provider fallback to qwen if unknown LLM_PROVIDER value
- settings.LLM_API_KEY_RESOLVED handles backward compatibility with DASHSCOPE_API_KEY

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
None.

## User Setup Required

None - configuration already in Settings class from Plan 01. Existing .env with LLM_API_KEY or DASHSCOPE_API_KEY works.

## Next Phase Readiness
- LLM abstraction ready for use in agent nodes and routers
- Neo4j config centralized, ready for any new Neo4j-consuming services
- Provider switching tested via env var

## Self-Check: PASSED

- [x] backend/app/services/llm.py exists with LLMService class
- [x] backend/app/agent/nodes.py uses settings.NEO4J_URI
- [x] backend/app/services/graph_service.py uses settings.NEO4J_URI
- [x] Commit 8880507 exists
- [x] Commit 650660c exists
- [x] Commit 2f99fcb exists

---
*Phase: 01-foundation*
*Completed: 2026-04-02*