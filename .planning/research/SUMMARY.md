# Project Research Summary

**Project:** TCM-GraphRAG-System v3.0 (本草·循证)
**Domain:** TCM Diagnostic Reasoning / Product Hardening / Teaching / DevOps
**Researched:** 2026-04-09
**Confidence:** MEDIUM-HIGH

## Executive Summary

TCM-GraphRAG-System v3.0 is an incremental milestone on a mature v2.1 system. The core challenge is transforming the existing freeform ReAct chatbot into a structured diagnostic engine that follows the TCM protocol of 四诊 (four examinations). Research confirms this is achievable without replacing any existing infrastructure: the LangGraph `interrupt()` API enables deterministic multi-round consultation flows as a separate subgraph, the existing Neo4j 5-hop reasoning chain already supports syndrome differentiation with Cypher-based weighted scoring, and the existing four-database architecture (MySQL + Neo4j + Qdrant + Redis) handles all new data types via established patterns. The most important architectural insight is that guided consultation must be implemented as an independent LangGraph subgraph — not merged into the existing ReAct graph — to prevent state machine conflicts.

The recommended approach is a strict dependency-ordered four-phase build: (1) CI/CD pipeline + RBAC as foundational infrastructure that multiplies the value of every subsequent phase; (2) guided multi-turn consultation with the checkpointer architecture change as the single most invasive modification; (3) syndrome differentiation + formula modification as the graph-driven clinical reasoning chain; (4) case records, PDF export, admin panel, and enhanced graph visualization as product-completeness features that can be built in parallel. New production dependencies are minimal — only `weasyprint >= 63.0` and explicit `Jinja2` pinning are added; all other features use the existing stack.

The dominant risk across the entire v3.0 build is not technical but data quality: Neo4j must have sufficient `Symptom -[:INDICATES]-> SyndromeType` edges for meaningful syndrome scoring, and formula modification rules require manual curation from classical texts. The second highest risk is the RBAC migration, which touches the existing authentication chain at every layer (database model, JWT payload, frontend store, route guards) and must be executed as a conservative multi-step migration rather than a one-time switch. Both risks are mitigated by addressing them explicitly in the earliest phases before any dependent features are built.

## Key Findings

### Recommended Stack

v3.0 makes minimal additions to the proven v2.1 stack. The existing LangGraph 1.1.4 installation already includes `MemorySaver`, `interrupt()`, and `Command` — no version upgrade is required, only enabling these capabilities. `WeasyPrint >= 63.0` (HTML-to-PDF with CJK support) and explicit `Jinja2 >= 3.1.6` pinning are the only new production dependencies. `mypy >= 1.15.0` is added as a dev dependency for CI type checking. All other v3.0 features — guided consultation, RBAC, syndrome tools, formula modification, medical case records, enhanced graph exploration — use existing libraries and patterns.

**Core new technologies:**
- `langgraph.checkpoint.memory.MemorySaver`: in-process checkpointer enabling `interrupt()`/`Command` for guided consultation — already installed, zero new deps
- `langgraph.types.interrupt` + `Command`: pause/resume mechanism for deterministic multi-step flows — bundled in LangGraph >= 1.1.4
- `WeasyPrint >= 63.0`: HTML+CSS to PDF with Chinese font support — requires system-level cairo/pango libs in Docker
- `Jinja2 >= 3.1.6`: HTML template rendering for PDF — likely already a transitive dep, now explicit
- `mypy >= 1.15.0`: static type checking for CI — dev dependency only
- GitHub Actions: CI/CD pipeline — no Python dependency, free for public repos

**What NOT to add:** PostgreSQL (for LangGraph checkpointer), Casbin/OPA (RBAC policy engine), Celery/Dramatiq (task queue), Cytoscape.js / v-network-graph (graph visualization), Prometheus/Grafana (observability), or any new frontend framework.

### Expected Features

Research identified 3 table-stakes features (expected by users for a multi-user medical system), 6 differentiators (the v3.0 value propositions), and a clear set of anti-features to explicitly avoid.

**Must have (table stakes):**
- **T1: RBAC 角色权限** (admin/doctor/student/patient) — binary `is_superuser` is insufficient for a multi-user product; every multi-user medical system has role-based permissions
- **T2: CI/CD 管线** (GitHub Actions: lint -> test -> build) — 296 tests exist but are never run automatically; table stakes for any production-ready project
- **T3: 管理后台增强** (user management + usage statistics) — admins currently operate blind; requires T1 RBAC as prerequisite

