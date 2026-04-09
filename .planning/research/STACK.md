# Technology Stack

**Project:** TCM-GraphRAG-System v3.0 (New Feature Additions)
**Researched:** 2026-04-09
**Overall Confidence:** MEDIUM-HIGH

> This document covers ONLY the stack additions needed for v3.0 features.
> The existing v2.1 stack (FastAPI, LangGraph, Tortoise ORM, Vue 3, Neo4j, Qdrant, Redis, BGE embeddings, ModelPool, Mem0, etc.) is retained unchanged.

---

## Feature 1: Guided Multi-Round Consultation + Syndrome Reasoning + Formula Recommendation

### 1a. LangGraph Checkpointer (State Persistence for Multi-Round)

| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| `langgraph-checkpoint` | >= 2.0.25 | In-memory checkpointer (`MemorySaver`) for guided conversation state | Required by `interrupt()` API. Current codebase has NO checkpointer -- `build_react_agent_graph()` calls `builder.compile()` without one. Multi-round guided consultation needs pause/resume: ask chief complaint -> wait -> ask accompanying symptoms -> wait -> ask tongue/pulse -> wait -> reason. `MemorySaver` is sufficient for this project (single server, no horizontal scale). |

**Confidence:** HIGH -- LangGraph 1.1.4 (already installed) includes `langgraph.checkpoint.memory.MemorySaver` and `langgraph.types.interrupt` / `Command`. No version change needed, just enabling the checkpointer.

**Why not `PostgresSaver`:** Adds a PostgreSQL dependency to a project that uses MySQL + Neo4j + Qdrant + Redis. The project runs single-server; `MemorySaver` is sufficient. If horizontal scaling becomes needed later, migrate to `langgraph-checkpoint-postgres`.

**Why not `SqliteSaver`:** SQLite file-based persistence is unnecessary complexity for this scale. `MemorySaver` covers development and single-instance production.

**Integration point:** Modify `build_react_agent_graph()` in `backend/app/agent/graph.py`:
```python
from langgraph.checkpoint.memory import MemorySaver

def build_react_agent_graph():
    # ... existing graph construction ...
    checkpointer = MemorySaver()
    return builder.compile(checkpointer=checkpointer)
```

Invoke with `thread_id` (map to existing `session_id`):
```python
config = {"configurable": {"thread_id": session_id}}
```

### 1b. Guided Consultation State Machine (No New Deps)

The guided multi-round consultation (main complaint -> accompanying symptoms -> tongue/pulse -> medical history) is implemented as new LangGraph nodes using `interrupt()` from `langgraph.types`.

| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| `langgraph.types.interrupt` | (bundled in langgraph >= 1.1.4) | Pause graph execution to ask user structured questions | Native LangGraph API. No third-party dependency. Graph pauses at each diagnostic step, frontend displays structured question UI, user answers resume the graph with `Command(resume=answer)`. |
| `langgraph.types.Command` | (bundled in langgraph >= 1.1.4) | Resume graph with user input after interrupt | Complements `interrupt()`. Frontend sends answer via SSE endpoint, backend resumes graph at the interrupted node. |

**Confidence:** HIGH -- `interrupt()` and `Command` are core LangGraph APIs since v0.3.24, refined through 0.4.x and stable in 1.x.

**Architecture decision:** Build a **separate StateGraph** for guided consultation (do NOT merge into existing ReAct graph). Rationale:
1. The existing ReAct graph handles free-form Q&A with tool calls; guided consultation is a deterministic flow.
2. Separate graphs can evolve independently.
3. Triage node routes to the appropriate graph based on user intent or explicit "start consultation" action.

### 1c. Syndrome Reasoning (No New Deps)

Syndrome reasoning chain (Symptom -> SyndromeType -> TreatmentMethod -> Formula -> Drug) already exists in `graph_service.py::get_reasoning_path()`. v3.0 enhances this with:
- **New Cypher queries** for weighted syndrome scoring (count matching symptoms per syndrome type)
- **New Neo4j relationship types** (e.g., `HAS_MODIFICATION` for formula modifications)
- All done via existing `neo4j >= 5.15.0` driver -- no new dependencies.

### 1d. Formula Modification (Jia-Jian-Fang) (No New Deps)

