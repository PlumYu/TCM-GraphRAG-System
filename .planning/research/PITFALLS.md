# Domain Pitfalls

**Domain:** RAG System Upgrade (Document Management, Multimodal AI, Task Queues, Multi-Model LLM)
**Project:** TCM-GraphRAG-System v2.0
**Researched:** 2026-04-04

---

## Critical Pitfalls

Mistakes that cause rewrites, data loss, or silent system degradation.

---

### Pitfall 1: Orphaned Vectors on Document Update/Delete

**What goes wrong:** When adding document management (upload/edit/delete), the system updates MySQL and Neo4j but leaves stale vectors in Qdrant. Deleted or updated documents continue to appear in retrieval results indefinitely.

**Why it happens:** The current codebase has no `source_doc_id` or `version_hash` in Qdrant payloads. The `stable_point_id()` function in `vector_service.py` generates IDs from `label:name` hashes, which works for the fixed drug dataset but breaks for user-uploaded documents where content changes but the filename stays the same. There is no deletion API exposed, and no mapping table from document to chunk IDs.

**Consequences:**
- Users delete a document but its content keeps appearing in RAG answers
- Updated documents produce duplicate or contradictory retrieval results
- Vector index grows unbounded over time, degrading search quality and increasing latency

**Prevention:**
1. Design the document ingestion pipeline with explicit `source_doc_id` and `content_hash` in every Qdrant payload from day one
2. Maintain a `document_chunks` mapping table in MySQL (`doc_id -> [chunk_point_ids]`) to enable precise deletion
3. On document update: delete all old chunk points by ID list, then re-embed and upsert new chunks
4. Add a periodic reconciliation job that compares Qdrant point counts against the document-chunk mapping to detect drift

**Detection:** Compare `get_collection_count()` against the sum of expected chunks from the mapping table. A growing delta indicates orphaned vectors.

**Phase mapping:** Must be addressed in the Document Management phase, before any upload/edit/delete API is exposed.

---

### Pitfall 2: Embedding Model Change Invalidates Entire Vector Index

**What goes wrong:** Upgrading the embedding model (e.g., from BGE-large-zh-v1.5 to a newer version, or adding a multimodal embedding model) without rebuilding all existing vectors creates a split vector space. Old vectors and new vectors occupy incompatible geometric spaces, causing retrieval to return near-random results for queries that cross the boundary.

**Why it happens:** The current system has no concept of embedding model versioning. `VECTOR_DIMENSION = 1024` is hardcoded. There is no metadata field tracking which model produced each vector. A partial re-index leaves old-model vectors mixed with new-model vectors in the same collection.

**Consequences:**
- Retrieval quality drops catastrophically and silently (the system still returns results, just wrong ones)
- No way to detect the problem without manual inspection -- unlike a crash, this failure is invisible
- Full re-index of all data is required, which for user-uploaded documents could take hours

**Prevention:**
1. Store `embedding_model_version` in every Qdrant point payload
2. Use blue-green indexing: build a new collection (`tcm_drugs_v2`) in the background while the old collection serves traffic, then atomically swap the search target
3. Never mix vectors from different models in the same collection
4. Add a "golden set" validation: a fixed set of 20-30 known-good queries with expected top-3 results, run automatically after any re-index to catch quality regressions

**Detection:** Run the golden set queries after any embedding-related change. If Precision@3 drops below the baseline threshold, block deployment.

**Phase mapping:** Must be designed before the Document Management phase (since new documents will be embedded), and enforced during any LLM/embedding model upgrade.

---

### Pitfall 3: Celery Task Submission Blocking the FastAPI Event Loop

**What goes wrong:** Calling `task.delay()` or `task.apply_async()` directly from an `async` FastAPI route blocks the event loop. If the Redis/RabbitMQ broker is slow or temporarily unreachable, the entire API becomes unresponsive -- not just the document upload endpoint, but all endpoints including chat.

