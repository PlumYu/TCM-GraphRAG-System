# Feature Landscape

**Domain:** TCM Diagnostic Reasoning / Product Hardening / Teaching / DevOps
**Researched:** 2026-04-09
**Overall confidence:** MEDIUM-HIGH
**Milestone:** v3.0 -- features are additive to existing v2.1 system

## Existing v2.1 Capabilities (baseline)

Before categorizing v3.0 features, here is what v2.1 already delivers. These are NOT in scope for this research but define the foundation.

- JWT auth (register/login, `is_superuser` boolean flag)
- SSE streaming chat with ReAct Agent (max 5 tool calls, 11 SSE event types)
- Hybrid retrieval (vector + graph + RRF + cross-encoder reranking)
- Drug search by name/symptom (3 drug tools)
- 18-incompatibilities / 19-fears conflict detection (`conflict_guard` node)
- Mem0 user memory (constitution permanent, symptom 30-day TTL)
- Constitution assessment questionnaire (9 TCM types)
- Knowledge graph visualization (ECharts force-directed graph, keyword search)
- Session history management (list/rename/delete)
- Multi-format document upload (PDF/Word/TXT/MD) with async processing + SSE progress
- TCM-aware chunking (jieba + 416 term dictionary)
- Drug CRUD with 3-database sync (MySQL + Neo4j + Qdrant)
- Multi-provider LLM pool with tier routing (LIGHT/HEAVY) + health monitoring + failover
- VLM herb identification + tongue diagnosis
- Voice input (Web Speech API + ASR fallback)
- Cross-encoder reranking (bge-reranker-v2-m3)
- Reasoning path visualization (symptom -> syndrome -> treatment -> herb, 5-hop Cypher)
- Formula recommendation with constitution-based filtering
- Redis caching for retrieval results
- Source citations in tool responses (SourceCitation model)
- Admin panel (drug CRUD only, `is_superuser` gate)

### Current Authorization Model

Critical context: the existing auth system is binary (`is_superuser: bool`). There is no role field, no permission table, no role hierarchy. The `get_superuser` dependency just checks `user.is_superuser`. All other endpoints use `get_current_user` which only validates the JWT. This means RBAC requires a new role model + migration + permission enforcement layer.

### Current Graph Schema (Neo4j nodes)

- `Drug` -- connected via CONTAINS -> Ingredient, TREATS -> Symptom, CONFLICTS_WITH -> Drug
- `Ingredient` -- linked from Drug
- `Symptom` -- linked from Drug, connected via INDICATES -> SyndromeType
- `SyndromeType` -- connected via APPLIES -> TreatmentMethod
- `TreatmentMethod` -- connected via PRESCRIBES -> Formula
- `Formula` -- connected via COMPOSED_OF -> Drug
- `Constitution` -- linked via CONTRAINDICATED_FOR from Drug

This schema already supports the 5-hop reasoning path (Symptom -> SyndromeType -> TreatmentMethod -> Formula -> Drug). Formula modification (加减方) requires new nodes/edges (see Feature 3 below).

---

## Table Stakes

Features that v3.0 users (practitioners, students, admins) will expect. Missing = the system feels incomplete for its stated goals.

| # | Feature | Why Expected | Complexity | Depends On |
|---|---------|--------------|------------|------------|
| T1 | **RBAC 角色权限** (admin/doctor/student/patient) | Binary `is_superuser` is insufficient for a multi-user product. Doctors need to see patient records, students need read-only access to medical cases, patients should not access admin functions. Every multi-user medical system has role-based permissions. | **Medium** | Existing User model (migration) |
| T2 | **CI/CD 管线** (GitHub Actions: lint -> test -> build -> deploy) | No CI exists. Every commit could break the build without anyone knowing. 296 backend tests exist but are never run automatically. This is table stakes for any project claiming to be "production-ready." | **Low-Medium** | None |
| T3 | **管理后台增强** (user management + usage statistics) | Current admin panel only manages drugs. A multi-user product needs user list/activate/deactivate/role-assignment and basic usage stats (active users, query counts, popular topics). Without this, admins operate blind. | **Medium** | T1 (RBAC) |

---

## Differentiators

Features that set this product apart. These are the core v3.0 value propositions -- the reason this milestone exists.