Formula modification (adding/removing herbs from a base formula) requires:
- **New Neo4j nodes/relationships:** `Modification` nodes linked to `Formula` and `Drug` via `ADDS`/`REMOVES` relationships
- **New Cypher queries** in `graph_service.py`
- All done via existing Neo4j driver.

**No new Python or frontend dependencies for Feature 1.**

---

## Feature 2: RBAC Role-Based Access Control + PDF Export

### 2a. RBAC (No New Library -- Custom FastAPI Dependencies)

| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| (existing) FastAPI Depends | - | Role-based access control via dependency injection | FastAPI's DI system is the standard approach for RBAC. No third-party RBAC library needed. The project already has `get_current_user` and `get_superuser` in `deps.py`. Extend with a `RoleChecker` dependency class. |

**Confidence:** HIGH -- this is the industry-standard FastAPI RBAC pattern. No external library needed.

**Implementation approach:**

1. **Database:** Add `role` field to `User` model (Tortoise ORM):
   ```python
   role = fields.CharEnumField(UserRole, default=UserRole.PATIENT, description="User role")
   ```
   Enum: `ADMIN`, `PHYSICIAN`, `STUDENT`, `PATIENT`

2. **Dependency:** Create `RoleChecker` class in `deps.py`:
   ```python
   class RoleChecker:
       def __init__(self, allowed_roles: list[UserRole]):
           self.allowed_roles = allowed_roles

       async def __call__(self, user: User = Depends(get_current_user)) -> User:
           if user.role not in self.allowed_roles:
               raise HTTPException(status_code=403, detail="Insufficient permissions")
           return user
   ```

3. **Usage:** `Depends(RoleChecker([UserRole.ADMIN, UserRole.PHYSICIAN]))`

4. **JWT:** Add `role` to JWT claims (existing `create_access_token` in `security.py`) so frontend can show/hide UI elements without an extra API call.

**Why not Casbin / FastAPI-Permissions / Permit.io:** All overkill for 4-role system. Simple enum check in a dependency is clearer, faster, and has zero dependency footprint. Graduate to Casbin only if policy complexity exceeds "role -> endpoint" mapping (e.g., resource-level ACL, multi-tenancy).

**Migration:** Requires Aerich migration to add `role` column to `users` table. Default: `PATIENT` for existing users.

### 2b. PDF Export (Consultation Records)

| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| **WeasyPrint** | >= 63.0 | Generate PDF consultation records from HTML+CSS templates | Best approach for this project: the PDF content (patient info, symptoms, reasoning chain, prescription) maps naturally to HTML templates. Jinja2 renders the data into styled HTML, WeasyPrint converts to PDF. Strong CSS support ensures professional medical document layout. |
| **Jinja2** | >= 3.1.6 | HTML template rendering for PDF generation | Already a transitive dependency of FastAPI (via Starlette). Used to render consultation record templates with dynamic data before passing to WeasyPrint. |

**Confidence:** HIGH for WeasyPrint functionality, MEDIUM for CJK setup in Docker.

**CJK (Chinese) font handling:** WeasyPrint relies on system fonts via Pango/fontconfig. For Chinese PDF generation:
- **Development (Windows):** Chinese fonts (SimHei, Microsoft YaHei) are already available.
- **Docker/CI:** Must install CJK fonts in the container:
  ```dockerfile
  RUN apt-get install -y fonts-noto-cjk
  ```
- **Templates:** Specify font in CSS: `font-family: 'Noto Sans CJK SC', sans-serif;`

**Why not fpdf2 (v2.8.7):** fpdf2 is simpler but uses procedural layout (explicit x,y positioning). For medical documents with complex tables, headers, footnotes, and mixed Chinese/Latin text, HTML+CSS templating is far more maintainable and designer-friendly.

**Why not ReportLab:** Very powerful but steep learning curve and canvas-based API. WeasyPrint's HTML+CSS approach is faster to develop and easier to maintain for structured reports.

**Integration point:**
```python
# backend/app/services/pdf_service.py
from weasyprint import HTML
from jinja2 import Environment, FileSystemLoader

class PDFService:
    def __init__(self, template_dir: Path):
        self.env = Environment(loader=FileSystemLoader(template_dir))

    async def generate_consultation_pdf(self, consultation_data: ConsultationRecord) -> bytes:
        template = self.env.get_template("consultation_record.html")
        html_content = template.render(data=consultation_data)
        return HTML(string=html_content).write_pdf()
```

