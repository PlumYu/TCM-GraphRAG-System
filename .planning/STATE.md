# Project State

## Project Reference

See: .planning/PROJECT.md (updated 2026-04-01)

**Core value:** 用户能通过自然对话获得有知识图谱依据的中医药建议，AI 能记住用户体质和历史偏好，自主调用工具，给出可解释、可溯源的回答。
**Current focus:** Phase 1 — Foundation

## Current Position

Phase: 1 of 6 (Foundation)
Plan: 0 of TBD in current phase
Status: Ready to plan
Last activity: 2026-04-01 — Roadmap created; 38/38 v1 requirements mapped to 6 phases

Progress: [░░░░░░░░░░] 0%

## Performance Metrics

**Velocity:**
- Total plans completed: 0
- Average duration: -
- Total execution time: 0 hours

**By Phase:**

| Phase | Plans | Total | Avg/Plan |
|-------|-------|-------|----------|
| - | - | - | - |

**Recent Trend:**
- Last 5 plans: -
- Trend: -

*Updated after each plan completion*

## Accumulated Context

### Decisions

Decisions are logged in PROJECT.md Key Decisions table.
Recent decisions affecting current work:

- [Pre-phase]: Tortoise ORM replaces SQLAlchemy — highest-risk item, isolated to Phase 1 so failures are attributable
- [Pre-phase]: Mem0 self-hosted (not cloud) — medical data must not leave the system
- [Pre-phase]: Embedding model selection (bge-large-zh-v1.5 vs text-embedding-v3) deferred to Phase 2 planning — needs TCM synonym benchmark before commit

### Pending Todos

None yet.

### Blockers/Concerns

- [Phase 2]: Embedding model for TCM terms needs recall@10 benchmark on 50 synonym pairs before indexing — wrong model = full re-index
- [Phase 4]: Mem0 AsyncMemoryClient API shape needs PyPI verification before implementation (training data cutoff August 2025)
- [Phase 1]: ORM lifespan race condition risk — use `await Tortoise.init()` directly, not `register_tortoise`, and validate with /health endpoint

## Session Continuity

Last session: 2026-04-01
Stopped at: Roadmap written; REQUIREMENTS.md traceability already populated; ready to run /gsd:plan-phase 1
Resume file: None