**Why it happens:** Celery's task submission is synchronous and performs network I/O to the broker. FastAPI routes are async by default. Developers often assume `.delay()` is non-blocking because it "just sends a message," but it actually opens a connection, serializes the task, and waits for broker acknowledgment.

**Consequences:**
- A 2-second broker hiccup freezes all concurrent SSE chat streams and API responses
- Under load, thread pool exhaustion cascades into full API unavailability
- Difficult to reproduce in dev (single user, local Redis) but catastrophic in any multi-user scenario

**Prevention:**
1. Always wrap Celery task submission in `asyncio.to_thread()` or `run_in_threadpool()` from Starlette
2. Set explicit broker connection timeouts: `broker_connection_timeout=5`, `broker_connection_retry_on_startup=True`
3. Add a circuit breaker: if broker is unreachable, return HTTP 503 with a retry-after header instead of hanging
4. Consider using `arq` (async-native task queue built on Redis) instead of Celery to avoid the sync/async impedance mismatch entirely, given that the project is fully async FastAPI

**Detection:** Load test with concurrent chat streams while submitting document processing tasks. Monitor event loop lag (asyncio debug mode or `aiomonitor`).

**Phase mapping:** Architecture decision needed before the Task Queue phase. The sync-vs-async choice affects all downstream implementation.

---

### Pitfall 4: Singleton Services Block New Module Testing and Hot-Reload

**What goes wrong:** Adding new services (document parser, image recognition, task queue) while the existing codebase uses module-level singleton instantiation (`hybrid_retrieval = HybridRetrievalService()` at line 104 of `hybrid_retrieval.py`) makes it impossible to import any module without triggering network I/O to all three databases and loading the 1.2 GB BGE model into GPU memory.

**Why it happens:** The current architecture instantiates services at import time as module-level globals. Every new module that imports from `tools/` or `services/` triggers the entire initialization chain. The `VectorService` is already instantiated twice (documented in CONCERNS.md), and adding more services compounds the problem.

**Consequences:**
- Tests cannot import a single tool or service without live MySQL, Neo4j, Qdrant, and a CUDA GPU
- Adding a document parser service that imports `VectorService` creates a third BGE model instance (~1.8 GB additional VRAM)
- CI/CD becomes impossible without a full infrastructure stack
- Development iteration slows dramatically -- any syntax error in a new service requires reloading all models

**Prevention:**
1. Refactor singletons to use FastAPI's `lifespan` + `app.state` pattern BEFORE adding any new services
2. Create `Depends()` functions that lazily retrieve services from `app.state`
3. Use `app.dependency_overrides` in tests to inject mocks
4. This refactoring must be the first task in v2.0 -- it is a prerequisite for testable new features

**Detection:** Try writing a unit test for a new service that imports from `app.tools`. If it requires Docker containers running, the problem is confirmed.

**Phase mapping:** Must be resolved in Phase 1 (stability/quality) before any new service modules are added.

---

### Pitfall 5: Chinese Document Chunking Destroys Semantic Units

**What goes wrong:** Applying standard English-centric text splitting (fixed token count, whitespace-based boundaries) to Chinese medical texts cuts through multi-character terms (e.g., splitting "黄芪" into separate chunks), destroys the meaning of classical formulations, and produces chunks where the TCM terminology is fragmented beyond recognition.

**Why it happens:** Chinese text has no whitespace word boundaries. TCM texts use specialized terminology (e.g., "君臣佐使" prescription hierarchy, "四气五味" property classifications) that standard NLP tokenizers do not recognize as semantic units. PDF extraction from TCM reference books often destroys table structures (herb-property-dosage tables) into unreadable text streams.

**Consequences:**
- Embedded chunks produce poor vector representations because the semantic meaning is destroyed
- Retrieval returns fragments that confuse the LLM, increasing hallucination
- Classical formula references (e.g., "四君子汤" containing "人参、白术、茯苓、甘草") are split across chunks, making the system unable to retrieve complete prescriptions