| # | Feature | Value Proposition | Complexity | Depends On |
|---|---------|-------------------|------------|------------|
| D1 | **引导式多轮问诊** (structured interview: chief complaint -> accompanying symptoms -> tongue/pulse -> medical history) | Current system is a freeform chatbot. Real TCM diagnosis follows a structured protocol (望闻问切). A guided interview collects complete diagnostic information before reasoning, rather than trying to infer from a single vague question. This is the key differentiator vs generic medical chatbots. | **High** | Existing agent graph, triage_node |
| D2 | **证型推理** (syndrome differentiation based on graph relationships, not LLM guessing) | The system already has the 5-hop reasoning path in Neo4j (Symptom -> SyndromeType -> TreatmentMethod -> Formula -> Drug). But the agent currently just passes symptoms to tools and lets the LLM summarize. True 辨证论治 means: collect symptoms -> match syndrome patterns via graph traversal -> derive treatment principle -> recommend formula. The reasoning must be graph-driven, with the LLM as narrator, not decision maker. | **High** | D1 (interview collects symptoms), existing graph schema |
| D3 | **加减方推荐** (formula modification based on classic prescriptions + constitution/contraindication constraints) | Current formula recommendation is static: match symptoms -> return formula. Real TCM practice modifies formulas based on individual conditions: add herbs for specific sub-symptoms, remove herbs contraindicated for the patient's constitution, adjust doses for severity. This makes recommendations actionable rather than generic. | **High** | D2 (syndrome must be determined first), new Neo4j schema |
| D4 | **问诊记录导出 PDF** (consultation export with reasoning path and prescription) | Doctors and students need to save, print, and share consultation records. A PDF export containing the structured interview, syndrome differentiation reasoning path, and formula recommendation is the tangible output of the diagnostic process. | **Medium** | D1 + D2 + D3 (content to export) |
| D5 | **经典医案结构化录入和检索** (structured TCM case records input/search) | Classical medical cases (医案) are the training material of TCM education. Structured case records enable case-based reasoning: "patient with similar symptoms was treated with formula X by physician Y." This bridges historical TCM wisdom with modern retrieval. | **Medium-High** | T1 (role-based write access) |
| D6 | **知识图谱交互式探索增强** (enhanced interactive graph exploration) | Current graph view is a single keyword search returning a static force-directed graph. No click-to-expand, no filtering by node type, no path highlighting, no detail panel on click. For teaching and research use cases, the graph needs to be an exploration tool, not just a display. | **Medium** | Existing Graph.vue + ECharts |

---

## Feature Deep Dives

### D1: 引导式多轮问诊 (Guided Multi-Turn Interview)

**Expected behavior:**
1. User initiates a consultation (not just a chat question).
2. System enters "interview mode" -- a structured, multi-turn dialogue.
3. Interview follows the TCM diagnostic protocol (四诊):
   - **主诉 (Chief complaint):** "What brings you here today?" -- open-ended, captures primary concern.
   - **伴随症状 (Accompanying symptoms):** Targeted follow-up questions based on the chief complaint. E.g., if headache: "Is it the front, sides, or back? Sharp or dull? When does it occur?"
   - **舌脉 (Tongue/pulse):** Request tongue image (reuse VLM tongue diagnosis) or ask for self-described tongue/pulse characteristics.
   - **病史 (Medical history):** Allergies, chronic conditions, current medications, past TCM treatments.
4. System maintains a "consultation state" (slot-filling) that tracks what information has been collected and what is still needed.
5. Interview adapts -- if user provides a symptom in their first message, skip that category and move to the next.
6. When enough data is collected, transition to 证型推理 (D2).

**Implementation approach:**
- Extend `AgentState` with a `consultation` sub-state (interview phase, collected slots, missing slots).
- Add a new LangGraph sub-graph or modify the existing graph to include an "interview" node between triage and agent.
- The interview node uses a structured prompt with slot-filling logic. It does NOT use tools -- it is pure LLM-driven dialogue management with state tracking.
- Slot schema (Pydantic model): `ChiefComplaint`, `AccompanyingSymptoms` (list), `TongueFeatures`, `PulseDescription`, `MedicalHistory`.
- A new SSE event type `interview_progress` to show the frontend which slots are filled.
- Frontend: consultation mode UI (progress bar showing 4 stages, symptom tags as they are collected).

**Complexity drivers:**
- The interview must feel natural, not robotic. LLM prompt engineering for adaptive questioning.
- Edge cases: user refuses to answer, provides contradictory symptoms, wants to skip ahead.
- Graceful transition from interview mode to reasoning mode.

