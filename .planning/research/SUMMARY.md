# Project Research Summary

**Project:** TCM-GraphRAG-System v2 (本草·循证)
**Domain:** Medical AI consultation — GraphRAG + ReAct Agent + Persistent Memory on existing FastAPI/LangGraph/Neo4j system
**Researched:** 2026-04-01
**Confidence:** MEDIUM-HIGH

## Executive Summary

This project upgrades an existing, functional TCM consultation system from a fixed three-node LangGraph pipeline (triage → extract → retrieve) to a full ReAct agent with persistent cross-session memory (Mem0), hybrid vector+graph retrieval (Qdrant), and multi-model LLM support. The core value proposition is that the existing system answers correctly when queries map cleanly to Cypher patterns, but fails on fuzzy synonyms, multi-hop reasoning chains, and multi-entity compound queries. The upgrade addresses all three gaps without discarding any working infrastructure — Neo4j, FastAPI, SSE streaming, and drug conflict detection all carry forward.

The recommended approach follows a strict build order dictated by component dependencies: foundation (ORM migration + LLM abstraction) first, then retrieval infrastructure (vector store + hybrid merger), then tool definitions, then agent assembly, then API layer and frontend. This order is non-negotiable because tools cannot be defined before retrieval works, and the agent cannot be tuned before tool descriptions are stable. The ORM migration from SQLAlchemy to Tortoise ORM is a significant risk item — it should be treated as a dedicated phase, not bundled with feature work, because lifespan initialization race conditions will break the first request silently.

The highest-risk item is medical safety: conflict detection (十八反/十九畏) is currently a post-processing step bolted onto the SSE router. Migrating to a ReAct agent moves answer generation inside the LangGraph graph, bypassing the existing check entirely. Conflict detection must be promoted to a mandatory agent-graph node with a state guard before any drug response reaches END. This is not optional — it is a patient safety requirement. The second major risk is Mem0 memory pollution from TCM consultation context, where speculative symptom mentions get stored as permanent health facts. Storing only stable, confirmed facts (constitution, confirmed allergies, herb preferences) with strict scoping prevents this.

## Key Findings

### Recommended Stack

The existing stack (FastAPI 0.128, LangGraph 1.1.3, langgraph-prebuilt 1.0.8, langchain-openai 1.1.12, Neo4j 5.15, Vue 3.5, vue-router 4.6) requires no version changes — all new capabilities are additions. The primary new components are: Mem0 (self-hosted OSS, not cloud — medical data must not leave the system), Qdrant for vector storage (single Docker container, async Python client, native payload filtering for constitution-aware queries), and Tortoise ORM + aerich replacing SQLAlchemy 2.0 + aiomysql for cleaner async-first database access. Package management migrates from requirements.txt to pyproject.toml + uv. Frontend adds Pinia (state management), Element Plus (UI component library appropriate for Chinese medical professional UX), and @vueuse/core (SSE stream composables).

**Core technologies:**
- `langgraph-prebuilt` 1.0.8 (already installed): `create_react_agent` replaces the fixed pipeline — zero installation cost
- `mem0ai >= 0.1.0` (self-hosted with Qdrant): cross-session user memory for constitution, preferences, confirmed conditions
- `qdrant-client >= 1.9.0` + Qdrant Docker: vector store for semantic similarity search + Mem0 storage backend
- `tortoise-orm >= 0.21.0` + `aerich >= 0.7.2` + `asyncmy >= 0.2.9`: async-first ORM replacing SQLAlchemy
- `langchain-openai` 1.1.12 (already installed): unified LLM client for Qwen, GLM-4, DeepSeek via OpenAI-compatible `base_url`
- `pinia >= 2.1.0` + `element-plus >= 2.7.0`: Vue 3 state management and UI library
- `uv` + `pyproject.toml`: replaces pip + requirements.txt

### Expected Features

The MVP that makes v2 meaningfully different from v1 requires exactly five things: ReAct agent with 4 core tools, Mem0 cross-session memory, hybrid retrieval, structured source citations, and severity-tiered conflict warnings. Everything else is polish.