**Should have (differentiators):**
- **D1: 引导式多轮问诊** — transforms the system from a freeform chatbot to a protocol-driven diagnostic tool (主诉 -> 伴随 -> 舌脉 -> 病史)
- **D2: 证型推理** — graph-driven syndrome differentiation (Cypher-based weighted matching), not LLM guessing
- **D3: 加减方推荐** — formula modification with constitution constraints and conflict checking; turns generic recommendations into actionable TCM advice
- **D4: 问诊记录导出 PDF** — tangible output of the diagnostic process for doctors and students
- **D5: 经典医案结构化录入和检索** — case-based reasoning using historical TCM cases
- **D6: 知识图谱交互式探索增强** — click-to-expand, path highlighting, node detail panel for teaching/research

**Defer (out of v3.0 scope):**
- Electronic prescriptions with dosages (regulatory/liability boundary)
- Real-time video consultation (separate product category)
- Microservice architecture (monolith with good internal boundaries is correct at this scale)
- Native mobile app (web-first, consider PWA later)
- Prometheus/Grafana monitoring (deferred to v4.0)
- Full teaching mode with quizzes/assessment (overscopes v3.0)
- Auto-extraction of formula modification rules from classical texts via NLP (research problem, not engineering task)

### Architecture Approach

All v3.0 features are additive to the existing layered architecture (Router -> SSE Layer -> Agent -> Tools -> Services -> Models -> Core). The most invasive change is introducing the LangGraph `MemorySaver` checkpointer: the existing `react_agent = build_react_agent_graph()` is a module-level singleton in `routers/chat.py`; with a checkpointer, graph compilation must move to the `lifespan` phase and be accessed via `request.app.state.react_agent`. Guided consultation is implemented as a separate `ConsultationGraph` (independent `StateGraph` with `InquiryState`) that never shares state with the ReAct `AgentState`.

**Major components (new or significantly modified):**
1. `agent/inquiry_graph.py` + `agent/inquiry_state.py` + `agent/inquiry_nodes.py` [NEW] — deterministic 4-phase consultation subgraph using `interrupt()`/`Command`; isolated from main ReAct loop
2. `tools/syndrome_tools.py` [NEW] + `services/graph_service.py` [EXTEND] — `infer_syndrome` tool with weighted Cypher query scoring symptoms against `SyndromeType` nodes
3. `services/formula_modification_service.py` [NEW] — formula modification pipeline: syndrome -> base formula -> apply add/remove rules from Neo4j `Modification` nodes -> mandatory conflict check
4. `core/rbac.py` [NEW] + `models/user.py` [MODIFY] + `deps.py` [MODIFY] — `UserRole` enum + `RoleChecker` callable dependency + `role` field migration with `is_superuser` backward compatibility
5. `services/report_service.py` [NEW] + `routers/report.py` [NEW] + `templates/` [NEW] — WeasyPrint + Jinja2 PDF generation offloaded to thread pool via `asyncio.to_thread()`
6. `services/case_service.py` [NEW] + `models/medical_case.py` [NEW] — three-database sync pattern (MySQL + Neo4j + Qdrant) replicated from existing `DrugManagementService`
7. `api/sse_events.py` [EXTEND] — 4 new event types: `inquiry_question`, `inquiry_progress`, `syndrome_result`, `formula_recommendation`
8. `agent/state.py` [EXTEND] — 3 new fields: `syndrome_result`, `formula_modifications`, `inquiry_data` (backward-compatible TypedDict extension)
9. `frontend/src/views/Graph.vue` [MODIFY] — data-driven ECharts category mapping (Map replaces if-else chain) + click-to-expand + shortest-path highlighting
10. `.github/workflows/ci.yml` [NEW] — lint -> backend-test (MySQL + Redis service containers) -> frontend-lint-test pipeline

### Critical Pitfalls

Research identified 6 critical pitfalls (risk of rewrites, data corruption, or system-wide breakage) and 10 moderate/minor pitfalls.

1. **Consultation state machine conflicts with ReAct loop** — If guided consultation nodes are added to the existing `AgentState` graph, the deterministic 4-phase flow collides with LLM-driven tool routing. Prevention: implement as a fully independent LangGraph subgraph (`build_inquiry_graph()`), never share state with `AgentState`, disable tool binding in consultation nodes.