**Prevention:**
1. Use Chinese-aware text splitters that recognize Chinese punctuation (`。！？；`) as primary boundaries
2. Implement heading-aware chunking: TCM documents have clear hierarchical structure (药名 -> 性味归经 -> 功效 -> 用法用量) that should define chunk boundaries
3. For PDF parsing, use layout-aware tools (e.g., Docling, marker) that preserve table structures
4. Add domain-specific term protection: maintain a TCM terminology dictionary and ensure known compound terms are never split
5. Benchmark chunking strategies with Precision@K on a test query set before deploying to production

**Detection:** Sample 50 random chunks from a newly ingested document and manually verify that no TCM terms are split. Automate by checking chunks against the drug name dictionary in MySQL.

**Phase mapping:** Document Management phase. The chunking strategy design is a prerequisite before implementing the upload pipeline.

---

### Pitfall 6: RRF Graph Leg Bug Compounds with New Data Sources

**What goes wrong:** The existing `neo4j_id=-1` bug (documented in CONCERNS.md) silently drops all graph results from RRF fusion. Adding document management creates a third retrieval source (user documents), but if it is integrated into the same broken RRF pipeline, the entire multi-source fusion is fundamentally unreliable.

**Why it happens:** `rrf.py` lines 34 and 48 skip any result with `doc_id == -1`. All graph results currently have `neo4j_id: -1`. Adding a new document source without fixing this first means building on a broken foundation -- the "hybrid" in hybrid retrieval is a lie.

**Consequences:**
- New document retrieval results may also be dropped if they inherit the same ID pattern
- Debugging retrieval quality becomes impossible because the baseline (graph+vector fusion) is already broken
- Users see inconsistent results: sometimes graph knowledge appears (when it happens to match a vector result), sometimes it doesn't

**Prevention:**
1. Fix the `neo4j_id=-1` bug BEFORE adding any new retrieval sources
2. Propagate real Neo4j node IDs from Cypher queries: `RETURN id(d) AS neo4j_id`
3. Design document retrieval with proper unique IDs from the start (MySQL `document_chunk.id`)
4. Add logging to RRF that explicitly reports how many results from each source contributed to the final ranking

**Detection:** Check `hybrid_retrieval` logs: if `merged_count` always equals `vector_count`, graph results are being dropped.

**Phase mapping:** Must be fixed in Phase 1 (stability) -- it is the highest-impact existing bug and blocks meaningful retrieval quality improvements.

---

## Moderate Pitfalls

---

### Pitfall 7: Agent Tool Count Explosion Degrades LLM Reasoning

**What goes wrong:** The current agent has 5 tools. Adding document management tools (upload, search-documents, manage-index), multimodal tools (identify-herb-image, voice-to-text), and new retrieval tools could push the count to 12+. Each tool's schema and description is injected into every LLM call, bloating the system prompt and confusing the model's tool selection.

**Why it happens:** LangGraph's `ToolNode` and `llm.bind_tools()` pass all registered tools to every LLM invocation. The model must read and discriminate between all tool descriptions on every turn. Chinese-language tool descriptions are longer than English equivalents, exacerbating token usage.

**Prevention:**
1. Group tools by domain and use a router pattern: the triage node selects a tool subset based on intent
2. Keep the core diagnostic agent lean (5-7 tools max)
3. Create separate subgraphs for document management and image recognition -- these are administrative functions, not diagnostic queries
4. Write concise, unambiguous tool descriptions -- test that the LLM selects the correct tool for 20 representative queries

**Detection:** Monitor tool selection accuracy: if the LLM calls `search_drug_by_name` when it should call `retrieve_hybrid`, the tool set is too noisy.

**Phase mapping:** Agent architecture decision needed before adding any new tools (Document Management or Multimodal phase).

---

### Pitfall 8: Multimodal Image Model Competes for GPU Memory with BGE

**What goes wrong:** Adding an image recognition model (e.g., a fine-tuned ResNet/Swin Transformer for herb identification) to the same GPU that runs the BGE embedding model causes VRAM exhaustion. The BGE model uses ~621 MB (FP16). A ViT-based image model adds 300-1200 MB. Combined with the existing double-instantiation bug, total VRAM usage could exceed available GPU memory.