**Must have (table stakes):**
- Reliable grounded answers with source citations — medical trust requires showing which graph node backed each claim
- Persistent cross-session memory — every session being a cold start defeats the personalization value proposition
- Drug conflict detection surfaced before LLM generates — must be non-bypassable by the agent
- Severity tiers for conflicts: CRITICAL (禁忌) vs WARNING (慎用) vs INFO (注意) — current flat warning is clinically insufficient
- Accurate intent handling for multi-entity queries (e.g., "人参和附子能一起用吗?")

**Should have (competitive differentiators):**
- ReAct agent with visible reasoning chain (tool call progress events in SSE stream)
- Hybrid retrieval catching fuzzy/synonym queries that pure Cypher CONTAINS misses
- Memory-informed recommendations ("根据你上次提到的情况...")
- Multi-model support (Qwen default, GLM-4, DeepSeek fallback)
- Constitution-aware drug filtering at the tool level, not just prompt injection

**Defer (v2+):**
- Seasonal recommendations (requires new knowledge graph content)
- Full graph visualization upgrade (nice UX, not functional gap)
- Memory management UI (users need enough history before this is useful)
- Per-request model selection (complex, low user-visible impact)
- Constitution retake flow (UX polish)

**Hard anti-features — never build:**
- Diagnosis ("你得了XXX病") — legal liability, hallucination catastrophe
- Prescription generation with dosage — requires clinical assessment
- Voice/video consultation — explicitly out of scope per project
- Autonomous treatment plans — dangerous and likely illegal in China

### Architecture Approach

The architecture separates concerns across six distinct layers: FastAPI router (HTTP lifecycle only, no agent knowledge), LangGraph ReAct agent (reasoning + tool dispatch), Memory layer (Mem0 at conversation boundary, not inside tools), Tool registry (stateless @tool functions calling retrieval services), Hybrid retriever (parallel vector + graph, merged via Reciprocal Rank Fusion), and LLM abstraction (provider factory with OpenAI-compatible base_url). The critical invariant is that tools are read-only — all database writes happen in the router after the agent completes a turn, never inside tool execution.

**Major components:**
1. **LangGraph ReAct Agent** (`app/agent/graph.py`) — `create_react_agent` with tool registry + system prompt injection; handles triage, entity reasoning, multi-hop queries
2. **Tool Registry** (`app/tools/`) — one file per domain: `drug_lookup.py`, `conflict_check.py`, `symptom_search.py`, `constitution.py`; each tool is a stateless `@tool`-decorated function
3. **Hybrid Retriever** (`app/retrieval/hybrid.py`) — runs vector_search and graph_search in parallel via `asyncio.gather`, merges using RRF; never accessed directly by the agent
4. **Memory Layer** (`app/agent/memory.py`) — Mem0 client called at conversation boundaries (load before agent, save after SSE completes as background task)
5. **LLM Abstraction** (`app/llm/provider.py`) — `get_llm(provider)` factory returning `ChatOpenAI` with provider-specific `base_url`; adding a new model = adding one config entry
6. **Tortoise ORM Layer** (`app/models/`) — async CRUD for User, ChatHistory, Drug, RiskRule; initialized via `await Tortoise.init()` in lifespan before yield

### Critical Pitfalls

1. **Medical conflict detection bypassed by ReAct agent** — the existing `detect_conflicts_in_text()` runs in the SSE router, outside the agent graph. When ReAct moves answer assembly inside LangGraph, this check is silently skipped. Fix: make `check_drug_conflicts` a mandatory step enforced by a state guard (`conflicts_checked: bool`); a conditional edge blocks END if the response contains drug names and the check has not run.

2. **ReAct agent infinite loop on empty graph results** — tools that return empty strings or `None` cause the LLM to retry with identical arguments until `recursion_limit` is hit, burning tokens and blocking the SSE stream. Fix: every tool must return a structured response even on failure (`{"status": "not_found", "suggestion": "try broader term"}`); add a `max_steps` guard in AgentState; detect repeated tool+args combos.

3. **ORM migration lifespan race condition** — using `register_tortoise` (the convenience wrapper) alongside an existing SQLAlchemy lifespan silently initializes neither correctly under FastAPI's unified lifespan protocol. The first post-startup request hits "default_connection not initialized". Fix: use `await Tortoise.init(...)` directly inside the lifespan async context manager before `yield`; migrate one model at a time; add a `/health` endpoint that queries the Tortoise connection pool.