2. **RBAC migration breaks all existing user authentication** — The existing auth chain (`is_superuser` bool -> `get_superuser` dep -> `admin.py` endpoints -> JWT without role claim -> frontend without role state) is tightly coupled at every layer. Prevention: 5-step gradual migration — add `role` field with `default="patient"`, run data migration script, build `RoleChecker` alongside `get_superuser`, migrate endpoints one-by-one, only then remove `is_superuser`. JWT `role` claim must have `payload.get("role", "patient")` fallback for old tokens.

3. **Syndrome reasoning falls back to LLM guessing** — The path of least resistance is to pass collected symptoms to the LLM in a prompt rather than executing the Cypher weighted-match query. This destroys the system's core value (graph-grounded explainability). Prevention: every syndrome diagnosis must include at least one `source="graph"` citation; if the graph returns empty results, surface the gap explicitly rather than letting the LLM fill it.

4. **Formula modification bypasses conflict detection** — The existing `conflict_guard_node` only fires within the ReAct loop via `should_continue` routing. The consultation subgraph's formula modification output never passes through this guard. Prevention: formula modification service must call conflict detection as a mandatory final step before returning results; use a structured `check_formula_conflicts(drug_list: list[str])` tool rather than relying on natural-language drug name extraction.

5. **PDF export blocks the async event loop** — WeasyPrint is CPU-intensive and synchronous. Calling it directly in an `async def` route blocks SSE streams for all concurrent users. Prevention: always wrap PDF generation in `await asyncio.to_thread(generate_pdf_sync, data)` with a 30-second timeout.

6. **Medical case data becomes a retrieval island** — If medical cases are stored only in MySQL without Qdrant embeddings and Neo4j relationships, the hybrid retrieval pipeline cannot surface them. Prevention: replicate the exact three-database sync pattern from `DrugManagementService` — MySQL (primary), Neo4j (`Case` nodes linked to `SyndromeType`/`Formula`/`Symptom`), Qdrant (`medical_cases` collection).

## Implications for Roadmap

All four research files converge on the same 4-5 phase structure. The ordering is driven by hard feature dependencies (D1 -> D2 -> D3 -> D4) and infrastructure multiplier effects (CI/CD and RBAC benefit every subsequent phase).

### Phase 1: Infrastructure Foundations (CI/CD + RBAC)

**Rationale:** T2 (CI/CD) and T1 (RBAC) are independent of each other and of the entire diagnostic reasoning chain. CI/CD must come first — it provides automated verification for all subsequent code changes and catches regressions immediately. RBAC must come before any feature that distinguishes users by capability (case records, admin panel, teaching mode). Both have no upstream feature dependencies and are the lowest-risk starting points.
**Delivers:** Automated lint/test/build pipeline; four-role permission system; groundwork for admin enhancement (T3)
**Addresses:** T2 (CI/CD), T1 (RBAC)
**Avoids:** Pitfall 2 (RBAC migration breaking auth), Pitfall 9 (user role data inconsistency), Pitfall 8 (GPU tests blocking CI), Pitfall 15 (RBAC performance)
**Key risks:** Aerich migration for `role` field; JWT backward compatibility for old tokens; GitHub Actions service container setup for MySQL + Redis

### Phase 2: Checkpointer + Guided Multi-Turn Consultation

**Rationale:** Introducing `MemorySaver` and moving graph compilation from module-level to `lifespan` is the single most invasive architectural change in v3.0. It modifies `agent/graph.py`, `routers/chat.py`, and `main.py` simultaneously. This must be done as a complete, isolated phase before any features built on top of it. The consultation subgraph (`InquiryState`, 4 interview nodes, `interrupt()`/`Command`) is the foundation that syndrome differentiation (Phase 3) depends on for its symptom input.
**Delivers:** LangGraph checkpointer enabling stateful multi-turn flows; structured 4-stage interview (chief complaint, accompanying symptoms, tongue/pulse, medical history); 2 new SSE event types; new API endpoints (`/chat/inquiry/start`, `/chat/inquiry/answer`)
**Addresses:** D1 (guided interview)
**Uses:** `langgraph.checkpoint.memory.MemorySaver`, `langgraph.types.interrupt`, `langgraph.types.Command` (all already installed)
**Avoids:** Pitfall 1 (consultation/ReAct state machine conflict), Pitfall 10 (frontend consultation/chat state conflicts), Pitfall 14 (consultation timeout and abort handling)
**Key risks:** Migrating `react_agent` from module-level to `app.state`; validating SSE stream compatibility with `interrupt()`/resume cycle; independent `consultationStore.ts` to avoid `chatStore` state pollution

