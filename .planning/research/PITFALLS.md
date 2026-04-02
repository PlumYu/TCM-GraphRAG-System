# Pitfalls Research

**Domain:** TCM GraphRAG — ReAct Agent upgrade with Mem0 memory, hybrid retrieval, Tortoise ORM migration, multi-model support
**Researched:** 2026-04-02
**Confidence:** MEDIUM-HIGH (WebSearch verified across multiple sources; LangGraph/Mem0 specifics confirmed against official docs patterns)

---

## Critical Pitfalls

### Pitfall 1: ReAct Agent Infinite Loop on Empty Graph Results

**What goes wrong:**
The ReAct agent queries Neo4j for a TCM entity (e.g., "人参"), gets an empty or near-empty result, then retries the same Cypher tool with identical arguments because the LLM interprets "no results" as "try again". The loop continues until `recursion_limit` is hit, consuming tokens and blocking the SSE stream for seconds.

**Why it happens:**
The existing codebase already has the pattern of treating empty graph results as a soft failure (swallowing exceptions in `graph_service.py`). When the ReAct agent inherits this silence, it cannot distinguish "query succeeded, nothing found" from "query failed, should retry". The LLM defaults to retrying.

**How to avoid:**
- Tools MUST return a structured response even on empty results: `{"status": "not_found", "query": "<what was searched>", "suggestion": "try broader term"}` — not an empty string or `None`.
- Add `max_steps` to `AgentState` (e.g., `step_count: int = 0`) and enforce it in the conditional edge: `if state["step_count"] > 8: goto END`.
- Detect repeated tool+args combos in state and return `"SYSTEM: This exact query was already tried. Use a different approach."` as the tool response.
- Use `ToolNode(handle_tool_errors=True)` so exceptions become `ToolMessage` objects the LLM can reason about.

**Warning signs:**
- SSE responses take >10 seconds with no output.
- LangSmith traces show the same tool called 3+ times with identical args.
- Token usage spikes with no corresponding quality improvement.

**Phase to address:** ReAct Agent core implementation phase (first agent phase).

---

### Pitfall 2: Mem0 Memory Pollution from TCM Consultation Context

**What goes wrong:**
Mem0 stores speculative, hedged, or transient chat content as long-term memories. A user says "maybe I have a cold" and Mem0 stores `user has cold`. On the next session, the agent treats this as a confirmed health fact, pushing irrelevant wind-cold herb recommendations into every response.

**Why it happens:**
By default, Mem0 extracts and stores anything semantically salient from conversation turns. TCM consultations are full of hypotheticals, symptoms-in-flux, and user uncertainty. The system has no "is this a confirmed fact?" gate.

**How to avoid:**
- Only add to Mem0 AFTER explicit user confirmation or after the triage node classifies the statement as a confirmed health fact (not during speculation).
- Scope memories strictly: `user_id` (personal), `agent_id="tcm-diagnosis"`, never mix with other agent sessions.
- Store only high-value, stable facts: constitution type, known allergies, confirmed chronic conditions, herb preferences. NOT: transient symptoms, today's complaint.
- Implement memory TTL for symptom-type facts (30 days max). Constitution facts can be permanent.
- Periodically call `mem0.search()` before adding to check if contradictory memory exists; if so, update not append.

**Warning signs:**
- Users report being recommended the same herbs regardless of what they ask.
- Memory store grows faster than 5 entries per conversation.
- Retrieval returns memories from unrelated conversations.

**Phase to address:** Mem0 integration phase.

---

### Pitfall 3: ORM Migration Breaking Async Boundary at FastAPI Lifespan

**What goes wrong:**
Tortoise ORM initialization fails silently or races with request handling. The first requests after startup receive `"default_connection for the model is not initialized"` errors. Worse: the existing codebase uses `Base.metadata.create_all` in the SQLAlchemy lifespan — when replacing with Tortoise `register_tortoise`, the call ordering with existing startup hooks causes the two systems to conflict briefly during the migration window.

**Why it happens:**
The existing `backend/app/main.py` lifespan uses SQLAlchemy's async engine creation and table creation. Tortoise ORM uses a different connection context. If both are present simultaneously (during incremental migration), the Tortoise context is not initialized before the first request arrives. FastAPI only supports one lifespan handler — using both `on_event("startup")` and `lifespan=` causes one to be silently ignored.