**Why it happens:** The current `VectorService` loads the BGE model at import time and holds it in VRAM permanently. An image recognition service would do the same. There is no VRAM budget management or model scheduling.

**Prevention:**
1. Fix the double-instantiation bug first (VectorService created twice)
2. Implement a model registry that tracks VRAM usage and enforces a budget
3. Consider running image recognition as a separate service (or at minimum a separate process) with its own GPU allocation
4. Use model offloading: load the image model on-demand, process the image, then unload -- herb identification is a low-frequency operation compared to embedding queries
5. Profile actual VRAM usage with `torch.cuda.memory_summary()` before and after adding new models

**Detection:** Monitor GPU memory usage in production. Set alerts at 80% VRAM utilization.

**Phase mapping:** Multimodal phase. Architecture decision needed before loading any new models.

---

### Pitfall 9: Celery Workers Cannot Share Tortoise ORM Connections

**What goes wrong:** Celery workers run in separate processes. Tortoise ORM connections initialized in FastAPI's `lifespan` are not available to Celery workers. Attempting to use Tortoise models inside a Celery task raises "Tortoise not initialized" errors, or worse, creates connection pool exhaustion if each task initializes its own connection.

**Why it happens:** Tortoise ORM is designed for async contexts and manages connections via an event loop. Celery workers are synchronous by default and run their own processes. The two share Python code (models, schemas) but not runtime state.

**Prevention:**
1. Use a separate, synchronous database client inside Celery workers (e.g., raw `asyncmy` with `asyncio.run()`, or a sync ORM like SQLAlchemy for the worker process)
2. Alternatively, use `arq` which runs in an async context and can share the same Tortoise initialization pattern
3. Keep Celery tasks focused on I/O-heavy work (file parsing, embedding generation) and use callback APIs to update the FastAPI-managed database
4. Never import FastAPI app modules directly into Celery tasks -- share only pure data models and schemas

**Detection:** Run a document processing Celery task and check for "Tortoise not initialized" errors or connection pool warnings in worker logs.

**Phase mapping:** Task Queue phase. Architecture decision required before implementing workers.

---

### Pitfall 10: Multi-Model LLM Routing Produces Inconsistent Response Formats

**What goes wrong:** Different LLM providers (Qwen, GLM, DeepSeek, Claude, GPT, Ollama local models) return different structured output formats, handle tool calling differently, and have different failure modes. The agent's `should_continue` routing logic assumes a single response format. Switching models mid-conversation or using different models for different query types produces parsing errors or silent behavioral changes.

**Why it happens:** The current `LLMService` uses a single `ChatOpenAI` instance with OpenAI-compatible interface. This works for Qwen/GLM/DeepSeek which all support the OpenAI API. But Claude uses a different API, Ollama has its own quirks with tool calling, and local models may not support structured outputs at all. The `PROVIDER_CONFIGS` dict at `llm.py` line 25 assumes all providers share the same `ChatOpenAI` interface.

**Prevention:**
1. Define a `LLMProvider` Protocol with abstract methods for `call`, `stream`, and `bind_tools`
2. Implement provider-specific adapters that normalize responses to a common format before reaching the agent
3. Test tool-calling behavior for each new provider with the existing 5 tools before integrating into the agent graph
4. For Ollama/local models: validate that they can reliably produce tool calls in the expected JSON schema -- many small models fail at structured output
5. Implement a confidence-based fallback: if the primary model fails tool calling, escalate to a known-good provider

**Detection:** Run the agent integration test suite against each new provider. Track tool-call parse failure rates per provider.

**Phase mapping:** LLM Strategy phase. Provider adapters must be implemented before adding new models to the routing pool.

---

### Pitfall 11: No Database Migration System Blocks Schema Evolution

**What goes wrong:** Adding document management requires new MySQL tables (`documents`, `document_chunks`, `processing_jobs`). The current codebase uses `generate_schemas(safe=True)` which only creates missing tables but never alters existing ones. Any schema change to existing tables (adding columns, changing types) silently has no effect.