**New endpoint:** `GET /api/consultation/{session_id}/export-pdf`

---

## Feature 3: Classic Medical Case Records + Knowledge Graph Exploration

### 3a. Medical Case Structured Storage (No New Deps)

Classic medical cases (经典医案) are structured data stored in existing databases:
- **MySQL (Tortoise ORM):** New `MedicalCase` model with fields: patient_info, chief_complaint, symptoms, tongue_pulse, syndrome_type, treatment_principle, formula, modifications, outcome, source_text, source_author
- **Neo4j:** Case nodes linked to existing Symptom/SyndromeType/Formula/Drug nodes for graph-based case reasoning
- **Qdrant:** Case text embeddings for semantic case retrieval

All via existing drivers. No new dependencies.

### 3b. Knowledge Graph Interactive Exploration Enhancement

| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| (existing) **ECharts** | >= 6.0.0 | Enhanced interactive graph visualization | ECharts is already in the project (`frontend/src/views/Graph.vue`). The current implementation uses basic `graph` series with force layout. Enhancement adds: multi-hop expansion (click node -> load neighbors), path highlighting, node detail panel, filtering by node type. All achievable with existing ECharts graph API -- no new library. |

**Confidence:** HIGH -- ECharts graph series supports all needed interactions (click events, dynamic data loading, node styling, edge filtering) natively.

**Why NOT switch to Cytoscape.js, vis-network, or v-network-graph:**
1. ECharts is already integrated and working.
2. Switching visualization library introduces risk and rewrite effort for marginal benefit.
3. ECharts' graph series handles the project's scale (< 1000 visible nodes) easily.
4. Enhancement is about adding interaction logic (click handlers, API calls for neighbor expansion), not rendering capability.

**If ECharts graph series proves insufficient** (e.g., need WebGL for 10k+ nodes, or advanced layout algorithms like hierarchical/dagre), then consider **Cytoscape.js** (8.2.x) or **G6 by AntV** (5.x) as a targeted replacement. But this is unlikely given the project's data scale.

**Enhancement features (all with existing ECharts):**
1. **Click-to-expand:** Click node -> call `/api/graph/neighbors/{node_id}` -> merge new nodes/edges into chart
2. **Path highlighting:** Click two nodes -> highlight shortest path via Cypher query
3. **Node detail sidebar:** Click node -> show full drug/symptom/formula details in a side panel
4. **Filter controls:** Toggle node types (Drug/Symptom/Ingredient/SyndromeType/Formula) visibility
5. **Search suggestions:** Autocomplete from Neo4j node names

---

## Feature 4: CI/CD Pipeline (GitHub Actions)

### 4a. GitHub Actions Workflows

| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| **GitHub Actions** | - | CI/CD pipeline: lint -> test -> build -> deploy | Free for public repos, integrated with project's GitHub hosting. No external CI service needed. |
| `actions/checkout` | v4 | Checkout repository code | Standard action. |
| `actions/setup-python` | v5 | Set up Python 3.11 runtime | For backend lint/test/build. |
| `actions/setup-node` | v4 | Set up Node.js runtime | For frontend lint/test/build. |
| `actions/cache` | v4 | Cache pip/npm dependencies across runs | Reduce CI time by caching `~/.cache/uv` and `node_modules`. |

**Confidence:** HIGH -- GitHub Actions is the standard for projects hosted on GitHub.

### 4b. CI Pipeline Steps

**Backend job:**

| Step | Tool | Purpose |
|------|------|---------|
| Lint | `ruff check` (existing) | Pycodestyle, pyflakes, isort |
| Format check | `ruff format --check` (existing) | Verify code formatting |
| Type check | `mypy` or `ty` | Static type checking (NEW addition to dev deps) |
| Test | `pytest --cov` (existing) | Run 296+ tests with coverage |

**Frontend job:**

| Step | Tool | Purpose |
|------|------|---------|
| Lint | (TBD -- no ESLint currently configured) | Vue/TS linting |
| Test | `vitest run` (existing) | Run Vitest tests |
| Build | `vite build` (existing) | Verify production build succeeds |