**Confidence:** MEDIUM. The slot-filling + LangGraph approach is well-established (MAGI framework, clinical chatbot literature 2025). Main risk is prompt engineering quality.

---

### D2: 证型推理 (Graph-Based Syndrome Differentiation)

**Expected behavior:**
1. After D1 collects symptoms, the system queries Neo4j to find matching syndrome patterns.
2. Matching is graph-driven: symptoms -> INDICATES -> SyndromeType. Multiple symptoms may indicate the same syndrome (voting/scoring).
3. The system presents the top 1-3 candidate syndromes with confidence scores.
4. For each syndrome, the reasoning path is displayed: "Your symptoms (headache, dizziness, irritability) collectively indicate 肝阳上亢 (Liver Yang Rising) via the following graph relationships..."
5. The LLM explains the reasoning in natural language but does NOT invent the syndrome -- it narrates the graph result.

**Implementation approach:**
- New tool `differentiate_syndrome` that takes a list of symptoms and queries:
  ```cypher
  MATCH (s:Symptom)-[:INDICATES]->(st:SyndromeType)
  WHERE s.name IN $symptoms
  WITH st, count(s) AS match_count, collect(s.name) AS matched_symptoms
  ORDER BY match_count DESC
  RETURN st.name, match_count, matched_symptoms
  LIMIT 5
  ```
- Scoring: `match_count / total_expected_symptoms_for_syndrome` gives a confidence percentage.
- Need to add `expected_symptom_count` property to SyndromeType nodes, or add TYPICAL_OF relationships from SyndromeType back to Symptom to compute the denominator.
- New response model `SyndromeDifferentiationResponse` with scored candidates.
- The agent uses this tool after the interview completes, then feeds the result to `find_formulas` (existing tool).

**Complexity drivers:**
- Graph schema may need enrichment. Current SyndromeType nodes may not have enough Symptom links for meaningful scoring.
- Need a curated dataset mapping syndromes to their typical symptom sets.
- Handling "partial matches" and "differential diagnosis" (multiple syndromes with overlapping symptoms).

**Confidence:** MEDIUM. The Cypher query pattern is straightforward. The risk is data quality -- how many Symptom -> SyndromeType edges exist in the current graph.

---

### D3: 加减方推荐 (Formula Modification)

