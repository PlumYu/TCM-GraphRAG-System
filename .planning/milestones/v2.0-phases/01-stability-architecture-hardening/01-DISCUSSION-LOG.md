# Phase 1: Stability & Architecture Hardening - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-04-04
**Phase:** 1-stability-architecture-hardening
**Areas discussed:** DI Refactoring Strategy, Caching Strategy, Source Citation Format, Error Recovery Scope

---

## DI Refactoring Strategy

### Question 1: Singleton DI approach

| Option | Description | Selected |
|--------|-------------|----------|
| Lifespan + Depends | FastAPI lifespan init + app.state + Depends() injection. Most idiomatic, minimal change. | ✓ |
| DI Library | python-inject or dependency-injector. More flexible but adds dependency. | |
| Factory Methods | Manual create() factory per service. Simple but more management burden. | |
| You decide | Claude's discretion | |

**User's choice:** Lifespan + Depends (Recommended)
**Notes:** None

### Question 2: Legacy dead code

| Option | Description | Selected |
|--------|-------------|----------|
| Clear dead code | Delete build_tcm_graph, extract_entities, retrieve_from_neo4j entirely | ✓ |
| Keep and mark deprecated | Preserve but mark as deprecated | |
| You decide | Claude's discretion | |

**User's choice:** Clear dead code (Recommended)
**Notes:** None

### Question 3: VectorService duplication

| Option | Description | Selected |
|--------|-------------|----------|
| Single shared instance | One VectorService via DI, shared everywhere | ✓ |
| Shared model | Multiple instances sharing underlying model | |
| You decide | Claude's discretion | |

**User's choice:** Single shared instance (Recommended)
**Notes:** None

---

## Caching Strategy

### Question 1: Cache matching strategy

| Option | Description | Selected |
|--------|-------------|----------|
| Exact match | Same query string hits cache. Safer for medical domain. | ✓ |
| Exact + semantic | Similar queries also hit via vector distance. Higher hit rate but misfire risk. | |
| You decide | Claude's discretion | |

**User's choice:** Exact match (Recommended)
**Notes:** Research recommended exact-match for medical domain to avoid returning wrong advice.

### Question 2: Cache scope

| Option | Description | Selected |
|--------|-------------|----------|
| Retrieval only | Cache RRF fusion results, not LLM generation | ✓ |
| Retrieval + LLM | Cache both layers, saves more cost but fixes answers | |
| You decide | Claude's discretion | |

**User's choice:** Retrieval only (Recommended)
**Notes:** None

### Question 3: Cache TTL

| Option | Description | Selected |
|--------|-------------|----------|
| 1h + active invalidation | 1 hour TTL with active invalidation on knowledge updates | ✓ |
| 24h + active invalidation | Longer TTL, saves more resources | |
| You decide | Claude's discretion | |

**User's choice:** 1h + active invalidation (Recommended)
**Notes:** None

---

## Source Citation Format

### Question 1: Citation display style

| Option | Description | Selected |
|--------|-------------|----------|
| Footnote style | End-of-text references like academic papers | |
| Inline citation | Woven into text: "据《本草纲目》记载..." | |
| Structured card | Separate collapsible source metadata block | ✓ |
| You decide | Claude's discretion | |

**User's choice:** Structured card
**Notes:** User preferred structured card over footnotes or inline.

### Question 2: Citation content

| Option | Description | Selected |
|--------|-------------|----------|
| Database + entry | Database name + entry name | |
| With relevance score | Database + entry + relevance score | ✓ |
| You decide | Claude's discretion | |

**User's choice:** With relevance score (Recommended)
**Notes:** None

---

## Error Recovery Scope

### Question 1: Retry scope

| Option | Description | Selected |
|--------|-------------|----------|
| All external services | LLM + Neo4j + Qdrant + Mem0 all get retry | ✓ |
| LLM only | Only LLM API calls get retry | |
| You decide | Claude's discretion | |

**User's choice:** All external services (Recommended)
**Notes:** None

### Question 2: Retry policy

| Option | Description | Selected |
|--------|-------------|----------|
| 3 retries / exponential | Max 3 retries, 0.5s/1s/2s backoff | ✓ |
| 5 retries / exponential | More aggressive retry | |
| You decide | Claude's discretion | |

**User's choice:** 3 retries / exponential (Recommended)
**Notes:** None

### Question 3: Error UX

| Option | Description | Selected |
|--------|-------------|----------|
| Friendly message + retry button | User sees "服务暂时不可用" + retry button | ✓ |
| Specific error info | Show concrete error like "LLM 服务超时" | |
| You decide | Claude's discretion | |

**User's choice:** Friendly message + retry button (Recommended)
**Notes:** None

---

## Claude's Discretion

- Redis data structure for cache keys/values
- tenacity decorator configuration details
- Citation card component styling
- LLM API key health probe on startup
- session_id="default" edge case handling

## Deferred Ideas

None — discussion stayed within phase scope.