**New dev dependency for CI:**

| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| **mypy** | >= 1.15.0 | Static type checking in CI | The project uses type annotations extensively but doesn't run type checking. Adding mypy to CI catches type errors before merge. `ty` is an alternative but less mature. |

**Confidence:** HIGH for CI setup, MEDIUM for mypy (may surface many existing type errors requiring initial triage).

### 4c. Test Service Dependencies in CI

The backend tests use mocks (verified from existing test structure), so no actual database services are needed in CI. If integration tests require real services, use GitHub Actions service containers:

```yaml
services:
  mysql:
    image: mysql:8.4
    env:
      MYSQL_ROOT_PASSWORD: root
      MYSQL_DATABASE: tcm_rag_test
    ports:
      - 3306:3306
  redis:
    image: redis:7.4-alpine
    ports:
      - 6379:6379
```

Neo4j and Qdrant service containers add ~2 min startup time; prefer mocked tests for CI speed.

---

## Alternatives Considered

| Category | Recommended | Alternative | Why Not Alternative |
|----------|-------------|-------------|---------------------|
| Conversation state | MemorySaver (in-process) | PostgresSaver | Adds PostgreSQL dependency; project is single-server |
| Conversation state | MemorySaver | Redis-backed checkpointer | No official `langgraph-checkpoint-redis`; custom implementation is maintenance burden |
| RBAC | Custom FastAPI deps | Casbin (pycasbin) | Overkill for 4-role system; adds policy file complexity |
| RBAC | Custom FastAPI deps | FastAPI-Permissions | Unmaintained, no async support |
| RBAC | Custom FastAPI deps | Permit.io / Auth0 FGA | External service dependency; project runs self-hosted |
| PDF generation | WeasyPrint | fpdf2 (2.8.7) | Procedural layout is harder for complex medical documents |
| PDF generation | WeasyPrint | ReportLab | Canvas API is harder to maintain than HTML+CSS templates |
| PDF generation | WeasyPrint | Playwright/Puppeteer PDF | Requires headless browser binary; heavier footprint |
| Graph visualization | ECharts (existing) | Cytoscape.js | Unnecessary library switch; ECharts covers the use case |
| Graph visualization | ECharts (existing) | v-network-graph (0.9.x) | Smaller ecosystem; ECharts already integrated |
| Graph visualization | ECharts (existing) | G6 by AntV (5.x) | Stronger for massive graphs but overkill here |
| Type checker | mypy | ty | ty is newer/faster but less mature; mypy has broader ecosystem support |
| CI | GitHub Actions | GitLab CI | Project is hosted on GitHub |

---

## Full Dependency Addition Plan

### New Production Dependencies

```toml
# Add to [project.dependencies] in backend/pyproject.toml

# PDF export (Feature 2b)
"weasyprint>=63.0",
"Jinja2>=3.1.6",       # likely already transitive; pin explicitly
```

**That's it for production deps.** All other features use existing dependencies:
- Guided consultation: LangGraph `interrupt()` + `MemorySaver` (already installed in langgraph >= 1.1.4)
- RBAC: Custom FastAPI dependency code (no library)
- Medical case records: Existing Tortoise ORM + Neo4j + Qdrant
- Graph exploration: Existing ECharts
- CI/CD: GitHub Actions (no Python dependency)

### New Dev Dependencies

```toml
# Add to [project.optional-dependencies.dev] in backend/pyproject.toml

"mypy>=1.15.0",        # Static type checking for CI
```

### Frontend -- No New Dependencies

All frontend features (consultation UI, role-based navigation, graph exploration enhancement, PDF download) use existing Vue 3 + Element Plus + ECharts stack.

### Infrastructure -- No Changes

Docker Compose remains unchanged (MySQL 8.4 + Neo4j 5.15 + Qdrant 1.17 + Redis 7.4).

### Environment Variables (add to .env)

```env
# No new required env vars for v3.0 features
# WeasyPrint uses system fonts, no configuration needed
# MemorySaver is in-process, no external service
```

### Database Migrations Required

| Migration | Description |
|-----------|-------------|
| `users` table | Add `role` column (`VARCHAR(20)`, default `'patient'`) |
| New `medical_cases` table | Structured medical case records |
| New `consultation_sessions` table | Guided consultation state/history |

