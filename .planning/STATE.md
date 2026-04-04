---
gsd_state_version: 1.0
milestone: v2.0
milestone_name: milestone
status: executing
stopped_at: Completed 02-04-PLAN.md
last_updated: "2026-04-04T18:32:28Z"
last_activity: 2026-04-04 -- Phase 02 Plan 04 completed
progress:
  total_phases: 4
  completed_phases: 1
  total_plans: 5
  completed_plans: 9
  percent: 40
---

# Project State

## Project Reference

See: .planning/PROJECT.md (updated 2026-04-04)

**Core value:** Users get evidence-backed TCM answers with traceable sources -- explainability and accuracy over everything.
**Current focus:** Phase 02 — retrieval-quality-observability

## Current Position

Phase: 02 (retrieval-quality-observability) — EXECUTING
Plan: 4 of 5 complete
Status: Executing Phase 02
Last activity: 2026-04-04 -- Completed 02-04 (reasoning path & formula tools)

Progress: [████░░░░░░] 40%

## Performance Metrics

**Velocity:**

- Total plans completed: 4
- Average duration: 4.6 min
- Total execution time: 0.31 hours

**By Phase:**

| Phase | Plans | Total | Avg/Plan |
|-------|-------|-------|----------|
| 01 | 1/5 | 7.5m | 7.5m |

**Recent Trend:**

- Last 5 plans: 7.5m
- Trend: starting

| Phase 01 P02 | 16 | 2 tasks | 20 files |
| Phase 01 P03 | 17 | 2 tasks | 7 files |
| Phase 02 P01 | 5m | 2 tasks | 8 files |
| Phase 02 P02 | 1m | 2 tasks | 8 files |
| Phase 02 P03 | 8m | 2 tasks | 4 files |
| Phase 02 P04 | 5m | 2 tasks | 7 files |

## Accumulated Context

### Decisions

Decisions are logged in PROJECT.md Key Decisions table.
Recent decisions affecting current work:

- [01-01] Use id(d) in Cypher to get real Neo4j internal node IDs
- [01-01] Use done_sent flag pattern for SSE done event reliability
- [Phase 01]: Created tools/registry.py to break circular import in DI service registry
- [Phase 01]: All 5 services managed by FastAPI lifespan with constructor injection for HybridRetrievalService
- [Phase 01]: Deleted all legacy graph code (build_tcm_graph, tcm_agent, extract_entities, retrieve_from_neo4j, GraphState)
- [Phase 01]: Do not apply retry to async generators (LLM stream method) -- tenacity limitation
- [Phase 01]: Split except pattern: transient errors re-raised for tenacity, non-transient caught for fallback
- [02-01] Reranker optional via None default -- degrades to RRF-only without reranker
- [02-01] Follow VectorService FP16 pattern for reranker VRAM management
- [02-02] 5-hop fixed chain Cypher for deterministic reasoning path traversal (D-09)
- [02-02] Constitution-based formula filtering via CONTRAINDICATED_FOR relationship (D-11)
- [Phase 02]: D-16: Use TypedDict (MetricsAccumulator/TokenUsage) for typed metrics in AgentState, not bare dict
- [Phase 02]: Use astream v2 'values' stream_mode to extract final agent state metrics for SSE done event
- [02-04] Constitution filtering uses user_constitutions tool parameter -- no AgentState access needed
- [02-04] get_contraindicated_drugs_for_constitution returns set[str] for O(1) membership test

### Pending Todos

None yet.

### Blockers/Concerns

- [Research] Phase 3: Chinese TCM text chunking strategy needs benchmarking with real pharmacopoeia PDFs before implementation.
- [Research] Phase 4: VLM herb identification accuracy is unvalidated (LOW-MEDIUM confidence). May need a validation spike.
- [Research] Phase 4: LiteLLM must be pinned >=1.83.0 due to supply chain incident in v1.82.7-1.82.8.
- [Infra] Phase 4: VRAM budget (~6-7 GB) unverified under full load with all models.

## Session Continuity

Last session: 2026-04-04T18:32:28Z
Stopped at: Completed 02-04-PLAN.md
Resume file: None
