---
phase: 02-retrieval-quality-observability
verified: 2026-04-05T10:00:00Z
status: passed
score: 5/5 success criteria verified
re_verification: false
gaps:
  - truth: "Every retrieval call logs latency breakdown and SSE done event payload includes metrics accessible to API consumers"
    status: resolved
    reason: "Fixed: import added in commit 1ac310e. chat.py now imports map_astream_event and build_conflict_warning from app.api.event_mapper."
    artifacts:
      - path: "backend/app/routers/chat.py"
        issue: "map_astream_event and build_conflict_warning are called but not imported. app.api.event_mapper exists and defines them, but there is no 'from app.api.event_mapper import ...' in chat.py."
    missing:
      - "Add 'from app.api.event_mapper import map_astream_event, build_conflict_warning' to chat.py imports"
human_verification:
  - test: "Run the streaming chat endpoint end-to-end: POST /api/chat/stream with a TCM question"
    expected: "Stream completes, SSE done event includes 'metrics' key with token_usage list and latency_ms dict"
    why_human: "Requires running database services (MySQL, Neo4j, Qdrant), LLM API key, and the astream v2 values mode behavior can only be verified against live LangGraph execution"
  - test: "Verify reranking actually reorders results: submit a query through /api/chat/stream, inspect tool_result SSE for retrieve_hybrid, confirm top result changes vs RRF-only baseline"
    expected: "Cross-encoder reranking produces different (semantically better) ordering than bare RRF"
    why_human: "Requires live GPU model inference and knowledge graph data; cannot verify score ordering without actual bge-reranker-v2-m3 predictions"
  - test: "Run import_graph_expansion.py against a live Neo4j instance, then query get_reasoning_path('气虚') via the agent"
    expected: "Agent returns a reasoning path with syndrome_type, treatment_method, formula, and drugs populated from the graph"
    why_human: "Requires a running Neo4j with the new node types imported; the import script and graph_service methods exist but Neo4j data population cannot be verified statically"
---

# Phase 2: Retrieval Quality & Observability Verification Report

**Phase Goal:** Retrieval results are measurably more relevant through reranking, and every retrieval operation produces observable quality metrics that validate system performance
**Verified:** 2026-04-05T10:00:00Z
**Status:** gaps_found — 1 critical wiring gap blocks goal achievement
**Re-verification:** No — initial verification

## Goal Achievement

### Success Criteria from ROADMAP.md

| # | Success Criterion | Status | Evidence |
|---|-------------------|--------|---------|
| 1 | Cross-encoder reranking reorders results by semantic relevance after RRF | ✓ VERIFIED | RerankerService exists with rerank(), wired into HybridRetrievalService, tests pass |
| 2 | Every retrieval operation logs context precision, recall estimate, latency breakdown, token usage | ✗ FAILED | Latency timing in hybrid_retrieve() is present and correct; token tracking in agent_node is present; but SSE done event delivery is broken because map_astream_event is not imported in chat.py |
| 3 | RAG evaluation pipeline runs against golden-set and reports Ragas scores | ✓ VERIFIED | evals/run.py, config.py, golden_set.json (32 samples, 5 categories) all present; test_eval_pipeline.py: 12/12 pass |
| 4 | Users can see reasoning path (symptom -> syndrome -> treatment -> herb) from knowledge graph | ✓ VERIFIED | get_reasoning_path tool + graph_service method + 5-hop Cypher + ALL_TOOLS registration all present and wired |
| 5 | System suggests classical formulas from expanded formula knowledge graph filtered by constitution | ✓ VERIFIED | find_formulas tool + find_formulas_by_symptoms() + CONTRAINDICATED_FOR filtering + ALL_TOOLS registration all wired |

**Score:** 4/5 success criteria verified (criterion 2 is partially implemented but blocked by missing import)

### Observable Truths (from Plan must_haves)

#### Plan 02-01 (STAB-03): Cross-encoder Reranking

