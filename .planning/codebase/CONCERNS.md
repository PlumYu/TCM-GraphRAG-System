# Codebase Concerns

**Analysis Date:** 2026-04-04

---

## Tech Debt

**neo4j_id Placeholder (-1) Throughout Data Pipeline:**
- Issue: `neo4j_id` is hardcoded to `-1` as a placeholder in all tool responses and graph retrieval results because `get_drug_details()` in `graph_service.py` does not return the Neo4j internal node ID.
- Files:
  - `backend/app/tools/drug_tools.py` lines 36, 42, 72 — hardcoded in both error-path and happy-path returns
  - `backend/app/services/hybrid_retrieval.py` line 54 — graph results always get `neo4j_id: -1`
  - `backend/app/tools/responses.py` — `DrugDetailResponse`, `DrugSummary`, `HybridSearchResult` all default `neo4j_id=-1`
  - `backend/app/services/rrf.py` lines 34, 48 — explicitly skips `doc_id == -1`, so all graph-sourced results are **silently dropped** from RRF fusion
- Impact: Hybrid retrieval is broken for the graph leg — graph results never contribute to RRF ranking because their IDs are all `-1` and the deduplication guard skips them. This effectively makes "hybrid" retrieval single-source (vector only).
- Fix approach: Extend the `get_drug_details` and `find_drugs_by_symptom` Cypher queries to return `id(d) AS neo4j_id`, then propagate the real ID through `TCMGraphService` return dicts and update tool responses accordingly.

**Constitution Safety Filter Is a No-op:**
- Issue: `search_drugs_by_symptom` always sets `constitution_safe = True` regardless of user constitution. The `CONTRAINDICATED_FOR` relationship does not exist in Neo4j.
- Files:
  - `backend/app/tools/drug_tools.py` lines 68–69 — comment explicitly states "占位"
  - `backend/app/tools/responses.py` — `DrugSummary.constitution_safe` field exists but is never meaningfully populated