**Expected behavior:**
1. Given a base formula (from D2's syndrome differentiation), the system recommends modifications:
   - **加 (Add):** Additional herbs for sub-symptoms not fully addressed by the base formula.
   - **减 (Remove):** Herbs in the base formula that are contraindicated for the patient's constitution or allergies.
   - **替 (Substitute):** Alternative herbs when a component is unavailable or contraindicated.
2. Each modification has a rationale grounded in graph relationships.
3. The final "modified formula" is checked through `conflict_guard` before presentation.

**Implementation approach:**
- New Neo4j relationship types:
  - `(:Formula)-[:ADD_FOR]->(:Symptom)` with `herb_name` property (or via intermediary node)
  - `(:Herb)-[:SUBSTITUTES]->(:Herb)` with `condition` property
  - OR: a `ModificationRule` node type connecting Formula, Symptom, and Herb with action type (add/remove/substitute)
- New tool `modify_formula` that takes: base formula, patient symptoms, patient constitution.
- Simpler approach (recommended for v3.0): store modification rules as structured properties on Formula nodes or in a dedicated MySQL table. Query pattern:
  1. Get base formula composition from graph.
  2. Check each herb against patient constitution contraindications (existing `CONTRAINDICATED_FOR` edges).
  3. For unaddressed sub-symptoms, query herbs that TREAT those symptoms and are compatible.
  4. Return: `{base: [...], additions: [{herb, reason}], removals: [{herb, reason}], substitutions: [{original, replacement, reason}]}`.

**Complexity drivers:**
- Modification rules are the hardest data to obtain. Classical texts describe modifications in prose, not structured rules.
- For v3.0, recommend a curated set of 20-30 common formulas with explicit modification rules, rather than trying to auto-generate rules for all formulas.
- Must integrate with existing `conflict_guard` to check the final modified formula.

**Confidence:** MEDIUM-LOW. The engineering is clear, but data curation is the bottleneck. Recommend scoping to the most common formulas initially.

---

### T1: RBAC 角色权限 (Role-Based Access Control)

**Expected behavior:**
1. Four roles: `admin`, `doctor`, `student`, `patient`.
2. Default registration creates `patient` role.
3. Permission matrix:

| Capability | admin | doctor | student | patient |
|-----------|-------|--------|---------|---------|
| Chat / consult | Yes | Yes | Yes | Yes |
| View own history | Yes | Yes | Yes | Yes |
| View patient records | Yes | Yes (assigned) | No | No |
| Create medical cases | Yes | Yes | No | No |
| View medical cases | Yes | Yes | Yes | No |
| Drug CRUD | Yes | No | No | No |
| User management | Yes | No | No | No |
| Usage statistics | Yes | Yes | No | No |
| Export PDF | Yes | Yes | Yes (own) | Yes (own) |
| Knowledge graph full access | Yes | Yes | Yes | Read-only |

4. Role is stored in the User model (new `role` field, enum: `admin/doctor/student/patient`).
5. JWT token includes the role claim.
6. FastAPI dependency functions enforce permissions per endpoint.

**Implementation approach:**
- Add `role: str` field to User model (Tortoise migration).
- Migrate existing `is_superuser=True` users to `role="admin"`, all others to `role="patient"`.
- Create `RoleEnum` and permission helper functions.
- Replace `get_superuser` dependency with `require_role(roles: list[str])` dependency factory.
- Keep `is_superuser` field temporarily for backward compatibility, derive from `role == "admin"`.
- Frontend: route guards check role from auth store. Menu items conditionally rendered.

**Why NOT use an external IAM (Keycloak, Auth0):**
- This is a self-hosted academic/research system, not a SaaS product. Adding Keycloak would require another Docker container, operational complexity, and is overkill for 4 static roles. FastAPI dependency injection is sufficient.

**Complexity:** MEDIUM. Migration is the riskiest part (data transformation). The permission logic is straightforward.

**Confidence:** HIGH. Standard FastAPI pattern, well-documented.

---

### D4: 问诊记录导出 PDF (Consultation Export)

**Expected behavior:**
1. After a completed consultation (D1 interview + D2 reasoning + D3 formula), user clicks "Export PDF."
2. PDF contains:
   - Patient info (anonymized if patient exports own record).
   - Interview summary (chief complaint, symptoms, tongue/pulse, history).
   - Syndrome differentiation reasoning path (graph visualization rendered as static image or structured text).
   - Recommended formula with modifications.
   - Conflict warnings if any.
   - Disclaimer text.
   - Generation timestamp and system version.
3. PDF is generated server-side and returned as a file download.

**Implementation approach:**
- Use **WeasyPrint + Jinja2** (HTML template -> PDF). Rationale:
  - The system already uses HTML/CSS (Vue frontend). Templates can be styled consistently.
  - WeasyPrint handles CJK (Chinese) text correctly with proper font configuration.
  - System dependency: `libpango`, `libcairo` (available via `apt-get` in Docker).
  - Alternative: **ReportLab** if system deps are problematic, but requires more verbose Python code for layout.
- Store consultation records in MySQL as a new `Consultation` model (links to User, session, and contains structured interview data + reasoning results).
- API endpoint: `GET /api/consultations/{id}/export-pdf`.
- PDF template includes the reasoning path as a structured list (not an ECharts image -- too complex to render server-side).

**Complexity:** MEDIUM. WeasyPrint is mature. CJK font handling needs testing. The main work is designing the Jinja2 template and the Consultation data model.

**Confidence:** HIGH. WeasyPrint + Jinja2 is a proven pattern.

---

### D5: 经典医案结构化录入和检索 (Structured TCM Case Records)

**Expected behavior:**
1. Doctors and admins can create structured case records with fields:
   - 患者信息 (age, gender, constitution type)
   - 主诉 (chief complaint)
   - 症状集合 (symptom list, tagged from graph entities)
   - 舌脉特征 (tongue/pulse description)
   - 辨证 (syndrome differentiation result)
   - 治法 (treatment method)
   - 处方 (formula + modifications)
   - 转归 (outcome/follow-up)
   - 来源 (classical text reference or clinical record)
2. Cases are searchable by: symptoms, syndrome type, formula name, source text.
3. During consultation, the agent can reference similar historical cases: "A patient with similar symptoms was documented in 《伤寒论》, treated with 桂枝汤..."
4. Students can browse cases for learning.

**Implementation approach:**
- New `CaseRecord` model in MySQL with structured fields.
- New Qdrant collection `case_records` for semantic search over case descriptions.
- New Neo4j node `CaseRecord` linked to Symptom, SyndromeType, Formula nodes for graph-based case retrieval.
- New agent tool `search_similar_cases` that combines vector similarity + graph traversal.
- Frontend: case record form (structured input with auto-complete from existing graph entities) + case browser view.
- Role-gated: only `doctor` and `admin` can create; `student` can read; `patient` cannot access.

**Complexity:** MEDIUM-HIGH. The data model is straightforward but the three-database sync pattern (same as Drug CRUD) needs to be replicated. Case search quality depends on good embeddings of case descriptions.

**Confidence:** MEDIUM. Engineering is clear. Data quality and curation effort are the unknowns.

---

### D6: 知识图谱交互式探索增强 (Enhanced Graph Exploration)

**Expected behavior:**
1. **Click-to-expand:** Click a node to fetch and display its immediate neighbors (1-hop expansion).
2. **Node detail panel:** Sidebar showing node properties when clicked (drug properties, symptom details, formula composition).
3. **Node type filtering:** Toggle visibility of node types (Drug, Symptom, Ingredient, SyndromeType, Formula).
4. **Path highlighting:** Highlight the reasoning path between two selected nodes.
5. **Search within graph:** Filter visible nodes by name without re-querying.
6. **Zoom controls and minimap:** For large graphs.
7. **Layout options:** Force-directed (current) + hierarchical (for reasoning paths) + circular.

**Implementation approach:**
- Keep ECharts (already in the stack). Adding NVL or Cytoscape.js introduces a new dependency. ECharts `graph` series supports all required interactions via its event API.
- New backend endpoint: `GET /api/graph/neighbors/{node_id}` -- returns 1-hop neighbors for a given node.
- Frontend state management: maintain a `graphStore` (Pinia) that accumulates nodes/links as user explores. `setOption` with merge mode to incrementally add data.
- Node click handler: `chart.on('click', handler)` -> fetch neighbors -> merge into existing data -> re-render.
- Detail panel: Vue component positioned absolutely, populated from the clicked node's data.
- Node type filtering: toggle categories in the ECharts legend (already partially supported by current categories array).
- Path highlighting: new backend endpoint `GET /api/graph/path?from=X&to=Y` using Cypher `shortestPath`.

**Complexity:** MEDIUM. Most of this is frontend work with the existing ECharts library. Backend endpoints are simple Cypher queries.

**Confidence:** HIGH. ECharts supports all these interactions. The current Graph.vue is a thin starting point that can be incrementally enhanced.

---

### T2: CI/CD 管线 (GitHub Actions Pipeline)

**Expected behavior:**
1. On every PR and push to `main`/`zhq_dev`:
   - **Backend:** `ruff check` -> `ruff format --check` -> `pytest` (with coverage)
   - **Frontend:** `npm run lint` -> `npm run test` -> `npm run build`
2. Path filtering: backend changes only trigger backend jobs, frontend changes only trigger frontend jobs.
3. Dependency caching: `uv` cache for Python, `node_modules` cache for frontend.
4. Status checks required for PR merge.

**Implementation approach:**
- Two workflow files: `.github/workflows/backend.yml` and `.github/workflows/frontend.yml`.
- Use `dorny/paths-filter@v3` for change detection.
- Backend job: Python 3.11, `uv sync`, ruff, pytest with `--cov`.
- Frontend job: Node LTS, `npm ci`, vitest.
- No deployment step in v3.0 (Docker Compose production config is out of scope per PROJECT.md).
- Service containers for tests: MySQL 8.4, Redis (both needed for backend tests). Neo4j and Qdrant are mocked in tests.

**Complexity:** LOW-MEDIUM. Standard GitHub Actions patterns. Main decision is whether to run tests with real databases (slower but more reliable) or mocks (faster but less coverage).

**Confidence:** HIGH. Well-documented, standard practice.

---

### T3: 管理后台增强 (Enhanced Admin Panel)

**Expected behavior:**
1. **User management:**
   - List all users (paginated, searchable by username/email)
   - View user details (registration date, role, last login, session count)
   - Change user role (dropdown: admin/doctor/student/patient)
   - Activate/deactivate user account
   - Reset user password (admin-generated temporary password)
2. **Usage statistics:**
   - Active users (daily/weekly/monthly)
   - Total queries (over time)
   - Popular search topics (aggregated from chat history)
   - Tool usage frequency (which tools are called most)
   - Average response latency
3. Dashboard view with summary cards and trend charts.

**Implementation approach:**
- Backend: new endpoints under `/api/admin/` for user CRUD and stats queries.
- Stats are aggregated from existing MySQL tables (ChatHistory, User) -- no new data collection needed for basic stats.
- Tool usage stats: parse from existing structured logs or add a lightweight audit table.
- Frontend: new Admin view with sub-tabs (Users, Statistics, Drugs). Reuse Element Plus table/chart components.
- Role-gated: `admin` only for user management, `admin` + `doctor` for viewing stats.

**Complexity:** MEDIUM. Mostly CRUD + aggregation queries. The statistics dashboard is the most work (frontend chart rendering).

**Confidence:** HIGH. Standard admin panel pattern.

---

## Anti-Features

Features to explicitly NOT build in v3.0.

| Anti-Feature | Why Avoid | What to Do Instead |
|--------------|-----------|-------------------|
| **电子处方 / 开药功能** (electronic prescriptions with dosages) | Medical device regulation (CFDA SaMD classification). Legal liability. The system recommends formulas, not prescriptions. Crossing this line changes regulatory classification entirely. | Clearly label all output as "educational reference." Never generate specific dosage instructions. Include medical disclaimer. |
| **实时视频问诊** (real-time video consultation) | WebRTC infrastructure, TURN servers, recording compliance. Not core to a RAG system. Solved better by dedicated telemedicine platforms. | Focus on async text/image/voice interaction. |
| **脉诊硬件集成** (pulse diagnosis hardware) | No standardized protocol. Proprietary hardware. High cost, low standardization. | Accept pulse descriptions as text input during the interview (D1). |
| **微服务拆分** (microservice architecture) | Current codebase is ~20K LOC. Monolith with good internal boundaries is appropriate. Microservices add operational complexity (K8s, service mesh) with no benefit at this scale. | Keep the monolith. Use module boundaries. |
| **移动端 App** (native mobile app) | Doubles frontend maintenance. Web-first is correct for this stage. | Ensure Vue 3 frontend is responsive. Consider PWA later. |
| **EHR/EMR 集成** (FHIR, HL7 integration) | Enterprise healthcare integration is a separate product category. Requires compliance infrastructure. | Support structured data import (CSV/JSON) for patient data. |
| **Docker Compose 生产配置** | Explicitly out of scope per PROJECT.md. CI/CD is the priority for v3.0. Production deployment config is a separate concern. | CI/CD (T2) handles build verification. Production config deferred. |
| **Prometheus + Grafana 监控** | Deferred per PROJECT.md. Usage statistics (T3) provides basic visibility. Full observability is v4.0. | Basic stats via admin panel (T3). Structured logging already exists. |
| **完整的教学模式** (full teaching mode with quizzes/assessment) | Overscopes v3.0. Case records (D5) and enhanced graph (D6) provide teaching value without building a full LMS. | Case browsing + graph exploration cover the teaching use case for v3.0. |
| **自动 formula modification from NLP** (auto-extracting modification rules from classical texts) | NLP extraction of modification rules from ancient Chinese medical texts is a research problem, not an engineering task. Accuracy is too low for clinical use. | Manually curate 20-30 common formula modification rules for v3.0. Expand later. |

---

## Feature Dependencies

```
D1 (guided interview) is foundational
    -> D2 (syndrome differentiation) requires symptoms from D1
        -> D3 (formula modification) requires syndrome from D2
            -> D4 (PDF export) requires consultation data from D1+D2+D3

T1 (RBAC) is foundational for authorization
    -> T3 (admin enhancement) requires T1 for role-based access
    -> D5 (case records) requires T1 for write-access gating

D6 (graph exploration) is independent -- can be built in parallel with anything.

T2 (CI/CD) is independent -- should be built FIRST to validate all subsequent work.

Full dependency graph:

T2 (CI/CD) ---------> [all subsequent phases benefit]

T1 (RBAC) ----------> T3 (admin enhancement)
                   |-> D5 (case records, write-access)

D1 (interview) -----> D2 (syndrome differentiation)
                   |-> D4 (PDF export, partial -- interview summary)

D2 (syndrome) ------> D3 (formula modification)
                   |-> D4 (PDF export, partial -- reasoning path)

D3 (modification) --> D4 (PDF export, complete)

D6 (graph enhance) -- [independent, parallel]
```

---

## Phase Structure Recommendation

Based on dependencies and risk analysis:

### Phase 1: CI/CD + RBAC (foundation)
- T2: CI/CD pipeline
- T1: RBAC roles

**Rationale:** These two features are independent of each other and independent of the diagnostic chain. CI/CD validates all subsequent work. RBAC unblocks admin enhancement and case records. Ship these first to build confidence.

### Phase 2: 辨证论治核心 (diagnostic reasoning chain)
- D1: Guided interview
- D2: Syndrome differentiation

**Rationale:** These are the highest-value, highest-complexity features. They change the agent's core behavior. Must be built together because D2 depends on D1's output.

### Phase 3: 方剂推荐 + 导出 (actionable output)
- D3: Formula modification
- D4: PDF export

**Rationale:** D3 depends on D2. D4 needs D1+D2+D3 to have complete data. These produce the tangible output of the diagnostic process.

### Phase 4: 教学 + 管理 (product completeness)
- D5: Case records
- D6: Graph exploration enhancement
- T3: Admin panel enhancement

**Rationale:** These are important but not blocking. Can be built in parallel. T3 depends on T1 (already done in Phase 1). D5 and D6 are largely independent.

---

## MVP Recommendation

### Must ship (in priority order):

1. **T2 - CI/CD** -- Zero ongoing cost, validates everything else, prevents regressions.
2. **T1 - RBAC** -- Unblocks multi-user features. Medium effort, high foundation value.
3. **D1 - Guided interview** -- Core differentiator. Without this, the system is still a freeform chatbot.
4. **D2 - Syndrome differentiation** -- Makes D1 meaningful. Graph-driven reasoning is the system's unique value.
5. **D3 - Formula modification** -- Turns generic formula recommendation into actionable TCM advice.

### Ship if time permits:

6. **D4 - PDF export** -- Tangible output. Medium effort.
7. **D6 - Graph exploration** -- High user impact for teaching/research use cases.
8. **T3 - Admin enhancement** -- Important for operations but not user-facing.

### Defer if scope is tight:

9. **D5 - Case records** -- Valuable but data-curation-heavy. Can ship as v3.1 follow-up.

---

## Risk Assessment by Feature

| Feature | Technical Risk | Data Risk | Effort | Notes |
|---------|---------------|-----------|--------|-------|
| T1 RBAC | Low | Low | 2-3 days | Standard pattern, clear migration path |
| T2 CI/CD | Low | None | 1-2 days | Standard GitHub Actions |
| T3 Admin | Low | Low | 3-4 days | CRUD + aggregation queries |
| D1 Interview | Medium | Low | 4-5 days | Prompt engineering quality is the risk |
| D2 Syndrome diff | Medium | **High** | 3-4 days | Depends on graph data quality/completeness |
| D3 Formula mod | Medium | **High** | 4-5 days | Modification rules need manual curation |
| D4 PDF export | Low | Low | 2-3 days | WeasyPrint is mature, CJK needs testing |
| D5 Case records | Medium | **High** | 4-5 days | 3-database sync pattern, data curation |
| D6 Graph explore | Low | Low | 3-4 days | Mostly frontend, ECharts supports it |

**Overall risk theme:** Technical implementation is well-understood for all 9 features. The dominant risk is **data quality and completeness** in Neo4j -- specifically, whether enough Symptom -> SyndromeType edges exist to support meaningful syndrome differentiation, and whether formula modification rules can be curated in reasonable time.

---

## Sources

- TCM syndrome differentiation + knowledge graph research (2025-2026): [arxiv.org](https://arxiv.org), [frontiersin.org](https://www.frontiersin.org)
- MAGI framework for structured medical interview agents: [arxiv.org (2504.18260)](https://arxiv.org/abs/2504.18260)
- FastAPI RBAC best practices: [kubeblogs.com](https://kubeblogs.com), [techprescient.com](https://techprescient.com)
- GitHub Actions CI/CD for monorepos: [oneuptime.com](https://oneuptime.com), [dev.to](https://dev.to)
- PDF generation (WeasyPrint vs ReportLab): WeasyPrint official docs, ReportLab documentation
- Interactive graph exploration (ECharts + Neo4j): [neo4j.com/docs/nvl](https://neo4j.com/docs/nvl/current/)
- TCM formula modification (加减方) knowledge graph modeling: [arxiv.org](https://arxiv.org)
- TCM case record structuring approaches: CNKI, PubMed TCM knowledge graph literature