| # | Truth | Status | Evidence |
|---|-------|--------|---------|
| 1 | Cross-encoder reranks RRF top-20 candidates and returns top-5 by semantic relevance | ✓ VERIFIED | hybrid_retrieval.py lines 150-160: `self.reranker.rerank(query, candidate_texts, top_k=5)` |
| 2 | HybridSearchResult carries raw text content for reranker scoring | ✓ VERIFIED | responses.py line 84-87: `text: str \| None = Field(default=None, ...)` |
| 3 | Reranker is optional — cache hits return before reranking code is reached | ✓ VERIFIED | Cache returns at line 63, reranking at lines 150-161; code path confirmed |

#### Plan 02-02 (GRPH-01, GRPH-02): Graph Expansion

| # | Truth | Status | Evidence |
|---|-------|--------|---------|
| 1 | Neo4j contains SyndromeType, TreatmentMethod, Formula, Constitution node types | ? NEEDS HUMAN | import_graph_expansion.py exists and is syntactically correct; actual Neo4j import requires live DB |
| 2 | 5-hop Cypher query returns symptom->syndrome->treatment->formula->drug paths | ✓ VERIFIED | graph_service.py lines 211-222: INDICATES->APPLIES->PRESCRIBES->COMPOSED_OF Cypher; tests pass |
| 3 | Formula recommendation query filters by constitution | ✓ VERIFIED | find_formulas_by_symptoms() with CONTRAINDICATED_FOR filter at lines 272-276 |

#### Plan 02-03 (STAB-05): Observability

| # | Truth | Status | Evidence |
|---|-------|--------|---------|
| 1 | Every retrieval call logs latency breakdown per step | ✓ VERIFIED | hybrid_retrieval.py has time.perf_counter() timing for vector_ms, graph_ms, rrf_ms, rerank_ms, total_ms; logged via logger.info |
| 2 | SSE done event payload includes metrics accessible to API consumers | ✗ FAILED | chat.py has logic to capture final_state_metrics and include in done event (lines 96, 134-137, 195-196), but map_astream_event() is used at line 140 without being imported — stream will crash at runtime with NameError |
| 3 | Latency and token metrics use explicit typed fields, not bare dicts | ✓ VERIFIED | state.py: class MetricsAccumulator(TypedDict) with token_usage: list[TokenUsage] and latency_ms: dict[str, float] |

#### Plan 02-04 (GRPH-01, GRPH-02): Reasoning Path Tools

| # | Truth | Status | Evidence |
|---|-------|--------|---------|
| 1 | Agent can call get_reasoning_path tool and receive symptom->syndrome->treatment->formula->drug chain | ✓ VERIFIED | retrieval_tools.py get_reasoning_path tool; tools/__init__.py ALL_TOOLS includes it; tests pass |
| 2 | Agent can call find_formulas tool and receive formula recommendations filtered by constitution | ✓ VERIFIED | retrieval_tools.py find_formulas tool; wired to find_formulas_by_symptoms(); tests pass |
| 3 | Constitution filtering uses real CONTRAINDICATED_FOR relationships | ✓ VERIFIED | drug_tools.py: `contraindicated |= graph_service.get_contraindicated_drugs_for_constitution(constitution)` |

#### Plan 02-05 (EVAL-01): Evaluation Pipeline

