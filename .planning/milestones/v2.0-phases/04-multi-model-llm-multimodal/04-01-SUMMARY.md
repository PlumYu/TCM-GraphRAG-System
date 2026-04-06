---
phase: 04-multi-model-llm-multimodal
plan: 01
subsystem: llm
tags: [model-pool, multi-provider, failover, tier-routing, ollama, langchain-openai]

# Dependency graph
requires:
  - phase: 01-stability-architecture-hardening
    provides: DI service registry (tools/registry.py), LLMService singleton, tenacity retry
provides:
  - ModelPool class with tier-based routing, priority ordering, health tracking, cross-tier fallback
  - ProviderConfig / ProviderHealth / ModelTier data types
  - build_model_pool_from_config for legacy and multi-provider JSON config
  - Refactored LLMService using ModelPool via constructor injection
  - AgentState.model_tier field for triage-driven tier routing
  - Ollama as first-class provider in the pool
affects: [04-02-PLAN, 04-03-PLAN, 04-04-PLAN]

# Tech tracking
tech-stack:
  added: []
  patterns: [multi-provider model pool, tier-based LLM routing, passive health detection with cooldown]

key-files:
  created:
    - backend/app/services/model_pool.py
    - backend/tests/test_model_pool.py
  modified:
    - backend/app/services/llm.py
    - backend/app/core/config.py
    - backend/app/agent/state.py
    - backend/app/agent/nodes.py
    - backend/app/main.py

key-decisions:
  - "ModelPool uses dataclass-based ProviderConfig/ProviderHealth instead of Pydantic models (lightweight, no validation overhead)"
  - "LLMService singleton pattern removed in favor of constructor injection from ModelPool"
  - "Cross-tier fallback: when all HEAVY providers are down, LIGHT providers serve as fallback"
  - "Triage node always uses heavy model for its own classification, but sets model_tier for downstream agent_node"

patterns-established:
  - "Tier routing: triage_node sets model_tier in state, agent_node reads it for get_llm(tier=)"
  - "Passive health detection: mark_unhealthy on retryable error, 60s cooldown recovery"
  - "Legacy compatibility: empty MODEL_POOL_CONFIG falls back to single-provider from LLM_PROVIDER env var"

requirements-completed: [LLM-01, LLM-02, LLM-03, LLM-04]

# Metrics
duration: 5min
completed: 2026-04-05
---

# Phase 04 Plan 01: Model Pool & Tier Routing Summary

**Multi-provider ModelPool with tier-based routing (light/heavy), 60s cooldown health tracking, cross-tier failover, and Ollama support**

## Performance

- **Duration:** 5 min
- **Started:** 2026-04-05T18:48:20Z
- **Completed:** 2026-04-05T18:53:46Z
- **Tasks:** 3
- **Files modified:** 7

## Accomplishments
- ModelPool supports multiple simultaneous LLM providers with tier-based routing and priority ordering
- Passive health detection with 60s cooldown recovery and automatic cross-tier failover
- LLMService refactored from singleton to constructor-injected ModelPool pattern
- triage_node routes chat to light tier, medical queries to heavy tier
- Legacy single-provider env vars (LLM_PROVIDER, LLM_API_KEY) work unchanged
- Ollama integrated as first-class provider via OpenAI-compatible API
- 11 unit tests covering all ModelPool core logic

## Task Commits

Each task was committed atomically:

1. **Task 1: Create ModelPool service and extend config** - `96cec7a` (feat)
2. **Task 2: Refactor LLMService, wire ModelPool into agent nodes and lifespan** - `279f881` (feat)
3. **Task 3: Unit tests for ModelPool, ProviderHealth, and build_model_pool_from_config** - `4f1983f` (test)

## Files Created/Modified
- `backend/app/services/model_pool.py` - ModelPool, ProviderConfig, ProviderHealth, ModelTier, build_model_pool_from_config
- `backend/app/services/llm.py` - Refactored to use ModelPool via constructor injection with tier parameter
- `backend/app/core/config.py` - Added MODEL_POOL_CONFIG, OLLAMA_BASE_URL/MODEL/ENABLED/TIER/PRIORITY settings
- `backend/app/agent/state.py` - Added model_tier field to AgentState
- `backend/app/agent/nodes.py` - triage_node sets model_tier, agent_node reads tier for get_llm(tier=)
- `backend/app/main.py` - Lifespan builds ModelPool from config, injects into LLMService
- `backend/tests/test_model_pool.py` - 11 unit tests for ModelPool core logic

## Decisions Made
- ModelPool uses dataclass-based ProviderConfig/ProviderHealth (lightweight, no validation overhead for internal config)
- Removed LLMService singleton (__new__) in favor of ModelPool constructor injection -- aligns with existing DI pattern
- Cross-tier fallback enabled by default: when all HEAVY providers fail, LIGHT providers serve as last resort
- Triage node itself always uses heavy model (accuracy matters for classification), but sets model_tier for agent_node

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None.

## User Setup Required

None - no external service configuration required. Legacy env vars continue to work. New MODEL_POOL_CONFIG and OLLAMA_* settings are optional.

## Next Phase Readiness
- ModelPool ready for Phase 04 Plan 02 (LLM retry/failover hardening)
- model_tier field in AgentState ready for downstream plans to leverage
- Ollama integration ready for local model testing

## Self-Check: PASSED

---
*Phase: 04-multi-model-llm-multimodal*
*Completed: 2026-04-05*