**How to avoid:**
- Use `await Tortoise.init(...)` + `await Tortoise.generate_schemas()` directly inside the `lifespan` async context manager, before the `yield`. Do not use `register_tortoise` (it has known lifespan integration issues).
- Migrate one model at a time, not all at once. Run SQLAlchemy and Tortoise in parallel during the transition, each handling their own models. Verify each model before removing the SQLAlchemy equivalent.
- Add a health-check endpoint that queries both ORM layers and returns 503 if either is uninitialized.
- Never import Tortoise models at module top-level before `Tortoise.init()` completes.

**Warning signs:**
- `NoneType object is not iterable` on first request after cold start.
- `default_connection` errors appearing only in CI/CD (where startup is fast and race is more likely).
- Database operations that work in tests but fail in production due to connection pool exhaustion.

**Phase to address:** ORM migration phase (dedicate a phase specifically to this, do not combine with other migrations).

---

### Pitfall 4: Vector-Graph Retrieval Score Incommensurability

**What goes wrong:**
The hybrid retrieval merges cosine similarity scores (0.0–1.0) from the vector store with Cypher traversal "hit count" scores (0–50+) from Neo4j using simple averaging or weighted sum. The result: graph results with high hit counts always dominate even when semantically irrelevant, or vector results always dominate because graph scores get normalized to near-zero.

**Why it happens:**
Vector similarity and graph traversal metrics live on different mathematical scales. This is the "score incommensurability" problem. The existing codebase uses only Neo4j Cypher with `LIMIT 50`, so there's no existing fusion logic to build on.

**How to avoid:**
- Use **Reciprocal Rank Fusion (RRF)** as the fusion algorithm. RRF operates on rank positions (1st, 2nd, 3rd...) not raw scores, eliminating normalization issues.
- Formula: `RRF_score = sum(1 / (k + rank_i))` where `k=60` is standard. Combine ranked lists from vector search and graph traversal.
- Run vector and graph queries in parallel (`asyncio.gather`), then fuse. Never run them sequentially.
- Set a strict per-retriever candidate limit: vector top-20, graph top-20, fuse to top-10, then optionally rerank.
- Evaluate with recall@10 metrics against a test set of TCM queries before deploying fusion to production.

**Warning signs:**
- Hybrid search returns worse results than pure Cypher alone.
- One retriever's results always appear in the top slots regardless of query type.
- Response latency increases without corresponding quality improvement.

**Phase to address:** Hybrid retrieval implementation phase.

---

### Pitfall 5: Vector Index Staleness When Neo4j Graph is Updated

**What goes wrong:**
A drug node is updated in Neo4j (new contraindication added), but its embedding in the vector store is never regenerated. Subsequent vector searches return the drug with outdated context. The graph query would return correct data, but the vector retrieval primes the LLM with stale information that was retrieved first.

**Why it happens:**
Vector embeddings are computed at index-build time. The existing data import scripts (`init_db_data.py`, `import_risk_data.py`) write to MySQL and Neo4j, but adding a vector store creates a third write target that none of the existing scripts know about.

**How to avoid:**
- All data import scripts must write to MySQL, Neo4j, AND the vector store atomically (or via a post-commit trigger).
- Add a `last_embedded_at` timestamp to drug records in MySQL. A nightly job checks `last_embedded_at < last_updated_at` and re-embeds those records.
- For the initial migration, use Neo4j's native vector index capability if feasible: store embeddings directly on Drug nodes to keep vector and graph in the same system.
- Maintain an `embedding_version` field. When the embedding model changes, increment the version and trigger a full re-index.

**Warning signs:**
- New drugs added via the admin interface don't appear in semantic searches.
- Drug recommendations reference outdated contraindication information.
- Vector search and graph search return contradictory drug details for the same drug name.

**Phase to address:** Vector store setup phase (must precede hybrid retrieval phase).

---

### Pitfall 6: Tool Call Message Ordering Breaking SSE Stream

**What goes wrong:**
The SSE stream shows the final answer to the user but the intermediate tool results (e.g., "查询到人参相关信息 3 条") are either never shown, shown out of order, or shown after the final answer. Users don't know the agent is working, leading to perceived hangs. Worse: when a tool call fails mid-stream, the error is not surfaced — the SSE stream just silently ends.

**Why it happens:**
LangGraph's `astream_events` emits different event types (`on_chat_model_stream`, `on_tool_start`, `on_tool_end`). The existing codebase uses basic streaming of LLM tokens only. When adding tool calls, the router must explicitly handle all event types or tool execution events are dropped.