---

## What NOT to Add

| Technology | Why Not |
|------------|---------|
| PostgreSQL | Project uses MySQL; adding Postgres for LangGraph checkpointer is unnecessary complexity |
| Casbin / OPA | 4-role RBAC does not need a policy engine |
| Celery / Dramatiq | No new async task queue needed; guided consultation is synchronous interrupt/resume |
| SSE library changes | Existing fetch-based SSE in `useSSEStream.ts` handles interrupt/resume |
| New graph visualization library | ECharts already handles the use case |
| Docker production config | Explicitly out of scope for v3.0 |
| Prometheus / Grafana | Explicitly out of scope for v3.0 |
| ESLint for frontend | Nice to have but not blocking; add if CI time allows |

---

## Integration Points with Existing Architecture

| New Capability | Integrates With | How |
|----------------|----------------|-----|
| MemorySaver checkpointer | `agent/graph.py` | Pass to `builder.compile(checkpointer=checkpointer)` |
| Guided consultation graph | `agent/graph.py` + `routers/chat.py` | New `build_consultation_graph()` + route selection in chat endpoint |
| `interrupt()` / `Command` | `agent/nodes.py` + `routers/chat.py` SSE | Consultation nodes call `interrupt()`, SSE emits structured question events, frontend sends `Command(resume=answer)` |
| RBAC `RoleChecker` | `deps.py` + all routers | New dependency function, applied via `Depends()` on protected endpoints |
| User `role` field | `models/user.py` + `core/security.py` | Add to model + JWT claims |
| WeasyPrint PDFService | `services/` + `routers/` | New service registered in lifespan, new export endpoint |
| Jinja2 templates | `backend/templates/` | New directory for HTML PDF templates |
| Medical case model | `models/` + `services/` + `tools/` | New Tortoise model + CRUD service + agent tool for case retrieval |
| ECharts enhancements | `frontend/src/views/Graph.vue` | Add click handlers, neighbor expansion API calls, detail sidebar |
| GitHub Actions | `.github/workflows/` | New workflow YAML files |

---

## VRAM Budget (Unchanged from v2.1)

v3.0 features add no new ML models or GPU workloads:
- BGE-large-zh-v1.5 (FP16): ~621 MB
- bge-reranker-v2-m3: ~300 MB
- Total: ~1 GB (unchanged)

---

## Sources

### Verified (HIGH confidence)
- [LangGraph 1.1.4 on PyPI](https://pypi.org/project/langgraph/) -- released 2026-03-31, `interrupt()` API stable
- [LangGraph 0.4.0 release notes](https://github.com/langchain-ai/langgraph/releases) -- `interrupt()` replaced `interrupt_before`/`interrupt_after`
- [LangGraph checkpoint docs](https://langchain.com) -- MemorySaver, PostgresSaver comparison
- [WeasyPrint 68.1 on PyPI](https://pypi.org/project/weasyprint/) -- released 2026-02-06
- [Jinja2 3.1.6 on PyPI](https://pypi.org/project/jinja2/) -- released 2025-03-05
- [fpdf2 2.8.7 on PyPI](https://pypi.org/project/fpdf2/) -- released 2026-02-27 (considered, not recommended)
- [FastAPI RBAC patterns](https://fastapi.tiangolo.com) -- DI-based role checking is standard
- [GitHub Actions docs](https://docs.github.com/en/actions) -- workflow configuration

### Verified with caution (MEDIUM confidence)
- [WeasyPrint CJK font support](https://doc.courtbouillon.org/weasyprint/) -- requires system fonts + fontconfig
- [ECharts graph series API](https://echarts.apache.org) -- click events, dynamic data loading
- [mypy on PyPI](https://pypi.org/project/mypy/) -- >= 1.15.0 for Python 3.11+ support

### Web research (LOW confidence, verify during implementation)
- [WeasyPrint vs fpdf2 vs ReportLab comparison](https://medium.com) -- community recommendations for FastAPI PDF generation
- [LangGraph guided conversation patterns](https://medium.com) -- interrupt-based multi-step flows
- [v-network-graph](https://www.npmjs.com/package/v-network-graph) -- considered but rejected in favor of existing ECharts