### Phase 3: Syndrome Differentiation + Formula Modification

**Rationale:** D2 (syndrome differentiation) requires the collected symptom list from D1 (Phase 2). D3 (formula modification) requires the syndrome result from D2. These two are a strict chain that cannot be reordered. Building them in the same phase avoids a partial state where syndrome results exist without the modification capability that gives them clinical value. The `conflict_guard` integration for formula modification must be built simultaneously — not as a follow-up.
**Delivers:** `infer_syndrome` agent tool with Neo4j weighted Cypher scoring; `SyndromeDifferentiationResponse` model; `FormulaModificationService` with Neo4j `Modification` node schema; structured conflict check tool; 2 new SSE event types; 3 new `AgentState` fields
**Addresses:** D2 (syndrome differentiation), D3 (formula modification)
**Uses:** Existing `neo4j >= 5.15.0` driver, existing `graph_service.py` patterns, existing `conflict_guard_node`
**Avoids:** Pitfall 3 (LLM guessing syndrome instead of graph reasoning), Pitfall 4 (formula modification bypassing conflict detection), Pitfall 11 (new Neo4j node types missing indexes/constraints)
**Key risks:** Neo4j data quality — number of existing `Symptom -[:INDICATES]-> SyndromeType` edges; manual curation scope for formula modification rules (recommend 20-30 common formulas for v3.0)

### Phase 4: Product Completeness (Case Records + PDF Export + Admin + Graph Exploration)

**Rationale:** D4 (PDF export) requires the consultation data from D1+D2+D3. D5 (case records) requires T1 RBAC for write-access gating. T3 (admin enhancement) requires T1 RBAC. D6 (graph exploration) is fully independent. All four features can be built in parallel by different developers since they share no internal dependencies. This grouping avoids blocking them on each other while ensuring all their prerequisites (Phases 1-3) are complete.
**Delivers:** WeasyPrint/Jinja2 PDF consultation records with reasoning path; three-database-synced medical case records with semantic search; admin user management + usage statistics; ECharts click-to-expand graph, path highlighting, node detail panel
**Addresses:** D4 (PDF export), D5 (case records), T3 (admin enhancement), D6 (graph exploration)
**Uses:** `WeasyPrint >= 63.0`, `Jinja2 >= 3.1.6`, existing ECharts, existing DrugManagementService sync pattern
**Avoids:** Pitfall 5 (PDF blocking event loop — use `asyncio.to_thread()`), Pitfall 6 (case records not integrated into retrieval pipeline), Pitfall 7 (ECharts hardcoded categories breaking on new node types), Pitfall 12 (teaching/patient mode behavioral drift)
**Key risks:** WeasyPrint CJK font handling in Docker (`apt-get install fonts-noto-cjk`); three-database sync data consistency for case records; ECharts category Map migration without breaking existing Drug/Ingredient/Symptom rendering

### Phase Ordering Rationale

- **CI/CD first:** Every subsequent commit benefits from automated quality checks. Without it, regressions from the invasive Phase 2 checkpointer change would go undetected.
- **RBAC first:** Every new endpoint in Phases 2-4 needs role-based access. Building RBAC after features means retrofitting permissions, which is higher risk.
- **Checkpointer before consultation features:** Moving `react_agent` from module-level to `app.state` is a cross-cutting refactor that affects every route using the agent. It must stabilize before building on top of it.
- **D1 -> D2 -> D3 is a hard chain:** Syndrome differentiation needs interview symptoms; formula modification needs syndrome results. No reordering is possible.
- **Phase 4 features are parallel:** PDF, cases, admin, and graph exploration share no internal dependencies and can be assigned to different developers within the same phase.

### Research Flags

Phases likely needing deeper research during planning:
- **Phase 2 (Checkpointer + Consultation):** The `interrupt()`/`Command` resume cycle with SSE streaming has subtle edge cases (client disconnect mid-consultation, `MemorySaver` behavior under concurrent sessions). Recommend a spike/prototype before full implementation.
- **Phase 3 (Syndrome Differentiation):** Neo4j data quality audit is a prerequisite — must run `MATCH (s:Symptom)-[:INDICATES]->(st:SyndromeType) RETURN count(*)` to understand existing edge coverage before committing to graph-based reasoning.
- **Phase 4 (Case Records):** Formula modification rule curation is an open-ended data task. Must define which 20-30 formulas to cover before starting the service implementation.