**Why it happens:** Aerich is configured in `pyproject.toml` but never initialized (no migration files exist, documented in CONCERNS.md). The team has been operating on a "fresh database" assumption.

**Prevention:**
1. Initialize Aerich before adding any new models: `aerich init-db` to create the baseline migration
2. Use `aerich migrate` for all subsequent schema changes
3. Add migration verification to the startup health check
4. Never use `generate_schemas(safe=True)` as the sole schema management strategy in a system that will evolve

**Detection:** Add a column to an existing model, restart the app, and check if the column exists in the database. If it doesn't, migrations are not working.

**Phase mapping:** Phase 1 (stability). Must be resolved before adding any new ORM models.

---

### Pitfall 12: File Upload Without Size/Type Validation Creates Security and Stability Risks

**What goes wrong:** Accepting arbitrary file uploads for document processing without validation allows: oversized files that exhaust server memory during parsing, malicious file types that exploit PDF/Word parser vulnerabilities, and zip bombs or deeply nested documents that hang the parser.

**Why it happens:** Developers focus on the "happy path" (valid PDF upload) and defer validation to later. The current codebase has no file handling at all, so there is no existing pattern to follow.

**Prevention:**
1. Enforce file size limits at the FastAPI route level (`File(..., max_size=50_000_000)`) and in nginx/reverse proxy
2. Validate MIME types by checking file magic bytes, not just the extension
3. Run document parsing in a sandboxed subprocess with CPU and memory limits (via `resource` module or container cgroups)
4. Set parsing timeouts: if a document takes more than 60 seconds to parse, kill the task and report an error
5. Quarantine uploaded files: store in a temp directory, validate, parse, then move to permanent storage only on success

**Detection:** Upload a 500 MB PDF and observe if the API hangs or OOMs. Upload a `.pdf` file that is actually a zip bomb.

**Phase mapping:** Document Management phase. Validation must be implemented before the upload endpoint is exposed.

---

## Minor Pitfalls

---

### Pitfall 13: SSE Stream Breaks When Agent Takes Too Long

**What goes wrong:** Adding document-retrieval tools or multimodal processing to the agent increases per-turn latency. If a tool call takes more than the SSE connection timeout (typically 30-60 seconds at the reverse proxy level), the stream is silently dropped. The frontend shows a perpetual loading state.

**Prevention:**
1. Send periodic SSE heartbeat events (e.g., `event: heartbeat\ndata: {}\n\n` every 15 seconds) to keep the connection alive
2. Configure reverse proxy timeouts to accommodate the longest expected tool call
3. The existing `done` event bug (not sent on exception path, documented in CONCERNS.md) must be fixed first

**Phase mapping:** Stability phase, before adding any slow tools.

---

### Pitfall 14: Hardcoded Drug List Becomes a Maintenance Nightmare

**What goes wrong:** The `DRUG_LIST` in `nodes.py` (28 hardcoded names) controls conflict guard activation. When users upload new drug documents, those drugs bypass conflict checking entirely because they are not in the list.

**Prevention:**
1. Replace the static list with a runtime query that fetches all drug names from Neo4j at startup, cached with a TTL
2. Or switch to a pattern-based approach: if the agent calls any drug-related tool, always run conflict guard regardless of specific names

**Phase mapping:** Should be fixed in Phase 1 (stability) since it is an existing fragility.

---

### Pitfall 15: Multimodal Input Changes the Agent State Schema

**What goes wrong:** Adding image inputs (herb photo) or voice inputs requires changing the `AgentState` to carry binary data or file references. LangGraph's `AgentState` uses typed `Annotated` fields with reducers. Adding incompatible field types without updating reducers causes runtime crashes that only manifest when multimodal input is actually sent.

**Prevention:**
1. Pre-process multimodal inputs outside the agent graph: image -> text description, voice -> text transcript
2. Feed the text result into the existing `AgentState.messages` as a `HumanMessage` with metadata
3. Do not store raw binary data in the graph state -- store file references (URLs/paths) and let tools load the data when needed

