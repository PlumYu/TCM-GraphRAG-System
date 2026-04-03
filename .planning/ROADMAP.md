# Roadmap: TCM-GraphRAG-System v2

## Overview

Upgrade the existing TCM consultation system from a fixed three-branch LangGraph pipeline to a full ReAct agent with persistent cross-session memory (Mem0), hybrid vector+graph retrieval (Qdrant), structured tool definitions, and a production-grade frontend. The build order is dictated by hard component dependencies: foundation infrastructure first, then retrieval, then tools, then the agent that calls them, then the API layer that wraps the agent, then the frontend that consumes the API.

## Phases

**Phase Numbering:**
- Integer phases (1, 2, 3): Planned milestone work
- Decimal phases (2.1, 2.2): Urgent insertions (marked with INSERTED)

Decimal phases appear between their surrounding integers in numeric order.

- [ ] **Phase 1: Foundation** - ORM migration, LLM abstraction, centralized config, and package tooling
- [x] **Phase 2: Vector Store** - Qdrant deployment, TCM node embedding, and validated recall (completed 2026-04-02)
- [ ] **Phase 3: Tools + Hybrid Retrieval** - All agent tools defined and hybrid RRF retrieval implemented
- [ ] **Phase 4: ReAct Agent + Memory** - ReAct agent replaces fixed pipeline; Mem0 cross-session memory integrated
- [ ] **Phase 5: API + SSE Protocol** - Structured SSE event protocol; conflict warnings as typed events
- [ ] **Phase 6: Frontend** - Pinia state management, new chat UI, tool panel, session management, memory management

## Phase Details

### Phase 1: Foundation
**Goal**: Backend infrastructure supports reliable async database access, configurable LLM provider, and centralized secrets — all downstream phases can build on a stable base
**Depends on**: Nothing (first phase)
**Requirements**: FOUN-01, FOUN-02, FOUN-03, FOUN-04, FOUN-05
**Success Criteria** (what must be TRUE):
  1. The application starts successfully with Tortoise ORM and all existing database models (User, Drug, ChatHistory, RiskRule) function identically to the SQLAlchemy version
  2. A developer can switch the LLM provider from Qwen to GLM or DeepSeek by changing one config value, with no code changes
  3. Neo4j connection parameters are read from a single pydantic-settings config object — no hardcoded credentials exist in nodes.py or graph_service.py
  4. Running `uv sync` from the backend directory installs all dependencies from pyproject.toml with no requirements.txt needed
  5. Application logs emit structured JSON with context fields (request ID, user ID) instead of bare print statements
**Plans**: 5 plans in 3 waves

Plans:
- [ ] 00-PLAN.md — Wave 0: Test infrastructure scaffold (pytest fixtures and test stubs)
- [ ] 01-PLAN.md — Package management & centralized configuration (pyproject.toml, Settings extension)
- [ ] 02-PLAN.md — Structured logging (logging.py, replace print statements)
- [ ] 03-PLAN.md — Tortoise ORM migration (models, lifespan, Aerich)
- [ ] 04-PLAN.md — LLM abstraction & Neo4j cleanup (LLMService, remove hardcoded params)

### Phase 2: Vector Store
**Goal**: A validated semantic search layer exists over the TCM knowledge graph, enabling fuzzy and synonym-aware drug/symptom queries that pure Cypher CONTAINS matching cannot handle
**Depends on**: Phase 1
**Requirements**: RETR-01, RETR-02
**Success Criteria** (what must be TRUE):
  1. A Qdrant container runs via docker-compose and persists data across restarts
  2. All Drug, Ingredient, and Symptom nodes from Neo4j are embedded and indexed in Qdrant
  3. Querying a synonym pair (e.g., "人参" / "别直参") returns cosine similarity > 0.75 for at least 40 of 50 TCM synonym test pairs
  4. The data import pipeline writes to both Neo4j and Qdrant atomically — a re-run does not create duplicate vectors
**Plans**: 3 plans in 2 waves
**Completed**: 2026-04-02

Plans:
- [x] 01-PLAN.md — Infrastructure setup (Qdrant Docker, Settings extension, dependency install)
- [x] 02-PLAN.md — Embedding benchmark (50 TCM synonym pairs, pytest recall test)
- [x] 03-PLAN.md — VectorService + pipeline script (vector_service.py, embed_to_qdrant.py)
**UI hint**: no

### Phase 3: Tools + Hybrid Retrieval
**Goal**: All agent tools are defined as stable, tested, isolated functions, and hybrid retrieval merges vector and graph results via RRF — the tool layer is complete and independently verifiable before the agent is assembled
**Depends on**: Phase 2
**Requirements**: RETR-03, RETR-04, TOOL-01, TOOL-02, TOOL-03, TOOL-04, TOOL-05, TOOL-06
**Success Criteria** (what must be TRUE):
  1. `search_drug_by_name("黄芪")` returns structured drug details including source graph node ID (not just text)
  2. `search_drugs_by_symptom("脾虚")` returns a ranked list filtered by the current user's constitution profile
  3. `check_drug_conflicts(["人参", "藜芦"])` returns conflict pairs with severity (CRITICAL/WARNING/INFO) and reason text
  4. Hybrid retrieval for a fuzzy query (e.g., "补气的药") returns results combining vector hits and graph hits, ranked by RRF, with source annotation per result
  5. Every tool function returns a structured non-empty response even when no data is found (no silent None returns)
