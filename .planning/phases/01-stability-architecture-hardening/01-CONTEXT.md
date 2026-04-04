# Phase 1: Stability & Architecture Hardening - Context

**Gathered:** 2026-04-04
**Status:** Ready for planning

<domain>
## Phase Boundary

Fix critical bugs (RRF neo4j_id=-1, done event missing on exception, duplicate VectorService), refactor singleton services to FastAPI lifespan DI, add Redis-based retrieval caching with exact-match strategy, add structured source citations to Agent responses, and add retry logic with exponential backoff to all external service calls. Clean up legacy dead code (build_tcm_graph and related nodes).

</domain>

<decisions>
## Implementation Decisions

### DI Refactoring Strategy
- **D-01:** Refactor all singleton services (LLMService, TCMGraphService, VectorService, HybridRetrievalService, MemoryService) to lifespan-managed instances via FastAPI `lifespan` + `app.state`, injected through `Depends()`. No external DI library.
- **D-02:** Remove legacy `build_tcm_graph()`, `tcm_agent`, `extract_entities`, `retrieve_from_neo4j` dead code entirely. Do not deprecate — delete.
- **D-03:** Ensure VectorService is a single shared instance globally — eliminate the duplicate instantiation in `hybrid_retrieval.py` that loads the 1.2GB BGE model twice.

### Caching Strategy
- **D-04:** Use Redis for exact-match query caching only. No semantic cache — medical domain risk of returning wrong advice on near-miss matches.
- **D-05:** Cache the retrieval results layer only (after RRF fusion), not LLM-generated responses. Each unique query string maps to cached retrieval context.
- **D-06:** Cache TTL of 1 hour. Active invalidation on knowledge base updates (CRUD operations, document uploads in future phases).

### Source Citation Format
- **D-07:** Source citations displayed as a structured collapsible card/block after the main answer text — not inline, not footnotes. Separate from the answer prose.
- **D-08:** Each citation includes: knowledge base name (e.g., "知识图谱", "向量库"), entry/document name, and relevance score.
- **D-09:** Tool response models must be extended to carry specific source identifiers (drug name, graph node label, collection name) instead of just the generic `source: Literal["graph"/"vector"/"both"]`.

### Error Recovery
- **D-10:** All external service calls (LLM API, Neo4j, Qdrant, Mem0) get retry logic with tenacity library.
- **D-11:** Retry policy: max 3 attempts, exponential backoff (0.5s, 1s, 2s), with WARNING-level structured log on each retry.
- **D-12:** After all retries exhausted, surface a user-friendly error message ("服务暂时不可用，请稍后重试") with a retry button in the frontend. No more silent empty results.
- **D-13:** Fix the `done` event bug: ensure SSE `done` event is sent even on exception paths (move from `else` to `finally` block with proper guard).

### Claude's Discretion
- Exact Redis data structure for cache keys and values
- tenacity decorator configuration details (which exceptions to retry on)
- Citation card component styling and animation
- Whether to add health probe for LLM API key on startup
- Handling of `session_id = "default"` edge case

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Architecture and Patterns
- `.planning/codebase/ARCHITECTURE.md` — Current layer diagram, data flow, service singleton pattern
- `.planning/codebase/CONVENTIONS.md` — Naming, error handling, logging, module design patterns
- `.planning/codebase/CONCERNS.md` — All known bugs, tech debt, security issues, and performance bottlenecks

### Research Findings
- `.planning/research/STACK.md` — Redis, arq, caching stack recommendations
- `.planning/research/PITFALLS.md` — Singleton DI pitfall (#1), RRF bug impact (#2), Celery/async pitfall (#3)
- `.planning/research/ARCHITECTURE.md` — Component boundaries and build order

### Project Context
- `.planning/PROJECT.md` — Core value, constraints, key decisions
- `.planning/REQUIREMENTS.md` — STAB-01 through STAB-07 requirements for this phase

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `backend/app/core/config.py` — `Settings` class via pydantic-settings, add Redis config fields here
- `backend/app/api/sse_events.py` — `SSEEventType` enum + `sse_event()` serializer, extend for citation events
- `backend/app/tools/responses.py` — All tool Pydantic response models, extend `source` field to carry specific identifiers
- `backend/app/main.py` — `lifespan` context manager already exists, extend for service DI registry

### Established Patterns
- Singleton services at module bottom (to be refactored to lifespan DI)
- Pydantic models for all tool responses (extend, don't break)
- Structured logging with `extra={}` dict (continue this pattern for retry logs)
- `anyio.CancelScope(shield=True)` for DB writes in finally blocks

### Integration Points
- `backend/app/main.py:lifespan` — Service initialization moves here
- `backend/app/deps.py` — Add DI helper functions for each service
- `backend/app/services/rrf.py:34,48` — RRF neo4j_id=-1 bug fix location
- `backend/app/routers/chat.py:219-233` — `done` event bug fix location (try/except/else/finally)
- `backend/app/services/graph_service.py` — Cypher queries need `id(d) AS neo4j_id` extension
- `docker-compose.yml` — Add Redis container

</code_context>

<specifics>
## Specific Ideas

No specific requirements — open to standard approaches.

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope.

</deferred>

---

*Phase: 01-stability-architecture-hardening*
*Context gathered: 2026-04-04*