4. **Mem0 memory pollution from speculative TCM content** — a user says "maybe I have a cold" and Mem0 stores it as a permanent health fact, poisoning future recommendations. Fix: store only stable, confirmed facts (constitution, known allergies, confirmed preferences); add memory TTL for symptom-type facts (30 days); scope every Mem0 call with `user_id` + `agent_id="tcm-v2"`.

5. **Vector-graph score incommensurability in hybrid retrieval** — cosine similarity (0.0–1.0) and Cypher hit count (0–50+) are on different scales; naive averaging always lets one dominate. Fix: use Reciprocal Rank Fusion (RRF, k=60), which operates on rank positions not raw scores and is scale-invariant. Validate with recall@10 A/B test before deploying fusion.

## Implications for Roadmap

Based on the dependency graph from ARCHITECTURE.md and the phase-mapped pitfalls from PITFALLS.md, the natural phase structure is six phases. No phase can skip its predecessor: tools depend on retrieval, agent depends on tools, API depends on agent.

### Phase 1: Foundation — ORM Migration + LLM Abstraction + Config

**Rationale:** Everything downstream touches the database or the LLM client. ORM migration is the highest-risk item and must be isolated so failures are attributable. LLM abstraction unlocks multi-model in a later phase without rework.
**Delivers:** Tortoise ORM + aerich fully replacing SQLAlchemy; `pydantic-settings` config; `get_llm()` factory; hardcoded Neo4j credentials centralized to `app/db/neo4j.py`; pyproject.toml + uv replacing requirements.txt.
**Addresses:** Table-stakes user identity and profile (foundation for all personalization)
**Avoids:** ORM lifespan race condition (Pitfall 3); async thread pool conflict between Tortoise and sync Neo4j driver (Pitfall 10)
**Research flag:** Standard patterns — Tortoise ORM + FastAPI is well-documented; no additional research needed.

### Phase 2: Vector Store + Embedding Pipeline

**Rationale:** Hybrid retrieval depends on a populated, correct vector index. This phase must precede tool definitions because the `symptom_search` tool calls the hybrid retriever. Embedding model selection must be validated before data is indexed — wrong model = full re-index.
**Delivers:** Qdrant Docker service added to docker-compose.yml; TCM drug/ingredient/symptom nodes embedded and indexed; `vector_retriever.py` with async Qdrant client; embedding model validated against 50 TCM synonym pairs (cosine > 0.75); data import scripts updated to write to vector store atomically.
**Addresses:** Hybrid retrieval (differentiator); fuzzy query recall improvement
**Avoids:** Vector index staleness (Pitfall 5); Chinese TCM term fragmentation in general embedding models (Pitfall 7)
**Research flag:** Needs research during planning — embedding model selection (BAAI/bge-large-zh-v1.5 vs DashScope text-embedding-v3) requires benchmarking on TCM synonym test set before committing.

### Phase 3: Tool Definitions + Hybrid Retrieval

**Rationale:** Tools are the interface between the agent and retrieval services. They must be stable and tested in isolation before the agent is assembled — changing tool docstrings after agent tuning invalidates all prompt engineering work.
**Delivers:** `search_drug_by_name`, `search_drugs_by_symptom`, `check_drug_conflicts`, `get_constitution_profile`, `retrieve_hybrid` as `@tool` functions; `hybrid.py` with RRF fusion; `registry.py` collecting all tools; unit tests for each tool in isolation.
**Addresses:** Multi-entity query handling; conflict detection as a named tool; constitution-aware filtering at tool level
**Avoids:** One giant tool anti-pattern; vector-graph score incommensurability (Pitfall 4); drug conflict detection bypass (Pitfall 9 — tool exists and is testable before agent)
**Research flag:** Standard patterns — LangChain `@tool` decorator is well-documented at langgraph-prebuilt 1.0.8.

### Phase 4: ReAct Agent + Mem0 Memory Integration