**How to avoid:**
- Use `stream_mode=["messages", "custom"]` to capture both LLM tokens and custom events from tools.
- Tools that do slow operations (graph queries, vector search) must use `get_stream_writer()` to emit progress events: `writer({"type": "tool_progress", "tool": "query_drugs", "status": "searching..."})`.
- Frontend must handle both event types: render tool progress as a "thinking..." indicator, then render the final answer.
- Wrap all tool execution in try/except; on exception, emit a `{"type": "tool_error", "message": "..."}` event before returning an error `ToolMessage`.
- The SSE endpoint must never silently close — always emit a `{"type": "done"}` event or an error event.

**Warning signs:**
- SSE stream ends without a `done` event under error conditions.
- Users report the chat "freezing" for 3–5 seconds with no feedback.
- LangSmith shows tool events that never reached the client.

**Phase to address:** ReAct agent + SSE integration phase.

---

### Pitfall 7: Chinese TCM Term Fragmentation in General Embedding Models

**What goes wrong:**
A user asks about "脾虚湿困" (spleen deficiency with dampness). A general-purpose Chinese embedding model (e.g., standard `text-embedding-3` or even `bge-large-zh`) tokenizes this as `脾` + `虚` + `湿` + `困` — four unrelated subwords. The embedding misrepresents the compound TCM syndrome, returning semantically unrelated results about "weakness" or "humidity" rather than spleen-related treatments.

**Why it happens:**
General Chinese tokenizers use BPE or character-level splitting optimized for modern Chinese text. TCM terminology is a specialized sublanguage mixing classical Chinese (archaic compound terms), modern pinyin transliterations, and multi-character fixed phrases that have no compositional meaning at the character level.

**How to avoid:**
- Use a TCM-domain fine-tuned embedding model. Candidates: `BAAI/bge-large-zh-v1.5` (general Chinese, HIGH confidence in broader TCM coverage), or `Taiyi-CLIP-Roberta-102M-Chinese` for medical domains. Avoid `text-embedding-ada-002` for Chinese medical text.
- Build a TCM term dictionary (start from the existing Drug/Ingredient/Symptom nodes in Neo4j) and inject it as vocabulary augmentation or use it for query expansion before embedding.
- Implement query expansion: before embedding the user query, expand TCM abbreviations and synonyms using the knowledge graph. "脾虚" → also search "脾气虚" and "脾阳虚".
- Evaluate embedding quality with a test set of 50 TCM synonym pairs before deploying: `cosine_similarity("脾虚湿困", "脾虚有湿") > 0.8` is the target.

**Warning signs:**
- Semantic search returns drugs for unrelated conditions when TCM syndrome terms are used.
- Embedding similarity between obvious synonyms (`人参` vs `红参`) is below 0.7.
- Vector retrieval performs worse than keyword (Cypher) retrieval for domain-specific queries.

**Phase to address:** Vector store + embedding model selection phase.

---

### Pitfall 8: Multi-Model Prompt Format Conflicts Breaking Tool Calls

**What goes wrong:**
The system is built and tested with Qwen. When GLM or DeepSeek is plugged in as an alternative, tool calls start failing because: (a) DeepSeek's `reasoning_content` field appears in the message history and corrupts the `messages` state reducer, (b) GLM's response sometimes wraps parameters in a nested `data` key rather than flat JSON, (c) Qwen's system prompt template for the "小元" persona includes tokens that confuse GLM's chat template.

**Why it happens:**
All three models claim OpenAI API compatibility, but subtle differences persist in: how they serialize tool call results, how they handle system prompt formatting, and whether they support streaming + tool_calls simultaneously. The `langchain-openai` adapter smooths most differences but not all.