Phases with standard patterns (skip research-phase):
- **Phase 1 (CI/CD + RBAC):** GitHub Actions CI for Python+Node monorepo is completely standard. FastAPI `RoleChecker` dependency pattern is documented and stable. Aerich migration procedures are well-established.
- **Phase 4 (PDF + Admin + Graph):** WeasyPrint + Jinja2, admin CRUD endpoints, and ECharts event API are all well-documented with clear implementation paths rooted in existing project code.

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack | HIGH | Minimal new deps; all additions verified on PyPI with release dates. WeasyPrint CJK in Docker is MEDIUM (requires testing in CI before committing). |
| Features | MEDIUM-HIGH | Table stakes and differentiators are well-reasoned from domain analysis. Data curation effort (syndrome edges, formula modification rules) is genuinely unknown — quantitative gap. |
| Architecture | HIGH | Based on direct source code reading of existing agent, service, and tool layers. Integration points are specific and testable. Anti-patterns are code-grounded. |
| Pitfalls | HIGH | All 6 critical pitfalls derive from reading actual source code (specific file + line references). RBAC migration path and checkpointer refactor risks are concrete, not speculative. |

**Overall confidence:** MEDIUM-HIGH

### Gaps to Address

- **Neo4j data completeness:** Unknown how many `Symptom -[:INDICATES]-> SyndromeType` edges exist in the current graph. Run audit query before Phase 3 planning. If fewer than ~50 edges exist, syndrome differentiation will have poor coverage and must be preceded by a dedicated data enrichment sprint.
- **Formula modification rule curation scope:** Curating modification rules for classical formulas requires TCM domain expertise. Must decide in Phase 3 planning whether to scope to 20-30 common formulas or defer D3 to v3.1.
- **WeasyPrint + CJK in Docker validation:** Works on Windows with system fonts, but requires explicit `fonts-noto-cjk` in Docker. Must be validated in CI before committing to WeasyPrint for production PDF generation.
- **Frontend ESLint gap:** No ESLint currently configured. If TypeScript type errors accumulate in v3.0 frontend additions, this gap may need addressing during Phase 1.
- **mypy initial triage:** Adding `mypy >= 1.15.0` to CI may surface many existing type errors. Recommend running mypy locally as a pre-flight check before adding as a required CI gate.

## Sources

### Primary (HIGH confidence)
- Project source code (direct read): `agent/graph.py`, `agent/state.py`, `agent/nodes.py`, `services/graph_service.py`, `tools/registry.py`, `tools/responses.py`, `models/user.py`, `core/security.py`, `deps.py`, `main.py`, `routers/chat.py`, `routers/admin.py`, `api/sse_events.py`, `stores/chatStore.ts`, `stores/authStore.ts`, `views/Graph.vue`, `tests/conftest.py`
- LangGraph 1.1.4 on PyPI (released 2026-03-31) — `interrupt()` API stable, `MemorySaver` included
- WeasyPrint 68.1 on PyPI (released 2026-02-06) — CJK font support via fontconfig
- Jinja2 3.1.6 on PyPI (released 2025-03-05)
- FastAPI official docs — DI-based RBAC dependency injection pattern
- GitHub Actions docs — workflow configuration, service containers for MySQL + Redis

### Secondary (MEDIUM confidence)
- MAGI framework for structured medical interview agents (arxiv.org 2504.18260) — slot-filling consultation pattern
- WeasyPrint CJK font support docs (doc.courtbouillon.org) — requires system fonts + fontconfig
- FastAPI RBAC best practices (kubeblogs.com, techprescient.com)
- LangGraph HITL docs (langchain.com) — MemorySaver vs PostgresSaver comparison
- TCM syndrome differentiation knowledge graph research (arxiv.org, frontiersin.org 2025-2026)
- ECharts graph series API (echarts.apache.org) — click events, dynamic data loading

### Tertiary (LOW confidence — verify during implementation)
- WeasyPrint vs fpdf2 vs ReportLab comparison (medium.com) — community recommendations for FastAPI PDF generation
- LangGraph guided conversation patterns (medium.com) — interrupt-based multi-step flows
- TCM formula modification knowledge graph modeling (arxiv.org) — 加减方 Neo4j schema approaches

---
*Research completed: 2026-04-09*
*Ready for roadmap: yes*