**Phase mapping:** Multimodal phase. State schema design must precede tool implementation.

---

### Pitfall 16: Local Model (Ollama) Cold Start Latency Surprises Users

**What goes wrong:** Ollama keeps models in VRAM for 5 minutes by default, then unloads them. If a user sends a query after the model has been unloaded, the first response takes 10-30 seconds as the model reloads from disk, but subsequent responses are fast. This inconsistent latency confuses users and may trigger SSE timeouts.

**Prevention:**
1. Set `OLLAMA_KEEP_ALIVE` to a longer duration or use a warm-up ping on a schedule
2. Send a "model loading" SSE event to the frontend so users see feedback
3. Profile cold-start latency for each model size and set SSE timeouts accordingly

**Phase mapping:** LLM Strategy phase.

---

## Phase-Specific Warnings

| Phase Topic | Likely Pitfall | Mitigation |
|-------------|---------------|------------|
| Stability/Quality (Phase 1) | Singleton refactoring breaks existing tests | Refactor incrementally; run full test suite after each service is migrated to DI |
| Stability/Quality (Phase 1) | RRF fix changes retrieval behavior | Run golden-set queries before and after to measure impact; some results will change -- this is expected |
| Document Management | Orphaned vectors on delete | Design chunk-to-document mapping table first |
| Document Management | Chinese text chunking quality | Benchmark 3+ chunking strategies before choosing; use domain-specific term dictionary |
| Document Management | File upload security | Size/type validation and parsing sandboxing before exposing the endpoint |
| Task Queue | Celery blocks event loop | Use `asyncio.to_thread()` or choose async-native queue (arq) |
| Task Queue | Tortoise ORM not available in workers | Separate DB access strategy for worker processes |
| Multimodal | GPU VRAM exhaustion | Profile memory with all models loaded; consider separate processes |
| Multimodal | Agent state schema incompatibility | Pre-process inputs to text before entering the agent graph |
| LLM Multi-Model | Inconsistent tool-calling across providers | Provider-specific adapters with normalized output |
| LLM Multi-Model | Ollama cold start latency | Warm-up strategy and frontend loading feedback |
| All Phases | Embedding model change invalidates index | Blue-green indexing with golden-set validation |

---

## Sources

- [RAG Document Pipeline Pitfalls](https://dev.to) - Common ingestion and chunking mistakes (WebSearch, MEDIUM confidence)
- [Multimodal RAG Challenges](https://towardsai.net) - Cross-modal integration and two-stage VLM patterns (WebSearch, MEDIUM confidence)
- [Celery + FastAPI Production Guide](https://testdriven.io) - Event loop blocking and broker reliability (WebSearch, HIGH confidence - verified against FastAPI docs)
- [LLM Multi-Model Routing](https://logrocket.com) - Routing strategy pitfalls and fallback patterns (WebSearch, MEDIUM confidence)
- [Chinese Document RAG](https://chatrag.ai) - Chinese-specific chunking and tokenization challenges (WebSearch, MEDIUM confidence)
- [Vector Index Migration](https://redis.io) - Blue-green indexing and embedding versioning (WebSearch, MEDIUM confidence)
- [LangGraph Tool Expansion](https://langchain.com) - Immutable graph and tool binding pitfalls (WebSearch, HIGH confidence - official source)
- [FastAPI DI Best Practices](https://thenewstack.io) - Lifespan pattern over singletons (WebSearch, MEDIUM confidence)
- [Ollama Production Pitfalls](https://ollama.com) - GPU memory management and multi-model handling (WebSearch, HIGH confidence - official source)
- [TCM Herb Identification Challenges](https://frontiersin.org) - Intra-class diversity and dataset scarcity (WebSearch, HIGH confidence - academic source)
- Project CONCERNS.md - Known bugs and tech debt in the current codebase (LOCAL, HIGH confidence)

---

*Concerns audit: 2026-04-04*