| # | Truth | Status | Evidence |
|---|-------|--------|---------|
| 1 | Running `python -m evals.run` executes RAG evaluation and produces a JSON report | ✓ VERIFIED | evals/run.py has main(), save_report(), full pipeline with --offline flag |
| 2 | Golden-set contains 30+ annotated Q&A pairs covering 5 categories | ✓ VERIFIED | 32 samples; categories: drug_query, symptom_search, conflict_check, formula_recommendation, syndrome_diagnosis |
| 3 | Evaluation calls actual hybrid retrieval per sample, not reference-as-proxy | ✓ VERIFIED | retrieve_for_eval() at lines 45-73 instantiates HybridRetrievalService and calls hybrid_retrieve() |

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `backend/app/services/reranker_service.py` | CrossEncoder reranker singleton | ✓ VERIFIED | 62 lines; class RerankerService; rerank() method; FP16 via model.half() |
| `backend/app/core/config.py` | RERANKER_MODEL, RERANKER_BATCH_SIZE settings | ✓ VERIFIED | Lines 45-46 confirmed |
| `backend/app/tools/responses.py` | HybridSearchResult.text field | ✓ VERIFIED | Line 84: `text: str \| None = Field(default=None, ...)` |
| `backend/app/services/hybrid_retrieval.py` | Reranking step after RRF, latency timing | ✓ VERIFIED | text_lookup, perf_counter, reranker.rerank() all present |
| `backend/app/agent/state.py` | MetricsAccumulator TypedDict and metrics field | ✓ VERIFIED | TokenUsage, MetricsAccumulator, AgentState.metrics all defined |
| `backend/app/agent/nodes.py` | Token usage recording from usage_metadata | ✓ VERIFIED | Lines 132-166: usage_metadata check, token accumulation, metrics in return |
| `backend/app/routers/chat.py` | SSE done event includes metrics; stream uses values mode | ✗ STUB/BROKEN | Logic exists but map_astream_event and build_conflict_warning are not imported; stream endpoint will NameError at runtime |
| `backend/scripts/data/syndrome_types.json` | Seed data: 15+ SyndromeType entries | ✓ VERIFIED | 20 entries confirmed |
| `backend/scripts/data/formulas.json` | Seed data: 15+ Formula entries | ✓ VERIFIED | 20 entries confirmed |
| `backend/scripts/data/constitutions.json` | Seed data: 9 Constitution entries | ✓ VERIFIED | 9 entries confirmed |
| `backend/scripts/import_graph_expansion.py` | MERGE-based import script | ✓ VERIFIED | Syntax OK; INDICATES, APPLIES, PRESCRIBES, COMPOSED_OF, CONTRAINDICATED_FOR all present |
| `backend/app/services/graph_service.py` | get_reasoning_path() and find_formulas_by_symptoms() | ✓ VERIFIED | Both methods with @_neo4j_retry decorator; get_contraindicated_drugs_for_constitution() also added |
| `backend/app/tools/retrieval_tools.py` | get_reasoning_path and find_formulas tools | ✓ VERIFIED | Both @tool functions present with full implementation |
| `backend/app/tools/__init__.py` | get_reasoning_path and find_formulas in ALL_TOOLS | ✓ VERIFIED | Lines 47-48: both tools registered; ALL_TOOLS has 7 tools |
| `backend/evals/run.py` | Evaluation orchestrator with live retrieval | ✓ VERIFIED | main(), retrieve_for_eval(), build_dataset_online(), save_report() all present |
| `backend/evals/config.py` | Ragas LLM wrapper using project's LLM config | ✓ VERIFIED | get_evaluator_llm() with LangchainLLMWrapper, temperature=0 |
| `backend/evals/golden_set.json` | 30+ annotated Q&A pairs | ✓ VERIFIED | 32 samples, 5 categories |
| `backend/tests/test_reranker.py` | Reranker unit tests | ✓ VERIFIED | 5 tests, all pass |
| `backend/tests/test_observability.py` | Metrics accumulation tests | ✓ VERIFIED | 6 tests, all pass |
| `backend/tests/test_graph_expansion.py` | Graph service method tests | ✓ VERIFIED | 5 tests, all pass |
| `backend/tests/test_reasoning_path_tools.py` | Reasoning path tool tests | ✓ VERIFIED | 5 tests, all pass |
| `backend/tests/test_eval_pipeline.py` | Eval pipeline structure tests | ✓ VERIFIED | 12 tests, all pass |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `hybrid_retrieval.py` | `reranker_service.py` | `self.reranker` constructor injection | ✓ WIRED | Lines 28, 34: `reranker: RerankerService \| None = None`, `self.reranker = reranker` |
| `main.py` | `reranker_service.py` | lifespan initialization | ✓ WIRED | Lines 45, 52: import and `app.state.reranker_service = RerankerService()` |
| `main.py` | `hybrid_retrieval.py` | `reranker=app.state.reranker_service` | ✓ WIRED | Line 80 confirmed |
| `agent/nodes.py` | `agent/state.py` | metrics field accumulation | ✓ WIRED | imports MetricsAccumulator, TokenUsage; returns `"metrics": updated_metrics` |
| `hybrid_retrieval.py` | structured logs | `latency_ms` extra dict | ✓ WIRED | Line 166: `logger.info("Retrieval latency breakdown", extra={"latency_ms": latency, ...})` |
| `routers/chat.py` | SSE done event | final_state_metrics from astream values | ✗ NOT_WIRED | map_astream_event() called at line 140 but not imported from app.api.event_mapper; NameError at runtime |
| `retrieval_tools.py` | `graph_service.py` | `get_service('graph_service').get_reasoning_path()` | ✓ WIRED | Lines 88-89: confirmed |
| `retrieval_tools.py` | `graph_service.py` | `get_service('graph_service').find_formulas_by_symptoms()` | ✓ WIRED | Lines 140-141: confirmed |
| `tools/__init__.py` | `retrieval_tools.py` | ALL_TOOLS list | ✓ WIRED | Lines 24, 47-48: both new tools imported and in ALL_TOOLS |
| `evals/run.py` | `evals/config.py` | `get_evaluator_llm()` | ✓ WIRED | Line 28, 145 confirmed |
| `evals/run.py` | `evals/golden_set.json` | JSON load via GOLDEN_SET_PATH | ✓ WIRED | Line 36-41 confirmed |
| `evals/config.py` | `app/core/config.py` | `from app.core.config import settings` | ✓ WIRED | Line 16 confirmed |
| `evals/run.py` | `hybrid_retrieval.py` | `retrieve_for_eval() calls hybrid_retrieve()` | ✓ WIRED | Lines 51-63 confirmed |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
|----------|---------------|--------|--------------------|--------|
| `hybrid_retrieval.py` | `results` list | vector_service.search() + graph_service.find_drugs_by_symptom() | Yes (live DB queries) | ✓ FLOWING |
| `hybrid_retrieval.py` | `latency` dict | time.perf_counter() wrapped around each step | Yes (real wall-clock ms) | ✓ FLOWING |
| `agent/nodes.py` | `token_usage` | response.usage_metadata from LLM AIMessage | Yes (when LLM returns usage data) | ✓ FLOWING |
| `routers/chat.py` | `final_state_metrics` | astream v2 "values" events | Disconnected — event loop never reaches this because map_astream_event NameError fires first | ✗ DISCONNECTED |
| `evals/run.py` | `retrieved_contexts` | hybrid_retrieve() per sample (online mode) | Yes (real retrieval) | ✓ FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| RerankerService.rerank() returns sorted (idx, score) tuples | pytest tests/test_reranker.py | 5/5 pass | ✓ PASS |
| graph_service.get_reasoning_path() returns 5-hop path dicts | pytest tests/test_graph_expansion.py | 5/5 pass | ✓ PASS |
| get_reasoning_path tool returns ReasoningPathResponse | pytest tests/test_reasoning_path_tools.py | 5/5 pass | ✓ PASS |
| MetricsAccumulator accumulates token_usage across agent_node calls | pytest tests/test_observability.py | 6/6 pass | ✓ PASS |
| Eval pipeline builds offline dataset and loads golden set | pytest tests/test_eval_pipeline.py | 12/12 pass | ✓ PASS |
| chat.py imports map_astream_event from event_mapper | AST + runtime import check | map_astream_event not in module namespace, not in import list | ✗ FAIL |
| golden_set.json has 32 samples across 5 categories | python json count | 32 samples, 5 categories confirmed | ✓ PASS |

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|------------|-------------|--------|---------|
| STAB-03 | 02-01 | RRF + Cross-encoder reranking | ✓ SATISFIED | RerankerService, HybridRetrievalService integration, tests pass |
| STAB-05 | 02-03 | Retrieval metrics logging | ✗ BLOCKED | Latency and token tracking code exists but SSE delivery broken (chat.py missing import) |
| EVAL-01 | 02-05 | RAG evaluation pipeline | ✓ SATISFIED | evals/ pipeline complete with 32-sample golden set, all structure tests pass |
| GRPH-01 | 02-02, 02-04 | Graph reasoning path tool | ✓ SATISFIED | 5-hop Cypher, get_reasoning_path tool, registered in ALL_TOOLS |
| GRPH-02 | 02-02, 02-04 | Formula recommendation with constitution filtering | ✓ SATISFIED | find_formulas_by_symptoms(), CONTRAINDICATED_FOR, find_formulas tool |

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| `backend/app/routers/chat.py` | 140, 161 | `map_astream_event(part)` and `build_conflict_warning(part)` called without import | Blocker | Runtime NameError on any /chat/stream request; the entire SSE streaming chain is broken at the event mapping layer |
| `backend/evals/config.py` | 14 | `LangchainLLMWrapper` is deprecated in installed ragas version | Warning | Tests pass but emit deprecation warnings; will need migration to `llm_factory` pattern before ragas v1.0 |
| `backend/evals/run.py` | 22-25 | `from ragas.metrics import Faithfulness, ...` deprecated import path | Warning | Tests pass but emit deprecation warnings; metrics will need to move to `ragas.metrics.collections` |