- Impact: The personalized constitution filtering advertised in the system prompt and CLAUDE.md is non-functional. Users with contraindicated constitutions receive no safety filtering from the tool layer (only from the LLM's text-based heuristic in the system prompt).
- Fix approach: Import `CONTRAINDICATED_FOR` edges during `import_risk_data.py`, then add a Cypher filter clause in `find_drugs_by_symptom` using `NOT (d)-[:CONTRAINDICATED_FOR]->(c:Constitution WHERE c.name IN $constitutions)`.

**Legacy Graph Dead Code:**
- Issue: `build_tcm_graph()` / `tcm_agent` (the legacy 3-node graph) is built and exported at module load time in `backend/app/agent/graph.py` line 129, but is never used by any router. All production traffic goes through `build_react_agent_graph()`.
- Files:
  - `backend/app/agent/graph.py` lines 48–81, 129 — `build_tcm_graph`, `route_triage`, `tcm_agent`
  - `backend/app/agent/nodes.py` — `extract_entities`, `retrieve_from_neo4j` nodes are only used by the legacy graph
- Impact: Dead code inflates module complexity, wastes startup time compiling an unused graph, and the unused nodes hold a live Neo4j driver reference.
- Fix approach: Remove `build_tcm_graph`, `route_triage`, `extract_entities`, `retrieve_from_neo4j`, and the `tcm_agent` export. Keep only the ReAct graph.

**Dual System Prompt Duplication:**
- Issue: The `小元` system prompt (7 rules) is copy-pasted verbatim in two places.
- Files:
  - `backend/app/routers/chat.py` lines 96–107 (stream endpoint)
  - `backend/app/routers/chat.py` lines 329–338 (non-stream endpoint)
- Impact: Any future prompt change must be applied in two places; currently they are already diverging (stream version includes body rule 7 "个性化体质提醒", non-stream version does not).
- Fix approach: Extract to `backend/app/agent/prompts.py` as a shared builder function (the file already exists and has `format_memory_context`).

**Singleton Initialization at Import Time:**
- Issue: Three service singletons are constructed at module import time, not lazily, and each constructor performs network I/O (Neo4j driver creation, SentenceTransformer model load, Qdrant client open).
- Files:
  - `backend/app/services/graph_service.py` line 170 — `tcm_graph = TCMGraphService()`
  - `backend/app/services/hybrid_retrieval.py` line 104 — `hybrid_retrieval = HybridRetrievalService()` (also instantiates a second `VectorService`)
  - `backend/app/services/llm.py` line 112 — `llm_service = LLMService()`
- Impact: `VectorService` is instantiated twice (once in `hybrid_retrieval.py`, once wherever else it is used directly), loading the 1.2 GB BGE model into VRAM twice. Import-time failures (e.g., Qdrant unreachable) crash the entire application before FastAPI can even start. Tests cannot import modules without live infrastructure.
- Fix approach: Wrap singletons in a lifespan-managed registry in `main.py`; pass services to routers via FastAPI dependency injection rather than direct module-level globals.

**No Database Migration System:**
- Issue: Aerich is installed (present in `.venv`) and `TORTOISE_ORM` config exists in `config.py`, but no migrations directory or `aerich.ini` is committed. Schema changes are applied only via `generate_schemas(safe=True)` which adds tables but never alters existing ones.
- Files:
  - `backend/app/main.py` line 30 — sole schema management is `generate_schemas(safe=True)`
  - `backend/app/core/config.py` lines 74–85 — `TORTOISE_ORM` defined for Aerich but unused
  - `backend/migrations/` — contains only an empty `models/` directory (no migration files)
- Impact: Any model change (e.g., adding a column, changing a field type) silently has no effect on existing databases. This is a production data integrity risk.
- Fix approach: Run `aerich init && aerich init-db` to generate the initial migration, commit the migration files, and remove or replace the `generate_schemas(safe=True)` call with `aerich upgrade` in the deployment workflow.

---

## Security Considerations

**CORS Wildcard in Production:**
- Risk: `allow_origins=["*"]` with `allow_credentials=True` is a CORS misconfiguration — browsers will reject credentialed requests to wildcard origins per the spec, but it signals the intent to expose the API to all origins.
- Files: `backend/app/main.py` lines 58–64
- Current mitigation: None.
- Recommendations: Restrict `allow_origins` to the specific frontend origin (e.g., `["http://localhost:5173"]` for dev, configured via an env var for production).

**Hardcoded Default Passwords in Config and Docker Compose:**
- Risk: `NEO4J_PASSWORD` defaults to `"tcm_password_123"` in `config.py`. The same password is set in `docker-compose.yml`. These values are committed to git.
- Files:
  - `backend/app/core/config.py` line 20 — `NEO4J_PASSWORD: str = "tcm_password_123"`
  - `docker-compose.yml` line 28 — `NEO4J_AUTH=neo4j/tcm_password_123`
  - `docker-compose.yml` line 13 — `MYSQL_ROOT_PASSWORD=root`
- Current mitigation: Overridable via `.env` (not committed), but the defaults are dangerously weak and exposed.
- Recommendations: Remove default values from `config.py` so `pydantic-settings` raises `ValidationError` if not set. Rotate the docker-compose example passwords to clearly fictional placeholder values.

**No Password Strength Validation:**
- Risk: The registration endpoint accepts any string as password with no minimum length or complexity requirement.
- Files: `backend/app/routers/auth.py` line 19 — `password: str` with no `Field(min_length=...)` constraint
- Current mitigation: Passwords are bcrypt-hashed; weak passwords can still be used.
- Recommendations: Add `Field(min_length=8)` to `UserCreate.password` and consider adding a complexity validator.

**JWT Has No Refresh Token Mechanism:**
- Risk: Access tokens expire after 24 hours (hardcoded default in `security.py`) with no refresh token. Users must re-authenticate after expiry. There is no token revocation mechanism.
- Files: `backend/app/core/security.py` lines 34–35
- Current mitigation: 24-hour window is long enough for most sessions.
- Recommendations: Add configurable `ACCESS_TOKEN_EXPIRE_HOURS` to `Settings`, implement a refresh token endpoint, or use token blacklisting via Redis for sensitive deployments.

**No LLM API Key Validation on Startup:**
- Risk: If `LLM_API_KEY` is empty or invalid, the application starts successfully but all chat requests fail at runtime with an opaque 500 error.
- Files: `backend/app/core/config.py` line 24, `backend/app/services/llm.py` line 62
- Current mitigation: `LLM_API_KEY` is `Required` in settings but the value is not probed against the API.
- Recommendations: Add a startup health probe to `main.py` lifespan that makes a minimal API call to verify the key is valid.

**All Database Ports Exposed to Host:**
- Risk: All three databases (MySQL 3306, Neo4j 7474/7687, Qdrant 6333/6334) bind to `0.0.0.0` on the host, not just `127.0.0.1`.
- Files: `docker-compose.yml` lines 9, 25–26, 39–40
- Current mitigation: Host firewall (if configured) may block external access.
- Recommendations: Change port bindings to `127.0.0.1:PORT:PORT` in docker-compose, or remove host port exposure entirely and use container networking for inter-service communication.

---

## Performance Bottlenecks

**BGE Model Loaded Twice:**
- Problem: `VectorService` is instantiated as a module-level singleton in `hybrid_retrieval.py` AND is also imported/used independently in `retrieval_tools.py`. This loads the 1.2 GB SentenceTransformer model into GPU/CPU memory twice.
- Files:
  - `backend/app/services/hybrid_retrieval.py` line 17 — `self.vector_service = VectorService()`
  - `backend/app/tools/retrieval_tools.py` — imports and constructs another `VectorService`
- Cause: No shared singleton pattern for `VectorService`; each consumer creates its own instance.
- Improvement path: Convert `VectorService` to a true singleton (like `TCMGraphService`) or manage it in the FastAPI lifespan.

**Synchronous Neo4j Driver in Async Context:**
- Problem: `TCMGraphService` uses the synchronous `neo4j.GraphDatabase.driver` and blocking `session.run()` calls, which are bridged to async via `asyncio.to_thread()` and `loop.run_in_executor()`.
- Files:
  - `backend/app/services/graph_service.py` lines 3, 16, 33–41 — sync driver
  - `backend/app/agent/nodes.py` line 217 — `asyncio.to_thread(_run_query)`
  - `backend/app/routers/graph.py` lines 21–23 — `loop.run_in_executor`
- Cause: The async Neo4j driver (`neo4j.AsyncGraphDatabase`) was not adopted.
- Improvement path: Migrate to `neo4j.AsyncGraphDatabase.driver` with `async with driver.session()` to eliminate thread-pool overhead under concurrent load.

**`get_chat_sessions` Makes N+1 DB Queries:**
- Problem: For each session ID returned by the `GROUP BY` query, a second query fetches the first message to generate the title. A user with 50 sessions triggers 51 database round trips.
- Files: `backend/app/routers/chat.py` lines 418–445
- Cause: No JOIN or subquery to fetch the first message in a single query.
- Improvement path: Use a window function (`ROW_NUMBER() OVER (PARTITION BY session_id ORDER BY created_at)`) or a subquery to retrieve the first user message in a single query.

**SentenceTransformer `show_progress_bar=True` in Production:**
- Problem: `embed_texts()` passes `show_progress_bar=True` to `model.encode()`, writing tqdm progress bars to stdout during every batch embedding operation.
- Files: `backend/app/services/vector_service.py` line 107
- Cause: Copy from offline script usage, not appropriate for a server context.
- Improvement path: Set `show_progress_bar=False` or make it configurable via a settings flag.

---

## Fragile Areas

**Conflict Guard Drug Name List Is Hardcoded and Incomplete:**
- Files: `backend/app/agent/nodes.py` lines 306–335
- Why fragile: `DRUG_LIST` contains 28 hardcoded drug names used by `_contains_drug_names` to decide whether to trigger the `conflict_guard_node`. Any drug not in this list bypasses the guard regardless of actual conflict data in Neo4j. Expanding the TCM dataset without updating this list creates silent safety gaps.
- Safe modification: Replace the static list with a runtime query that fetches all drug names from Neo4j or from Qdrant payload, caching the result at startup.
- Test coverage: `backend/tests/test_conflict_guard.py` exists but tests only against the hardcoded list; no test validates that database-present drugs not in the list are handled.

**`get_memory_by_id` Falls Back to Full Scan:**
- Files: `backend/app/services/memory_service.py` lines 303–322
- Why fragile: When `memory.get(memory_id)` fails (silently catches all exceptions), the code calls `memory.get_all()` and iterates all memories to find the target. This is O(N) with no user scoping — it reads every user's memories if `get_all()` without `user_id` returns global results.
- Safe modification: Eliminate the bare `except Exception` on line 312; if `mem0` does not support `.get()` by ID, call `get_all(user_id=user_id)` directly in the primary path.
- Test coverage: `backend/tests/test_memory_service.py` exists; the fallback path is likely not tested.

**SSE Stream Error Swallowing in `event_generator`:**
- Files: `backend/app/routers/chat.py` lines 139–193
- Why fragile: Two `except Exception: pass` blocks silently swallow serialization errors (line 142) and conflict-warning parse errors (line 192). A malformed tool result will produce a silent gap in the SSE stream with no logging, making debugging very difficult.
- Safe modification: Replace bare `pass` with at minimum a `logger.warning(...)` call. For the conflict warning parse (line 192), log the raw `output_str` that failed to parse.
- Test coverage: `backend/tests/test_sse_stream.py` exists but likely does not cover the error-swallowing paths.

**`detect_conflicts_in_text` Uses Full Text Substring Matching:**
- Files: `backend/app/services/graph_service.py` lines 133–166
- Why fragile: The conflict detection Cypher passes the full user input text (or space-joined drug name list) and checks if both drug names are substrings. This can produce false positives (e.g., "大黄" matching inside "大黄芪") or false negatives if drug names are not in the exact canonical form stored in Neo4j.
- Safe modification: Pass a structured list of drug names and use `d1.name IN $drugs AND d2.name IN $drugs` instead of `$text CONTAINS d1.name`.
- Test coverage: No test in `backend/tests/` specifically covers the substring false-positive case.

**Qdrant HTTPS Hardcoded to False:**
- Files: `backend/app/services/vector_service.py` line 53
- Why fragile: The `"https": False` is a hardcoded constant, not configurable via settings. Deploying Qdrant with TLS (e.g., behind a reverse proxy) requires a code change.
- Safe modification: Add `QDRANT_USE_TLS: bool = False` to `Settings` and pass `settings.QDRANT_USE_TLS` to the client kwargs.

---

## Known Bugs

**RRF Graph Leg Is Always Empty (Consequent of neo4j_id=-1):**
- Symptoms: Hybrid retrieval `merged_count` in logs always equals `vector_count`. Graph-only results are never surfaced.
- Files:
  - `backend/app/services/rrf.py` lines 34, 48 — `if doc_id == -1: continue`
  - `backend/app/services/hybrid_retrieval.py` line 54 — all graph results assigned `neo4j_id: -1`
- Trigger: Any call to `hybrid_retrieve()` via the retrieval tool.
- Workaround: None without code change.

**`done` Event Not Sent on Exception Path:**
- Symptoms: If the outer `try` block in `event_generator` raises before completing the `for` loop, the `else` branch (which sends the `done` event) is skipped. The `finally` block saves the DB record but the frontend never receives `done`, leaving `isStreaming = true` indefinitely.
- Files: `backend/app/routers/chat.py` lines 219–233 — Python `try/except/else/finally` semantics mean `else` is skipped when `except` fires
- Trigger: Any exception during agent stream processing.
- Workaround: Frontend `useSSEStream.ts` sets `isStreaming = false` in the `finally` block of `streamChat`, which partially mitigates the UI hang, but the stream reader loop ends on connection close, not on a `done` event.

**`session_id = "default"` Mixes All Users:**
- Symptoms: If any client sends `session_id=default` (the default query param), messages from different users with `session_id="default"` are stored under the same session ID key, though they are separated by `user_id` in queries.
- Files: `backend/app/routers/chat.py` lines 66, 254 — `session_id: str = "default"`
- Trigger: Any client that omits the `session_id` query parameter.
- Workaround: The ORM filter always includes `user_id`, so data is not actually cross-contaminated, but the frontend must generate a UUID per session rather than relying on the backend default.

---

## Test Coverage Gaps

**No Integration Tests for the ReAct Agent Graph:**
- What's not tested: The full `build_react_agent_graph()` pipeline with real (or mocked) tool calls, conflict guard triggering, and SSE event emission.
- Files: `backend/tests/test_react_integration.py` exists but scope is unclear without reading; `backend/app/agent/graph.py` and `backend/app/routers/chat.py` are complex paths.
- Risk: Regressions in the agent routing logic (e.g., `should_continue`, `conflict_guard_node`) go undetected.
- Priority: High

**No Tests for N+1 Query and Session Endpoints:**
- What's not tested: `get_chat_sessions` (N+1 query), `rename_session`, `delete_session`.
- Files: `backend/app/routers/chat.py` lines 413–527
- Risk: Performance regressions and access-control bugs (e.g., a user renaming another user's session) are undetected.
- Priority: High

**No Tests for Constitution Scoring Logic:**
- What's not tested: The 60-question pro-mode scoring formula and 9-question simple-mode in `update_user_constitution`.
- Files: `backend/app/routers/user.py` lines 39–97
- Risk: Formula bugs produce wrong constitution labels silently; the output directly affects drug safety recommendations.
- Priority: High

**Memory Service Fallback Path Untested:**
- What's not tested: The `get_memory_by_id` fallback to `get_all()` scan (lines 312–320), and the graceful degradation when `mem0ai` is not installed (returns `None` client).
- Files: `backend/app/services/memory_service.py`
- Risk: Silent failures in memory management; authorization bypass risk if fallback fetches global memories.
- Priority: Medium

---

## Dependencies at Risk

**`python-jose` for JWT:**
- Risk: `python-jose` has known vulnerabilities in older versions and limited maintenance activity. The widely recommended replacement is `PyJWT`.
- Impact: Potential JWT validation bypass if an unpatched version is in use.
- Migration plan: Replace `from jose import jwt` with `import jwt` (PyJWT) in `backend/app/core/security.py` and `backend/app/deps.py`; update `pyproject.toml`.

**`mem0ai` Soft Dependency:**
- Risk: `mem0ai` is imported inside a try/except with silent degradation (memory disabled). Version pinning and API stability are unknown; the `Memory` API shape is accessed via duck-typing with `result.get("results", [])` fallbacks suggesting API instability.
- Impact: Memory features silently disable on install failure with only a WARNING log.
- Migration plan: Move `mem0ai` to an optional extras group in `pyproject.toml` and document it clearly; add a startup-time check that logs at ERROR (not WARNING) if mem0 is expected but unavailable.

**MySQL 5.7 in Docker Compose:**
- Risk: MySQL 5.7 reached End of Life in October 2023. It no longer receives security patches.
- Impact: Known CVEs remain unpatched in production environments using this compose file.
- Migration plan: Upgrade `image: mysql:5.7` to `image: mysql:8.4` in `docker-compose.yml`. Verify charset and collation settings (`utf8mb4`) remain compatible.

---

## Scaling Limits

**Single-Process Embedding Model:**
- Current capacity: One BGE model instance per process (potentially two due to the duplicate instantiation bug).
- Limit: Concurrent embedding requests serialize on the single model; under load, embedding latency grows linearly. The model is CPU-bound if `EMBEDDING_DEVICE=cpu`.
- Scaling path: Move embedding to a dedicated microservice (e.g., a separate `embedding-service` container using the Qdrant inference API or a FastAPI wrapper), allowing horizontal scaling independent of the main API.

**In-Memory Agent State (No Persistence):**
- Current capacity: LangGraph agent state is held in-memory per request; there is no checkpointing.
- Limit: Long-running agent executions (5 iterations × tool call latency) cannot be resumed after process restart or timeout.
- Scaling path: Integrate LangGraph's built-in `SqliteSaver` or `PostgresSaver` checkpointer to persist agent state, enabling resumable and interruptible agent runs.

---

*Concerns audit: 2026-04-04*