**How to avoid:**
- Use `litellm` as the LLM abstraction layer. It handles model-specific API differences, normalizes tool call formats, and provides a unified interface for Qwen/GLM/DeepSeek/OpenAI.
- Keep all prompt templates in `prompts/` directory as separate files, with a model-specific template variant when needed: `prompts/system_tcm.qwen.txt`, `prompts/system_tcm.glm.txt`.
- Test tool calling in isolation for each supported model before integrating into the agent loop. Use a minimal test: one tool call, verify the `tool_call_id` round-trip.
- Do not pass model-specific fields (like DeepSeek's `reasoning_content`) through the standard `messages` state. Strip them at the adapter layer.
- Define a `ModelConfig` abstraction: `max_tokens`, `supports_streaming_with_tools: bool`, `system_prompt_template`, `tool_call_format`. Each supported model has a config entry.

**Warning signs:**
- Tool calls work with Qwen but return `None` or JSON parse errors with GLM.
- Switching models causes "messages with role 'tool' must follow 'tool_calls'" errors.
- System prompt character "小元" is ignored or mangled by non-Qwen models.

**Phase to address:** Multi-model support phase (implement after agent is stable on one model).

---

### Pitfall 9: Medical Safety — Conflict Detection Bypassed by ReAct Agent

**What goes wrong:**
The existing codebase calls `detect_conflicts_in_text()` as a post-processing step in the SSE router AFTER the LLM generates its answer. With ReAct agent, the answer generation happens inside the graph — the SSE router no longer has visibility into what the LLM said before streaming begins. Conflict detection is silently bypassed. A user could receive a drug recommendation containing 十八反/十九畏 combinations without any warning.

**Why it happens:**
The existing conflict detection is bolted on outside the agent graph. Migrating to ReAct agent changes the control flow — the answer is now assembled inside LangGraph, not in the router's generator function where the check was done.

**How to avoid:**
- Make conflict detection a mandatory tool in the ReAct agent, not a post-processing step. The agent MUST call `check_conflicts(drugs: list[str])` before generating a final drug recommendation.
- Add conflict checking to the `AgentState` as a required field: `conflicts_checked: bool = False`. A conditional edge prevents `END` if `conflicts_checked is False` and the response contains drug names.
- Never allow the agent to skip conflict checking by routing to `END` from the drug-query tool directly. Require a separate conflict-check step.
- Log every instance where conflict detection triggers, including the user ID and the conflicting drugs, to a dedicated audit table.

**Warning signs:**
- The `CONFLICTS_WITH` edge in Neo4j is being queried by graph tools but not by a dedicated conflict-check step.
- LangSmith traces show the agent going directly from `query_drugs` to `END` without a conflict check node.
- Removing the existing `detect_conflicts_in_text()` call from `chat.py` before the agent handles it.

**Phase to address:** ReAct agent implementation phase — this must be implemented before the agent handles any drug queries.

---

### Pitfall 10: Tortoise ORM + asyncio Event Loop Conflicts with Neo4j Sync Driver

**What goes wrong:**
Tortoise ORM is fully async. The existing codebase wraps the sync Neo4j driver with `asyncio.to_thread()`. When Tortoise ORM and the Neo4j thread-pool calls happen concurrently under load, the thread pool is exhausted, Tortoise's connection pool starves waiting for threads, and requests time out with `asyncio.TimeoutError` rather than a meaningful error.

**Why it happens:**
The existing CONCERNS.md already flags this: Neo4j operations are wrapped in `asyncio.to_thread()` but not properly pooled. Tortoise ORM's async model assumes the event loop is not being blocked by thread pool operations. Under concurrent requests, both compete for the default thread pool.

**How to avoid:**
- Replace the sync Neo4j driver with the async Neo4j driver (`neo4j-driver` >= 5.x supports `AsyncGraphDatabase.driver`). This eliminates the `asyncio.to_thread()` wrapper entirely.
- Consolidate Neo4j driver initialization to a single instance (currently duplicated in `nodes.py` and `graph_service.py` — must be fixed before the upgrade).
- Configure Tortoise ORM connection pool size (`minsize`, `maxsize`) explicitly in `Tortoise.init()`.
- Use `asyncio.gather()` for concurrent Neo4j + vector store queries, not `asyncio.to_thread()`.

**Warning signs:**
- Request timeouts under concurrent load that don't reproduce with single requests.
- `asyncio.TimeoutError` in logs with no corresponding database error.
- Thread pool exhaustion visible in `concurrent.futures` thread count metrics.

**Phase to address:** ORM migration phase + async driver upgrade.

---

## Technical Debt Patterns

| Shortcut | Immediate Benefit | Long-term Cost | When Acceptable |
|----------|-------------------|----------------|-----------------|
| Keep `print()` logging during migration | Faster to port | Cannot filter by log level; impossible to trace distributed requests | Never — replace with `structlog` from day one |
| Hardcode Neo4j credentials in `nodes.py` during ReAct refactor | Skip config refactor | Security exposure; two sources of truth break on credential rotation | Never — the CONCERNS.md already flags this |
| Use `Any` type in tool schemas | Avoid Pydantic complexity | LLM gets schema with no validation; tool call hallucinations increase | Never for tool input schemas |
| Skip RRF, use score averaging for hybrid retrieval | Simpler code | Vector always wins or graph always wins; hybrid gives no benefit | Acceptable only as a test baseline to measure against |
| Run Mem0 `add()` synchronously in request path | Simple implementation | Blocks SSE stream while memory is written; adds 200–500ms latency per turn | Never in production — use background task |
| Use one system prompt for all supported models | Less configuration | Persona ("小元") may break on non-Qwen models; tool call format errors increase | Only during single-model development phase |

---

## Integration Gotchas

| Integration | Common Mistake | Correct Approach |
|-------------|----------------|------------------|
| Mem0 SDK | Calling `mem0.add()` in the synchronous request path | Use `asyncio.create_task()` or FastAPI `BackgroundTasks` to write memory after SSE completes |
| Mem0 SDK | Using default `user_id` with no `agent_id` scoping | Always pass `user_id`, `agent_id="tcm-v2"`, and `run_id=session_id` to every Mem0 call |
| Tortoise ORM | Calling `await Model.all()` at module import time | All ORM calls must be inside async functions called after `Tortoise.init()` completes |
| Tortoise ORM | Using `register_tortoise` with FastAPI lifespan | Use manual `await Tortoise.init(...)` before `yield` in lifespan context manager |
| LangGraph ToolNode | Passing full `AgentState` TypedDict as `InjectedState` parameter | Use `Annotated[dict, InjectedState]` — Pydantic cannot validate the full state object |
| Neo4j async driver | Creating a new driver per request | Create one driver at app startup with configured pool; reuse across requests |
| Vector store (Qdrant/Chroma) | Importing `Drug` data without mapping to embedding IDs in MySQL | Maintain a `drug_embedding_id` field in MySQL to enable deletion/update of specific embeddings |
| LiteLLM multi-model | Assuming `response.tool_calls` format is identical across all models | Always use `litellm.completion()` response normalization; do not access model-specific fields directly |
| SSE + LangGraph | Using `graph.invoke()` instead of `graph.astream_events()` | `invoke()` blocks until completion; `astream_events()` is required for real-time SSE output |

---

## Performance Traps

| Trap | Symptoms | Prevention | When It Breaks |
|------|----------|------------|----------------|
| Sequential vector + graph retrieval | P95 latency >3s for any drug query | Use `asyncio.gather()` to run both in parallel | Breaks at >5 concurrent users |
| Mem0 blocking write per conversation turn | SSE stream stalls for 200–500ms at each tool call | Write memories as background tasks after response completes | Immediately visible at any concurrency |
| Embedding entire conversation history | Token cost spikes; context window exhausted | Summarize history after 10 turns; only embed the summary | Breaks after 10+ message conversations |
| Full re-embed on any drug data update | Import script takes minutes for 1-record change | Use incremental embedding with `last_embedded_at` timestamp | Breaks when drug database has >1000 entries |
| Logging entire `graph_context` in debug | Log files fill disk; structured logs become unqueriable | Truncate graph context to 500 chars in log fields | Breaks immediately if graph returns verbose results |
| Pinia store holding full conversation history | Frontend memory grows unbounded in long sessions | Implement pagination / trim front of history after 50 messages | Breaks after 30+ message sessions on mobile |

---

## Security Mistakes

| Mistake | Risk | Prevention |
|---------|------|------------|
| Storing raw user health symptoms in Mem0 without encryption | GDPR / medical data exposure if Mem0 provider is compromised | Store only non-PII abstracted facts in Mem0 ("user has wood constitution") not raw symptom text |
| Passing user query directly to Cypher MATCH clause | Cypher injection: `' RETURN 1 UNION MATCH (n) DETACH DELETE n //` | Use parameterized Cypher exclusively: `MATCH (d:Drug {name: $name})` — already partially done, must be universal |
| Exposing model name in SSE events | Attackers learn your model stack | Strip `model` field from all SSE events before sending to client |
| Memory poisoning via malicious user input | A user crafts a message that causes Mem0 to store false medical facts | Sanitize and validate all content before `mem0.add()` — apply the same Pydantic validators used for LLM input |
| Long JWT expiry (current: 24 hours) | Compromised token valid for a full day | Reduce to 1 hour access + 7-day refresh token; CONCERNS.md already flags this |
| Drug recommendation without disclaimer | Liability exposure for medical advice | System prompt must include a mandatory disclaimer in every response containing drug names |

---

## UX Pitfalls

| Pitfall | User Impact | Better Approach |
|---------|-------------|-----------------|
| Showing "小元 is thinking..." with no detail | Users don't know if it's working or stuck; abandonment after 3s | Show tool-level progress: "查询人参相关信息中...", "检测配伍禁忌..." |
| Displaying conflict warnings in the same font/color as regular text | Users miss critical drug conflict warnings | Conflict warnings must use red color, bold text, and a distinct card component — not inline text |
| Agent asking 3 clarification questions before answering | User frustration; feels like an interrogation | One clarification question max per turn; make the question specific and the answer an actionable choice |
| Showing "I don't have information about X" with no path forward | Dead ends; users abandon | Pair "no information" responses with a suggestion: "You could ask about related herb Y instead" |
| Constitution test requiring 60 questions before any recommendation | High drop-off rate on first session | Use the existing 9-question fast track; only prompt for 60-question version after user is engaged |

---

## "Looks Done But Isn't" Checklist

- [ ] **ReAct Agent:** Conflict detection is wired into agent graph as a required step, not just available as a tool the LLM may or may not choose to call.
- [ ] **Mem0 Integration:** Memory writes happen as background tasks (not blocking the SSE stream); verify by timing SSE first-byte latency before and after Mem0 integration.
- [ ] **Vector Store:** All existing Drug/Ingredient/Symptom nodes from Neo4j have been embedded and indexed; verify by running 20 test queries and checking recall against known Cypher results.
- [ ] **ORM Migration:** All MySQL tables exist in both SQLAlchemy and Tortoise ORM models during transition; verify by running `Tortoise.generate_schemas(safe=True)` and checking no new tables are created (they should all pre-exist).
- [ ] **Multi-Model Support:** Tool calls have been integration-tested with each supported model (Qwen, GLM, DeepSeek) using a minimal test harness; not just "it connects to the API".
- [ ] **SSE Stream:** Every code path (tool error, graph error, LLM timeout, conflict warning) emits a structured `done` or `error` event — the stream never silently closes.
- [ ] **Medical Disclaimer:** Every response containing a `Drug` entity includes the disclaimer; verify with a regex scan over 100 test responses, not just manual inspection.
- [ ] **Tortoise Lifespan:** A health-check route (`GET /health`) queries the Tortoise ORM connection pool; startup tests include a cold-start simulation.

---

## Recovery Strategies

| Pitfall | Recovery Cost | Recovery Steps |
|---------|---------------|----------------|
| Agent infinite loop reaches token limit | LOW | Add `max_steps` to existing agent state; deploy without data migration |
| Mem0 memory pollution (bad memories stored) | MEDIUM | Implement `mem0.delete()` admin endpoint; run a one-time cleanup script filtering memories by confidence score |
| ORM migration data loss | HIGH | Before migration, take a full MySQL dump; run migration on a staging database first; keep SQLAlchemy models available for 2 weeks post-migration as a rollback path |
| Vector index staleness discovered post-deploy | MEDIUM | Run `scripts/reindex_all_drugs.py` (needs to be written); takes ~30 min for 5000 drug records; no downtime if vector store supports live re-indexing |
| Conflict detection bypassed in new agent | CRITICAL | Immediate: add a post-processing regex scan for drug names + lookup against the CONFLICTS_WITH table in MySQL as a safety net. Then fix the agent graph properly. |
| Wrong embedding model causing poor retrieval | MEDIUM | Re-embed all data with the correct model; this requires downtime for the vector store (unless using Qdrant's collection aliasing for zero-downtime swap) |

---

## Pitfall-to-Phase Mapping

| Pitfall | Prevention Phase | Verification |
|---------|------------------|--------------| 
| ReAct agent infinite loop | Phase: ReAct Agent Core | LangSmith trace shows no tool called >2x with same args in any test session |
| Mem0 memory pollution | Phase: Mem0 Integration | 10-session test: memories per session <5; no speculative facts stored |
| ORM migration lifespan race | Phase: ORM Migration | Cold-start integration test: first request after startup returns 200 |
| Vector-graph score incommensurability | Phase: Hybrid Retrieval | A/B comparison: hybrid RRF recall@10 >= max(vector-only, graph-only) recall@10 |
| Vector index staleness | Phase: Vector Store Setup | Import script integration test: drug added → searchable within 30 seconds |
| SSE tool call event ordering | Phase: ReAct Agent + SSE Integration | Frontend E2E: tool progress events appear before final answer token stream |
| Chinese TCM term fragmentation | Phase: Embedding Model Selection | Synonym similarity test: 20 TCM term pairs, all >0.75 cosine similarity |
| Multi-model prompt format conflicts | Phase: Multi-Model Support | Each model passes tool call round-trip test: call → result → followup in 3 turns |
| Medical conflict detection bypass | Phase: ReAct Agent Core | Automated test: agent always calls `check_conflicts` before any drug response |
| Async driver + Tortoise thread pool conflict | Phase: ORM Migration | Load test: 20 concurrent requests, P95 latency <3s, zero `asyncio.TimeoutError` |

---

## Sources

- LangGraph agent loop prevention patterns: [reddit.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEEWHXe5lkzmg2hDp0VNLa1PGYyfrvllSJ6c74Dn11_PLsef2RXG2PWKpbH8eLx8tbQvIfwyPnLys3Hxez07-HIhYKVQI0Otop8UfYJwpCv16XKVX-K76bX0_5Y7G_DkHyJna2gK5w_dvmm_ag3LP4259yJFJPrC_fbcz8NPN_OGimO6Zw1LgBZiJ3YPO-2gzu2UlvqkRi1L1OEtcSL2pg=), [langchain.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFJs_YyGGCJF6BwgMhtxJ834SIJ2A8HR1nOOLVsWrhMWnNITexkW5dw0RXPwafQRBrcDvh4qGctgQEXI6HJsosigUyEyznzphLPsImgkmkBNsNQKA1V6q_n_eAh7IMurvW7IjR4W_B41tpYzvJCspZm0i_M13Yvfeoe9Uix)
- Mem0 memory pollution and SDK resource leaks: [mem0.ai docs](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFFMAWO-e6wi2aK_Gc_BmTquwSNM08Ctrc9OGP5G_4a9qq7JHUH79E0YyyB1zXupXgYxuK6_zFsqzmaqrqpDHJCQzPx6nCAykP68Dn0MwCmZ6HylAZjbkqZ9w3myUFEOi0aZ7JW0dgRZztaxhDTXy4tjXHxZTmK3qTxKEzI8WNamQU=), [github.com/mem0ai issues](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQF1jHMgk_CJf914r-7rsTDA4kkNZGOhaC5jqdpeGgKD6EbnES4pn-vW4eJxHV7q2VBDJKg5D9AQzi3whFanuvoojK6FZG4BtvG_J9aMitVMS_0-6IPbl-iug7gme2cJWXIgu0Jl7_XIh-l9RMY=)
- Hybrid vector + graph retrieval RRF: [falkordb.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHSC-bX1SaRDqv1n3DOZMVzZ2iBypJZFspjyDp47VTpBnb9tAQUx4zoqSYiWmrwdUwbnWp2vbwZWamx5k3jkWTP_Z5x2LOyzw6rZ_ZYDIeZo4-Roega2Z3kliInlucBX_xLW7MS3RCB6tVpxu5TCj-Bxo6T4xgYdYpxqcRaFZM_AK7BF3RmX04gCvhcyxaNe2Jlx3KL7bwlkpzf), [netapp.com on hybrid RAG](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFav1SVVD9A3M7nli4ViRpQxKagO6J016roavQMFB2Vvqg-4VaG0k9CvcD-4PhKN8FVV6ugb_NhU9nKaYklbYtFXQ9romJI2l_JzyIpfiRsvHQZp92_SodNO6vAxY-TOxybLHXpJvXwwMZz8RPVjiX0xLqecYDWGHLeS7vIrGd2W8MRwlOm8FRvnWzuJj3zjo83lpq1srQQgfOBtwJHZ9kXU4O-Lv86UnsHrpGOLmARlDrXtgOllEjKY_Z8JfcsGrkz-Tw2)
- Tortoise ORM FastAPI lifespan pitfalls: [medium.com Tortoise FastAPI](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFvEKfkMfgI66gp30zxT_XBCdWnqGNIlkMXU4ylJKAHCGW_e5VcOZZL1w4kihfRsEfpG7-f4zzZjcSGefMQvKqohwn9n5jw4BPlYb72ioW7i6PHgdS_ngjiDBNBkX4DZHFh0avMNO_BFX4m-kt8E-Ky8OqdOIVT7PEBCo53rzBI3p5Bu3ZePNmRvaWailKyP6fj9sG04KuzL08c=), [github.com tortoise-orm issues](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEpMRqmutIjO5Zk9SkgACd_dSJQXSX-F7jxuaOnSEaGzcQD80GgBzxU-W84Sahr_AsfmYfGmbuxY54Xx_k1kbkhO2KTNV5dRhZruUJYU8Iu9COlpbjBeFHDBvmJFQpuzggXy6XBORt5WNJOxQX19Xg=)
- LangGraph schema state evolution: [mintlify.com LangGraph docs](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEq7HHsSymd8TfPa1y1pYYO2P2nDtqvKcD3SsBvUbMVICNVuEQeU3roqfvMafywJKuMZlZUbHMxSy0qLrcsfMC42yHQ1l3KQKwWZAGYDcObgX4CZ9M5f3meEkcC9-4XSjruTLsEqJ5XWmGpdkzp2U0--Cm1OBTH4kVkzmhX_g==)
- Medical AI hallucination and TCM safety: [nih.gov](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEIzUxKcjM6bBei_sD3ZuOzub8nhfQIkU3DtZ40z3K-vPc5ahmd3c7h8q3I-5tlW0Y7SQ36w4IyUkgq5rCkInkVRsdTaMnrZzX6zC_xBHXBHS1Ya3sw3lOchujU_k6RS5sleQHN9-tYkopMbGXu), [chinesemedicinecouncil.org.nz](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEPtxfW7aqwqlyMsAXnJTqrPyKE2wqzKH56TlIkAG49FoWFhSYF9wZc30HX0ioDnUJB8hXJBgJOnVyWFPlNgRe4SAHceekSzXArlDveTamZ2qImadfw6LABv1qbBfQozQilCQum6-KZqkEGDkxUdYAsk7ikxFYF_jrO8v3F8900vMt9IW9hFjOpkl_O8YlJ0vzpOcMEovDPKaHxei4O2S2evkUWXeC08TlzjKKKr6HutS53Dy0EkM8KkGlQ9lgqRVmg_sA=)
- LangGraph tool schema validation errors: [github.io LangGraph examples](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFzN2WZcfAKEtQFDFm0BKGLCmK3fR1wHpLVcl4QJP3_jI7VkxVBThK0zCl_AR1GRBbdAMbnqB_515mBxIOriZ4jR4VCKnf4Ssz0VvFqgOqVHlFcfvJNi7jgXll5nstx8Lzq-wFscAcxEOSgSnGtw0cg98aAz8IWPsU_9XCGFmOu-AgzC74O4Q==)
- Chinese TCM NLP embedding challenges: [arxiv.org TCM NLP](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGlmvFxgei-7VbrdHcPY6SgETCJ5h5cra2UcbZA0WY6NzFocwE6FFVlSrTEuQZIZZk-YEM763MsyFKhnVpiXgwVBAmJ1HDlh7ZkTtEqUqU-hOj2NNTsfsM5WnHY)
- Multi-model tool call formats: [deepseek.com API docs](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQE4y8lkSHhLJ0mwCPF-oQ_hXniCn-AYz84ZcZktA78t0FM_3CIn1RF_L0kCIljjT2cdJ6UjSuZgMn_vB9gh3TYrVjnqnPjqfLIFHBvlXzBCAlDGPPXwBVKmoulbSmJPvkNX3OF6jYJghvHSE7), [cirra.ai model comparison](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGgjHgaYaYwW0zNvfa66LqAudEB28ckh1sQ0L-w3bRptiu7RJpAKRA-Az_CCAyUFdaUEzz_9SA_rkvSUMAi-gHY_nje-TB-1NtVuQyuAgIR2CafEbnB0pj7oG3atPSfMHkK99M4kCvjBmPmbKUqCBDeFWDP11Wl)
- Vector-graph sync consistency: [redis.io hybrid search patterns](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGsWtVESlksVK95-E_5yhFIy5gOj6Xiu4bArCXw-9R3N-LQ-AQV8-bgyCxgNqhYOW60x5ZiktFZU9w77ZjH6_bPricTaQElPRCgKRom9Yi72JSIUZHDEDwnhJtnD9AJJs3e97qOjoiQRzawBZ4c0hURqv5SS2DCXZ3w-HZaCKQ=)
- Existing codebase CONCERNS.md analysis: `.planning/codebase/CONCERNS.md`

---
*Pitfalls research for: TCM GraphRAG ReAct agent upgrade — LangGraph + Mem0 + hybrid retrieval + Tortoise ORM + multi-model*
*Researched: 2026-04-02*