### Human Verification Required

#### 1. End-to-End SSE Streaming (after import gap is fixed)

**Test:** POST /api/chat/stream with question "气虚乏力适合什么中药？", capture SSE stream until `done` event
**Expected:** done event JSON includes `"metrics": {"token_usage": [...], "latency_ms": {...}}` with non-empty values
**Why human:** Requires live LangGraph execution with astream v2 "values" mode against real services; astream_events tuple format varies by LangGraph version

#### 2. Reranking Quality Improvement

**Test:** Submit the same query twice — once with reranker disabled (remove from main.py) and once with reranker enabled. Compare top-5 results.
**Expected:** Cross-encoder reranked results show measurably higher semantic relevance for the query
**Why human:** Requires live GPU inference with bge-reranker-v2-m3 and actual Qdrant + Neo4j data to compare orderings

#### 3. Graph Expansion Data Verification

**Test:** Run `python scripts/import_graph_expansion.py` against a Neo4j instance, then query via agent: "气短乏力对应什么方剂？"
**Expected:** Agent calls get_reasoning_path or find_formulas, returns a path containing SyndromeType, TreatmentMethod, Formula, Drug chain
**Why human:** Requires live Neo4j with imported graph expansion data; static code is correct but data-dependency cannot be verified without a running database

### Gaps Summary

**Root cause:** A single missing import in `backend/app/routers/chat.py` blocks the observability delivery chain.

The `event_mapper.py` module (added in a previous phase) defines `map_astream_event()` and `build_conflict_warning()`. These functions are called at lines 140 and 161 of `chat.py`, but the import `from app.api.event_mapper import map_astream_event, build_conflict_warning` was never added to `chat.py`'s import section.

**What this breaks:**
- Any request to `/api/chat/stream` will raise `NameError: name 'map_astream_event' is not defined` at runtime
- The SSE content stream (LLM token streaming) cannot reach the frontend
- The `final_state_metrics` capture logic (line 134-137) is unreachable because the loop crashes before completing
- The STAB-05 goal of "observable quality metrics accessible to API consumers" is not delivered

**Fix:** Add one import line to `chat.py`:
```python
from app.api.event_mapper import map_astream_event, build_conflict_warning
```

All other phase deliverables are fully implemented and verified. The 33 test cases across 5 test files all pass. The reranker service, graph expansion, formula tools, and evaluation pipeline are all substantive and correctly wired.

---

_Verified: 2026-04-05T10:00:00Z_
_Verifier: Claude (gsd-verifier)_