**Rationale:** This is the core upgrade. Tools must be stable (Phase 3) before agent tuning begins. Mem0 integration belongs here because memory must be present before the agent is tested end-to-end — retrofitting memory injection after agent tuning is harder than building it in from the start.
**Delivers:** `create_react_agent` replacing the fixed StateGraph pipeline; `memory.py` with `load_user_memories()` + `save_turn_memories()` (background task); `conflicts_checked` state guard preventing unsafe END transitions; Mem0 self-hosted with Qdrant backend; system prompt templates in `prompts/`; max_steps guard in AgentState.
**Addresses:** Cross-session personalization (Mem0); multi-hop reasoning; transparent tool call reasoning chain; mandatory conflict detection
**Avoids:** Agent infinite loop (Pitfall 1); Mem0 memory pollution (Pitfall 2); conflict detection bypass (Pitfall 9); Mem0 blocking write in request path (use BackgroundTasks)
**Research flag:** Needs research during planning — Mem0 self-hosted async API shape should be verified against current mem0ai PyPI before implementation (training data cutoff August 2025).

### Phase 5: API Layer + SSE Protocol Upgrade

**Rationale:** The chat router must be refactored after the agent graph is stable, not before. Changing SSE protocol before knowing the agent's event shape leads to rework.
**Delivers:** `chat.py` router using `agent.astream_events(version="v2")`; structured SSE event protocol (`tool_call`, `tool_result`, `content`, `done`, `error`); all code paths emit a terminal event (no silent stream close); conflict warnings promoted to severity-tiered structured events; Mem0 save as FastAPI BackgroundTask after SSE completes.
**Addresses:** Tool call visibility in SSE stream; reliable streaming under error conditions
**Avoids:** Tool call message ordering breaking SSE stream (Pitfall 6)
**Research flag:** Standard patterns — `astream_events` v2 API is well-documented in LangGraph 0.2+.

### Phase 6: Frontend Upgrade

**Rationale:** Frontend work can only begin after the SSE event protocol is finalized (Phase 5). Frontend changes are the most user-visible and should be done last to avoid chasing a moving API contract.
**Delivers:** Pinia stores (auth, chat, tool events); chat UI with collapsible tool call panels ("思考过程"); conflict warnings as red card components (not inline text); session list + naming + delete; constitution profile page with retake option; graph visualization wired to structured retrieval output.
**Addresses:** Conversation management UI (table stakes); tool reasoning visibility (differentiator); conflict warning prominence
**Avoids:** UX pitfalls — generic "thinking..." indicator (show tool-level progress), conflict warnings invisible in inline text, 60-question constitution test at first session
**Research flag:** Standard patterns — Pinia + Element Plus are stable libraries with comprehensive documentation.

### Phase Ordering Rationale

- Phase 1 before all others: ORM migration is the highest-risk infrastructure change; isolated early so failures are cheap to debug and don't contaminate feature work.
- Phase 2 before Phase 3: vector search must be validated before tools call it; wrong embedding model discovered at Phase 3 would require reindexing and re-testing tools.
- Phase 3 before Phase 4: tool docstrings are the primary steering mechanism for the ReAct agent; they must be final before agent prompt engineering begins.
- Phase 4 before Phase 5: the SSE event types and memory call sites are determined by the agent graph structure; the router cannot be written until the agent shape is known.
- Phase 5 before Phase 6: frontend depends on the finalized SSE protocol; building frontend against a moving API contract causes rework.
- Medical safety (conflict detection) is addressed in both Phase 3 (tool exists) and Phase 4 (mandatory state guard) — it is deliberately split to ensure it is never the missing piece of any phase.

### Research Flags

Phases likely needing deeper research during planning:
- **Phase 2 (Vector Store):** Embedding model benchmarking on TCM synonym pairs — bge-large-zh-v1.5 vs text-embedding-v3. Need recall@10 comparison on 50 TCM query test set before committing.
- **Phase 4 (Mem0 Integration):** Verify current mem0ai self-hosted async API shape against PyPI — training data cutoff is August 2025, and Mem0 was in active development. Specifically: `AsyncMemoryClient` availability, config key names for self-hosted Qdrant backend, `add()` async method signature.