**Plans**: 4 plans in 3 waves

Plans:
- [ ] 00-PLAN.md — Wave 0: Test infrastructure (mock fixtures, conftest update, test scaffolds)
- [ ] 01-PLAN.md — Response models + Drug tools (TOOL-01, TOOL-02, TOOL-03, RETR-04)
- [ ] 02-PLAN.md — User tool + Hybrid retrieval (TOOL-04, RETR-03)
- [ ] 03-PLAN.md — Retrieval tool + Registry + Integration (TOOL-05, TOOL-06)

### Phase 4: ReAct Agent + Memory
**Goal**: The fixed three-branch pipeline is replaced by a ReAct agent that autonomously selects tools, enforces conflict detection as a non-bypassable state guard, and maintains cross-session user memory
**Depends on**: Phase 3
**Requirements**: AGNT-01, AGNT-02, AGNT-03, AGNT-04, MEMO-01, MEMO-02, MEMO-03, MEMO-04, MEMO-05, MEMO-06, SAFE-01, SAFE-02, SAFE-03
**Success Criteria** (what must be TRUE):
  1. A multi-entity query ("人参和附子能一起用吗?") resolves correctly via ReAct tool calls without the agent needing explicit routing instructions
  2. A response containing drug names cannot reach the END node unless `conflicts_checked: True` is present in AgentState — verified by test that bypasses the tool and checks the state guard
  3. After a session ends, starting a new session automatically injects the user's previously stored constitution and preferences without the user re-stating them
  4. The agent recovers when graph lookup returns empty — it automatically retries via vector retrieval rather than looping or returning nothing
  5. The agent halts after max_steps and returns a partial result rather than looping indefinitely
  6. The user can see and delete memories the system has stored about them via the API
**Plans**: TBD

### Phase 5: API + SSE Protocol
**Goal**: The chat API emits a typed, structured SSE event stream that exposes tool call progress and conflict warnings as first-class events — no silent stream closures, no untyped text blobs
**Depends on**: Phase 4
**Requirements**: APIL-01, APIL-02, APIL-03, APIL-04
**Success Criteria** (what must be TRUE):
  1. Every SSE response includes at minimum one `done` or `error` terminal event — no request can silently close the stream mid-response
  2. A tool invocation produces a `tool_call` event followed by a `tool_result` event visible in the raw SSE stream
  3. A conflict warning (CRITICAL severity) arrives as a structured `conflict_warning` SSE event with severity field — not embedded in `content` text
  4. The `/api/chat/stream` endpoint uses `astream_events(version="v2")` and the Swagger UI at `/docs` documents all event types
**Plans**: 3 plans in 2 waves

Plans:
- [ ] 05-01-PLAN.md — SSE Event Types + Helpers (SSEEventType enum, sse_event helper, Pydantic models)
- [x] 05-02-PLAN.md — Event Mapping Logic + Tests (map_astream_event, build_conflict_warning, unit tests)
- [ ] 05-03-PLAN.md — Chat Router Refactor (astream integration, terminal event guarantee, conflict warning injection)
**UI hint**: yes

### Phase 6: Frontend
**Goal**: Users interact with the system through a professional product-grade interface that shows AI reasoning steps, surfaces conflict warnings prominently, and lets users manage their sessions and stored memories
**Depends on**: Phase 5
**Requirements**: FRNT-01, FRNT-02, FRNT-03, FRNT-04, FRNT-05, FRNT-06, FRNT-07
**Success Criteria** (what must be TRUE):
  1. A user can create, rename, and delete chat sessions from a sidebar session list without reloading the page
  2. During a response, a collapsible panel shows each tool call in progress (e.g., "正在查询图谱: search_drug_by_name") before the final answer appears
  3. A CRITICAL conflict warning renders as a red card above the response text — not as inline text — and a WARNING renders as a yellow card
  4. A user can navigate to their profile page, see their current constitution, and initiate a re-assessment
  5. A user can navigate to their memory page, see what "小元" has remembered about them, and delete individual memories
**Plans**: 6 plans in 4 waves

Plans:
- [x] 06-00-PLAN.md — Wave 0: Test infrastructure (Vitest + @vue/test-utils + happy-dom)
- [ ] 06-01-PLAN.md — Pinia stores + Element Plus + Tailwind setup (FRNT-01)
- [ ] 06-02-PLAN.md — SSE composable + ConflictWarningCard + Chat.vue refactor (FRNT-02, FRNT-03, FRNT-04)
- [ ] 06-03-PLAN.md — Session management UI + backend APIs (FRNT-05)
- [ ] 06-04-PLAN.md — Profile page + navigation update (FRNT-06)
- [ ] 06-05-PLAN.md — Memories page + memory API integration (FRNT-07)
**UI hint**: yes

## Progress

**Execution Order:**
Phases execute in numeric order: 1 → 2 → 3 → 4 → 5 → 6

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Foundation | 0/5 | Ready to execute | - |
| 2. Vector Store | 3/3 | Complete | 2026-04-02 |
| 3. Tools + Hybrid Retrieval | 0/4 | Planned | - |
| 4. ReAct Agent + Memory | 0/TBD | Not started | - |
| 5. API + SSE Protocol | 1/3 | Planned | - |
| 6. Frontend | 0/6 | Planned | - |