Phases with standard patterns (skip research-phase):
- **Phase 1 (Foundation):** Tortoise ORM + FastAPI lifespan is well-documented; uv + pyproject.toml is standard Python packaging.
- **Phase 3 (Tools):** LangChain `@tool` decorator pattern is stable and well-documented at langgraph-prebuilt 1.0.8.
- **Phase 5 (API):** LangGraph `astream_events` v2 is the canonical streaming pattern in LangGraph 0.2+/1.x.
- **Phase 6 (Frontend):** Pinia + Element Plus are mature libraries with comprehensive Chinese-language documentation.

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack | MEDIUM-HIGH | Core stack (LangGraph, FastAPI, Neo4j) verified against existing codebase; new additions (Mem0, Qdrant, Tortoise) based on training data through August 2025 — version numbers need PyPI verification before implementation |
| Features | HIGH | Existing feature inventory based on direct codebase analysis; new feature scope based on well-understood LangGraph ReAct + Mem0 patterns; anti-features grounded in established medical AI constraints |
| Architecture | MEDIUM-HIGH | Component boundaries and data flow patterns are well-established for LangGraph + Mem0; Tortoise ORM async FastAPI integration is documented; hybrid RRF retrieval is a known algorithm |
| Pitfalls | MEDIUM-HIGH | Top pitfalls verified across multiple sources including official docs and community reports; medical safety (conflict detection bypass) is a structural analysis of the existing codebase, not speculation |

**Overall confidence:** MEDIUM-HIGH

### Gaps to Address

- **Mem0 self-hosted async API**: The exact API shape for `AsyncMemoryClient` with a self-hosted Qdrant backend needs verification against current mem0ai PyPI docs. If the API has changed post-August 2025, the integration pattern in ARCHITECTURE.md needs updating before Phase 4 starts.
- **Embedding model TCM recall**: No quantitative benchmark exists for how well bge-large-zh-v1.5 handles compound TCM syndrome terms (e.g., "脾虚湿困", "肝肾阴虚"). This must be measured in Phase 2 before indexing all data. If recall is poor, query expansion via the Neo4j synonym graph is the mitigation.
- **Tortoise ORM complex query ceiling**: The research notes Tortoise ORM struggles with window functions and complex joins. The existing system's queries are simple CRUD — this is not a current risk. If query complexity grows, switching back to SQLAlchemy 2.0 async is the documented recovery path; keep SQLAlchemy as a soft dependency until Tortoise is validated in production.
- **Multi-model prompt compatibility**: GLM-4 and DeepSeek tool call format differences are flagged as a medium-confidence risk. Integration-test each model with a minimal tool-call round-trip harness (Phase 6 prerequisite) before declaring multi-model support done.

## Sources

### Primary (HIGH confidence)
- Existing codebase (`backend/app/agent/`, `backend/app/services/`, `backend/app/routers/`, `backend/requirements.txt`, `frontend/package.json`) — direct codebase analysis for current state
- LangGraph prebuilt `create_react_agent` + `astream_events` v2 — stable API since LangGraph 0.2.x/1.x, verified in installed version 1.0.8
- LangChain `@tool` decorator pattern — core LangChain API, highly stable
- Qwen/GLM-4/DeepSeek OpenAI-compatible endpoints — confirmed in official docs for all three providers
- Tortoise ORM + aerich — stable release line; aerich is the documented migration tool

### Secondary (MEDIUM confidence)
- Mem0 self-hosted configuration — Mem0 0.x API conventions, stable through August 2025; needs verification post-August
- Qdrant Docker + Python client — version 1.9.x feature set established; async support documented
- BAAI/bge-large-zh-v1.5 embedding quality for TCM text — known high-quality Chinese model; TCM-specific performance not benchmarked
- Reciprocal Rank Fusion (RRF) for hybrid retrieval — well-established algorithm; implementation is straightforward
- Pinia + Element Plus version compatibility — conservative version ranges; both are mature libraries

### Tertiary (LOW confidence — verify before implementation)
- Mem0 `AsyncMemoryClient` API shape — exact async method signatures may differ from synchronous client; verify against current PyPI
- Tortoise ORM 0.21.x `aerich` CLI commands — command syntax may have changed; check current aerich docs before running `aerich init`
- DeepSeek `reasoning_content` field behavior in LangGraph message history — documented as a pitfall but specific behavior depends on current DeepSeek API version

---
*Research completed: 2026-04-01*
*Ready for roadmap: yes*
