# Phase 2: Retrieval Quality & Observability - Research

**Researched:** 2026-04-04
**Domain:** Cross-encoder reranking, knowledge graph expansion, retrieval observability, RAG evaluation
**Confidence:** HIGH

## Summary

Phase 2 adds four capabilities to the TCM-GraphRAG system: (1) a cross-encoder reranking step after RRF fusion using `BAAI/bge-reranker-v2-m3`, (2) structured observability metrics for every retrieval operation, (3) a Ragas-based RAG evaluation pipeline with a golden-set dataset, and (4) expanded Neo4j knowledge graph with syndrome types, treatment methods, formulas, and constitutions enabling 5-hop reasoning paths.

The cross-encoder reranker leverages the already-installed `sentence-transformers` 5.3.0 (`CrossEncoder` class), avoiding the need for a separate `FlagEmbedding` dependency. The reranker model (~1.1GB FP16) shares GPU with the existing BGE embedding model (~621MB), totaling ~1.7GB on the available 8GB RTX 4060 Laptop GPU -- well within budget. Observability uses the existing `pythonjsonlogger` infrastructure with `time.perf_counter()` latency breakdown and `AIMessage.usage_metadata` token tracking. The Ragas evaluation pipeline (v0.4.3) integrates with the project's existing LangChain stack via `LangchainLLMWrapper`. Knowledge graph expansion follows the existing `import_risk_data.py` pattern with MERGE-based idempotent Cypher operations.

**Primary recommendation:** Use `sentence_transformers.CrossEncoder` for reranking (zero new dependencies), `ragas` 0.4.3 as an eval-only dependency, and structured JSON logs for all observability -- no Prometheus/Grafana.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** Use `BAAI/bge-reranker-v2-m3` model, same BGE family as existing bge-large-zh-v1.5, Chinese-optimized
- **D-02:** Local GPU deployment, sharing GPU with embedding model. ~1.1GB reranker + ~621MB embedding = ~1.7GB total VRAM
- **D-03:** Reranking insertion point after RRF fusion: take RRF top-20 candidates, cross-encoder scores query-passage pairs, return top-5
- **D-04:** `HybridSearchResult` needs new `text`/`content` field to carry raw text snippets for cross-encoder input
- **D-05:** Reranker as optional dependency injection into `HybridRetrievalService`, skip reranking when cache hits
- **D-06:** Full graph expansion: 4 new node types (SyndromeType, TreatmentMethod, Formula, Constitution)
- **D-07:** New relationship types: INDICATES, APPLIES, PRESCRIBES, COMPOSED_OF, CONTRAINDICATED_FOR
- **D-08:** Data from pre-built structured datasets (JSON/CSV), loaded via import scripts
- **D-09:** Fixed 5-hop chain Cypher: `Symptom -[:INDICATES]-> SyndromeType -[:APPLIES]-> TreatmentMethod -[:PRESCRIBES]-> Formula -[:COMPOSED_OF]-> Drug`
- **D-10:** `graph_service.py` adds `get_reasoning_path(symptom)` and `find_formulas_by_symptoms(symptoms, constitution)`
- **D-11:** Constitution filtering via real `CONTRAINDICATED_FOR` relationships (replacing placeholder)
- **D-12:** Structured log metrics via existing `pythonjsonlogger`, zero extra dependencies
- **D-13:** Latency breakdown via `time.perf_counter()` per retrieval step (vector, graph, RRF, reranking)
- **D-14:** Token usage via `AIMessage.usage_metadata` (input_tokens, output_tokens) in agent_node
- **D-15:** Metrics stored in JSON log files, analyzable with jq/grep. No Prometheus/Grafana
- **D-16:** `AgentState` gets `metrics: dict` field, cumulated per-round, returned via SSE `done` event
- **D-17:** Use Ragas framework for evaluation (faithfulness, context_precision, answer_relevancy)
- **D-18:** Golden-set: 30-50 hand-annotated Q&A pairs in `evals/golden_set.json`
- **D-19:** Evaluation scripts in `evals/` directory, run via `python -m evals.run`
- **D-20:** Results output as JSON report + terminal table in `evals/reports/`

### Claude's Discretion
- Reranker model loading config (batch_size, max_length, FP16)
- Graph dataset entry counts and content selection
- Cypher path query LIMIT and performance optimization
- Log metric field naming and grouping
- Ragas evaluation script parameters
- Golden-set scenario proportion allocation
- Reasoning path frontend display format (text chain or graph visualization)

### Deferred Ideas (OUT OF SCOPE)
None -- discussion stayed within phase scope.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| STAB-03 | RRF fusion + Cross-encoder reranking step | CrossEncoder from sentence-transformers 5.3.0, bge-reranker-v2-m3 model, injection into HybridRetrievalService after RRF Step 4 |
| STAB-05 | Record context precision, recall, latency breakdown, token usage per retrieval | time.perf_counter() latency, AIMessage.usage_metadata tokens, structured JSON logs, AgentState.metrics accumulator |
| EVAL-01 | RAG evaluation pipeline with golden-set (faithfulness, context_precision, answer_relevancy) | Ragas 0.4.3 with LangchainLLMWrapper for custom LLM, evals/ directory isolation per CLAUDE.md |
| GRPH-01 | Display symptom->syndrome->treatment->herb reasoning path | 5-hop chain Cypher query, new graph_service methods, new tool + response models |
| GRPH-02 | Suggest classical formulas by symptom combination + constitution | Formula node type, COMPOSED_OF/CONTRAINDICATED_FOR relationships, find_formulas_by_symptoms() |
</phase_requirements>

## Project Constraints (from CLAUDE.md)

- **Eval separation:** "Evaluation scripts and production code strictly separated, in `evals/` directory"
- **Dependencies:** Add to `pyproject.toml`, use `uv` for install
- **Type strictness:** No `Any`, no bare dicts. Use Pydantic models or dataclass
- **Error handling:** No silent `except: pass`. Structured logging with `extra={}`
- **Function size:** Max 40 lines per function, max 200 lines per class
- **Testing:** Each stage must have corresponding tests
- **Security:** No hardcoded secrets, no sensitive data in logs
- **Diff minimality:** Only change code related to current task
- **Import style:** `app.*` absolute paths for backend
- **Comments:** Chinese for business logic, English for technical notes

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| sentence-transformers | 5.3.0 (installed) | CrossEncoder for reranking | Already installed, supports bge-reranker-v2-m3 via CrossEncoder class. No new dependency needed |
| ragas | 0.4.3 | RAG evaluation framework | De-facto standard for RAG eval. Supports faithfulness, context_precision, answer_relevancy. Custom LLM via LangchainLLMWrapper |
| neo4j | 5.x (installed) | Knowledge graph driver | Already in project. New node types/relationships use same driver |
| pythonjsonlogger | (installed) | Structured JSON logging | Already configured. Observability metrics use `extra={}` pattern |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| datasets | latest | Hugging Face dataset format | Required by Ragas for evaluation input |
| tabulate | latest | Terminal table formatting | Optional: pretty-print eval results in terminal |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| sentence-transformers CrossEncoder | FlagEmbedding FlagReranker | FlagEmbedding is BAAI's official library (1.3.5), but adds a new dependency. CrossEncoder in sentence-transformers 5.3.0 works identically and is already installed |
| Ragas | DeepEval, MLflow Evaluate | Ragas is most widely adopted for RAG-specific metrics, best LangChain integration, lighter than alternatives |
| JSON log files | Prometheus + Grafana | Overkill for current scale. JSON logs + jq is sufficient and matches D-15 decision |

**Installation:**
```bash
cd backend
uv add ragas datasets tabulate
```

Note: `sentence-transformers` is already installed (5.3.0). `ragas` and `datasets` should go under `[project.optional-dependencies]` eval group to avoid bloating production deps:
```toml
[project.optional-dependencies]
eval = [
    "ragas>=0.4.0",
    "datasets>=2.0.0",
    "tabulate>=0.9.0",
]
```

## Architecture Patterns

### Recommended Project Structure (Phase 2 additions)
```
backend/app/
├── services/
│   ├── reranker_service.py      # NEW: CrossEncoder reranker singleton
│   ├── hybrid_retrieval.py      # MODIFIED: inject reranker, add latency timing
│   ├── graph_service.py         # MODIFIED: add reasoning path + formula queries
│   └── ...
├── agent/
│   ├── state.py                 # MODIFIED: add metrics field
│   └── nodes.py                 # MODIFIED: record token usage in agent_node
├── tools/
│   ├── responses.py             # MODIFIED: add HybridSearchResult.text, ReasoningPathResponse, FormulaResponse
│   ├── retrieval_tools.py       # MODIFIED: add get_reasoning_path, find_formulas tools
│   └── registry.py              # MODIFIED: register reranker_service
├── core/
│   └── config.py                # MODIFIED: add reranker config fields
├── api/
│   └── sse_events.py            # MODIFIED: add METRICS event type (or embed in DONE)
├── scripts/
│   ├── import_syndrome_data.py  # NEW: Import SyndromeType, TreatmentMethod, Formula, Constitution
│   └── ...
evals/                           # NEW: Evaluation pipeline (separate from backend/app/)
├── __init__.py
├── __main__.py                  # Entry: python -m evals.run
├── run.py                       # Orchestrator: load dataset, run ragas, save report
├── golden_set.json              # Hand-annotated 30-50 Q&A pairs
├── config.py                    # Eval-specific settings (LLM wrapper, metrics list)
└── reports/                     # Output directory for JSON + table reports
    └── .gitkeep
```

### Pattern 1: Reranker Service as Constructor-Injected Singleton
**What:** Create `RerankerService` class wrapping `sentence_transformers.CrossEncoder`, initialized in `main.py` lifespan, injected into `HybridRetrievalService` constructor.
**When to use:** Follows established Phase 1 DI pattern (D-01 from Phase 1).
**Example:**
```python
# backend/app/services/reranker_service.py
import logging
from sentence_transformers import CrossEncoder
from app.core.config import settings

logger = logging.getLogger(__name__)

class RerankerService:
    """Cross-encoder reranker for post-RRF result refinement."""

    def __init__(self) -> None:
        self.model = CrossEncoder(
            settings.RERANKER_MODEL,
            device=settings.EMBEDDING_DEVICE,  # Share GPU with embedding model
            max_length=512,
        )
        # FP16 for reduced VRAM (~1.1GB vs ~2.2GB)
        self.model.model.half()
        logger.info(
            "RerankerService initialized",
            extra={
                "model": settings.RERANKER_MODEL,
                "device": settings.EMBEDDING_DEVICE,
            },
        )

    def rerank(
        self,
        query: str,
        passages: list[str],
        top_k: int = 5,
    ) -> list[tuple[int, float]]:
        """Score query-passage pairs and return top-k indices with scores.

        Args:
            query: User query text
            passages: List of passage texts to rerank
            top_k: Number of top results to return

        Returns:
            List of (original_index, score) tuples, sorted by score descending.
        """
        if not passages:
            return []
        pairs = [[query, passage] for passage in passages]
        scores = self.model.predict(pairs, batch_size=settings.RERANKER_BATCH_SIZE)
        indexed_scores = list(enumerate(scores))
        indexed_scores.sort(key=lambda x: x[1], reverse=True)
        return indexed_scores[:top_k]
```

### Pattern 2: Latency Breakdown via Context Manager
**What:** Use `time.perf_counter()` to measure each retrieval substep, accumulate in a dict.
**When to use:** For every retrieval call in `HybridRetrievalService.hybrid_retrieve()`.
**Example:**
```python
import time

# Inside hybrid_retrieve():
latency: dict[str, float] = {}

t0 = time.perf_counter()
vector_results = self.vector_service.search(...)
latency["vector_ms"] = (time.perf_counter() - t0) * 1000

t0 = time.perf_counter()
graph_results = self.graph_service.find_drugs_by_symptom(...)
latency["graph_ms"] = (time.perf_counter() - t0) * 1000

t0 = time.perf_counter()
merged = reciprocal_rank_fusion(...)
latency["rrf_ms"] = (time.perf_counter() - t0) * 1000

t0 = time.perf_counter()
reranked = self.reranker.rerank(query, passages, top_k=5)
latency["rerank_ms"] = (time.perf_counter() - t0) * 1000

latency["total_ms"] = sum(latency.values())

logger.info(
    "Retrieval latency breakdown",
    extra={"latency_ms": latency, "query": query},
)
```

### Pattern 3: 5-Hop Chain Cypher Query
**What:** Fixed-hop chain traversal from Symptom to Drug via SyndromeType, TreatmentMethod, Formula.
**When to use:** For `get_reasoning_path()` method in graph_service.
**Example:**
```python
# Deterministic 5-hop chain query (D-09)
REASONING_PATH_QUERY = """
MATCH path = (s:Symptom)-[:INDICATES]->(st:SyndromeType)
             -[:APPLIES]->(tm:TreatmentMethod)
             -[:PRESCRIBES]->(f:Formula)
             -[:COMPOSED_OF]->(d:Drug)
WHERE s.name CONTAINS $symptom
RETURN s.name AS symptom,
       st.name AS syndrome_type,
       tm.name AS treatment_method,
       f.name AS formula,
       collect(DISTINCT d.name) AS drugs
LIMIT 10
"""
```

### Pattern 4: Ragas with Custom LLM
**What:** Configure Ragas to use the project's existing LLM (Qwen/GLM/DeepSeek) instead of OpenAI.
**When to use:** In the evaluation pipeline.
**Example:**
```python
# evals/config.py
from langchain_openai import ChatOpenAI
from ragas.llms import LangchainLLMWrapper
from app.core.config import settings

def get_evaluator_llm() -> LangchainLLMWrapper:
    """Create Ragas-compatible LLM wrapper using project's LLM config."""
    provider = settings.LLM_PROVIDER.lower()
    from app.services.llm import LLMService
    config = LLMService.PROVIDER_CONFIGS.get(provider, LLMService.PROVIDER_CONFIGS["qwen"])

    llm = ChatOpenAI(
        api_key=settings.LLM_API_KEY_RESOLVED,
        base_url=settings.LLM_BASE_URL or config["base_url"],
        model=settings.LLM_MODEL_NAME or config["default_model"],
        temperature=0,  # Deterministic for eval consistency
    )
    return LangchainLLMWrapper(llm)
```

### Anti-Patterns to Avoid
- **Reranking the entire result set:** Only rerank the top-20 from RRF, not all results. Cross-encoders are O(n) per query-passage pair.
- **Unbounded Cypher paths:** Always use explicit hop counts and LIMIT. The 5-hop chain is fixed, not `[*..5]` variable-length.
- **Mixing eval and production code:** Ragas and golden-set data must stay in `evals/`, never imported by `backend/app/`.
- **Blocking reranker on cache hits:** When cache returns results, skip reranking entirely (D-05). Cached results are already reranked.
- **Logging raw LLM responses:** Log token counts and latency, never log full response content (privacy + log volume).

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Cross-encoder scoring | Custom transformer inference loop | `sentence_transformers.CrossEncoder` | Handles batching, device placement, scoring. Proven with bge-reranker-v2-m3 |
| RAG evaluation metrics | Custom faithfulness/precision calculators | `ragas` 0.4.3 | Standardized metrics, LLM-as-judge methodology, reproducible |
| Latency measurement | Custom decorator/middleware | `time.perf_counter()` inline | Simplest approach, nanosecond precision, zero dependencies. No need for middleware pattern |
| JSON log formatting | Custom serializer | `pythonjsonlogger` (existing) | Already configured in project. Use `extra={}` dict pattern |
| Terminal table formatting | Manual string formatting | `tabulate` | Clean eval report output with minimal code |

**Key insight:** The project already has `sentence-transformers` installed, structured logging configured, and DI patterns established. Phase 2 extends existing infrastructure rather than adding new systems.

## Common Pitfalls

### Pitfall 1: GPU Memory Exhaustion with Concurrent Models
**What goes wrong:** Loading both embedding model (bge-large-zh-v1.5, ~621MB FP16) and reranker model (bge-reranker-v2-m3, ~1.1GB FP16) simultaneously exhausts GPU memory.
**Why it happens:** Both models are loaded at lifespan start and stay resident. Under peak load, inference batches from both models compete for remaining VRAM.
**How to avoid:** Use FP16 for both models (already done for embeddings). Set reasonable batch sizes (reranker batch_size=16 or less). Monitor VRAM with `torch.cuda.memory_allocated()`. Total ~1.7GB is well within 8GB budget, leaving ~6.3GB for inference batches.
**Warning signs:** CUDA OOM errors, sudden slowdowns during concurrent embedding + reranking.

### Pitfall 2: HybridSearchResult Missing Text Content for Reranker
**What goes wrong:** The current `HybridSearchResult` has `name`, `neo4j_id`, and scores but no text content. The cross-encoder needs actual passage text to score against the query.
**Why it happens:** The original design only needed IDs and scores for RRF fusion. Text content was not preserved through the pipeline.
**How to avoid:** Add a `text` field to `HybridSearchResult` (D-04). Ensure both vector results (Qdrant payload contains text) and graph results carry text content. If graph results lack text, construct it from the drug name + properties.
**Warning signs:** Empty or None passage text being passed to CrossEncoder.predict(), causing meaningless scores.

### Pitfall 3: Ragas Requiring OpenAI API Key by Default
**What goes wrong:** Running `ragas.evaluate()` without configuration defaults to OpenAI GPT-4, which fails if `OPENAI_API_KEY` is not set.
**Why it happens:** Ragas uses OpenAI as default evaluator LLM. The project uses Qwen/GLM/DeepSeek, not OpenAI.
**How to avoid:** Always pass `llm=LangchainLLMWrapper(your_llm)` to `evaluate()`. Configure in `evals/config.py` to use the project's existing LLM provider. Test with a single sample before running full evaluation.
**Warning signs:** `AuthenticationError` or `OPENAI_API_KEY not set` errors when running evals.

### Pitfall 4: Neo4j 5-Hop Query Returns Cartesian Products
**What goes wrong:** The 5-hop chain query produces duplicate rows when a formula contains multiple drugs, or a syndrome links to multiple treatments.
**Why it happens:** Each `MATCH` finds all valid paths; `collect(DISTINCT d.name)` aggregates drugs but other hops may still duplicate.
**How to avoid:** Use `DISTINCT` on the outer query or aggregate at each level. Use `LIMIT` to bound result count. Profile queries with `PROFILE` prefix to verify db hits.
**Warning signs:** Query returns hundreds of rows for a simple symptom, or takes >500ms.

### Pitfall 5: Token Usage Metadata Missing from Some LLM Providers
**What goes wrong:** `AIMessage.usage_metadata` may be `None` for some providers or streaming responses, causing `AttributeError` or `TypeError`.
**Why it happens:** Not all OpenAI-compatible APIs return usage metadata in the same format. Qwen and DeepSeek may differ from the OpenAI spec.
**How to avoid:** Always check `if response.usage_metadata:` before accessing. Default to `{"input_tokens": 0, "output_tokens": 0}` when metadata is unavailable. Log a warning for missing metadata.
**Warning signs:** `NoneType has no attribute 'get'` errors in agent_node.

### Pitfall 6: Ragas Dataset Field Names Changed in v0.4.x
**What goes wrong:** Using old field names (`question`, `answer`, `contexts`) instead of new names (`user_input`, `response`, `retrieved_contexts`) causes Ragas to silently return NaN scores.
**Why it happens:** Ragas v0.2.x used one naming convention; v0.4.x changed to a new one.
**How to avoid:** Use the v0.4.x field names: `user_input`, `response`, `retrieved_contexts`, `reference`. Verify with a single sample before running full batch.
**Warning signs:** All metric scores return as NaN or 0.0.

## Code Examples

### Cross-Encoder Reranking Integration in HybridRetrievalService
```python
# In hybrid_retrieval.py, after Step 4 (RRF sort):

# Step 5: Cross-encoder reranking (D-03)
if self.reranker is not None:
    # Collect text passages for reranking (D-04)
    candidate_texts = [r.text for r in results[:20] if r.text]
    if candidate_texts:
        reranked = self.reranker.rerank(
            query=query,
            passages=candidate_texts,
            top_k=5,
        )
        # Rebuild results list in reranked order
        results = [results[idx] for idx, _score in reranked]
```

### Token Usage Recording in agent_node
```python
# In nodes.py agent_node(), after LLM response:
token_usage = {"input_tokens": 0, "output_tokens": 0}
if hasattr(response, "usage_metadata") and response.usage_metadata:
    token_usage = {
        "input_tokens": response.usage_metadata.get("input_tokens", 0),
        "output_tokens": response.usage_metadata.get("output_tokens", 0),
    }

logger.info(
    "LLM token usage",
    extra={"token_usage": token_usage, "iteration": state.get("iterations", 0) + 1},
)

# Accumulate in state metrics
current_metrics = dict(state.get("metrics", {}))
current_metrics.setdefault("token_usage", []).append(token_usage)
return {"messages": [response], "iterations": ..., "metrics": current_metrics}
```

### Golden Set Data Format
```json
{
  "samples": [
    {
      "user_input": "气虚体质适合吃什么中药？",
      "reference": "气虚体质推荐使用人参、黄芪、白术等补气药物",
      "category": "symptom_search",
      "tags": ["气虚", "体质", "补气"]
    },
    {
      "user_input": "人参和藜芦能一起吃吗？",
      "reference": "人参和藜芦属于十八反配伍禁忌，不可同用",
      "category": "conflict_check",
      "tags": ["配伍禁忌", "十八反"]
    }
  ]
}
```

### Graph Import Script Pattern (following import_risk_data.py)
```python
# scripts/import_syndrome_data.py
import json
from pathlib import Path
from neo4j import GraphDatabase
from app.core.config import settings

SYNDROME_DATA_PATH = Path(__file__).parent / "data" / "syndrome_types.json"

CREATE_SYNDROME_QUERY = """
MERGE (s:Symptom {name: $symptom_name})
MERGE (st:SyndromeType {name: $syndrome_name})
ON CREATE SET st.description = $description
MERGE (s)-[:INDICATES]->(st)
"""

# Pattern: MERGE for idempotency, ON CREATE SET for first-time properties
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Raw RRF fusion output | RRF + cross-encoder reranking | 2023+ (BGE-v2 release) | Measurably better top-k precision. Industry standard two-stage retrieval |
| Ragas v0.2.x field names (question/answer/contexts) | Ragas v0.4.x field names (user_input/response/retrieved_contexts) | 2024 (Ragas 0.3.0) | Breaking API change. Must use new field names |
| sentence-transformers predict() only | sentence-transformers predict() + rank() | 2024 (v3+) | rank() method automates pairing and sorting. Either API works |
| FlagEmbedding-only for BGE rerankers | sentence-transformers CrossEncoder compatible | 2024+ | No need for separate FlagEmbedding package. CrossEncoder handles BGE models natively |

**Deprecated/outdated:**
- Ragas `from ragas.metrics import faithfulness` (v0.2.x style singleton imports) -- still works in 0.4.x but class-based `Faithfulness(llm=...)` is the new recommended pattern for custom LLMs
- `FlagReranker` as the only way to use bge-reranker-v2-m3 -- `CrossEncoder` from sentence-transformers is equally supported

## Open Questions

1. **Qdrant payload text content**
   - What we know: Vector search returns `payload` dict with `name`, `neo4j_id`. Whether it includes full text varies by how data was indexed.
   - What's unclear: Do existing Qdrant payloads store enough text for meaningful cross-encoder scoring? The `embed_to_qdrant.py` script determines what goes into payloads.
   - Recommendation: Read `embed_to_qdrant.py` during implementation. If payloads lack text, either (a) add text to payloads in the indexing script, or (b) fetch text from MySQL/Neo4j at reranking time. Option (a) is preferred for latency.

2. **Graph data sourcing for SyndromeType/TreatmentMethod/Formula**
   - What we know: D-08 specifies pre-built structured datasets (JSON/CSV). No existing data files in the repo.
   - What's unclear: Exact data content and quality. TCM syndrome-treatment-formula mappings are domain-specific.
   - Recommendation: Create a curated seed dataset of 20-30 common syndromes with their treatment chains. Focus on the most frequently queried symptoms (based on existing conflict data: qi deficiency, spleen deficiency, etc.).

3. **Ragas evaluator LLM cost and rate limits**
   - What we know: Each Ragas evaluation call invokes the LLM multiple times per sample (for faithfulness decomposition, answer generation, etc.).
   - What's unclear: Exact token cost per evaluation run with 30-50 samples using Qwen/DeepSeek.
   - Recommendation: Start with 10 samples to estimate cost per sample, then scale. Use the cheapest LLM provider for evaluation (not necessarily the production model).

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| CUDA GPU | Reranker model loading | Yes | RTX 4060 Laptop, 8GB VRAM | CPU mode (much slower, not recommended) |
| sentence-transformers | CrossEncoder reranker | Yes | 5.3.0 | -- |
| Neo4j | Graph expansion, reasoning paths | Yes (Docker) | 5.x | -- |
| Qdrant | Vector search (existing) | Yes (Docker) | -- | -- |
| ragas | RAG evaluation | No (not installed) | 0.4.3 available | Must install via uv |
| datasets (HF) | Ragas data format | No (not installed) | latest | Must install via uv |
| Python 3.11+ | match statements, modern types | Yes | 3.11+ | -- |

**Missing dependencies with no fallback:**
- `ragas` and `datasets` must be installed for EVAL-01

**Missing dependencies with fallback:**
- None

## Sources

### Primary (HIGH confidence)
- sentence-transformers CrossEncoder class -- verified available in installed 5.3.0 via `from sentence_transformers import CrossEncoder`
- BAAI/bge-reranker-v2-m3 compatibility with CrossEncoder -- confirmed via multiple sources (sbert.net, HuggingFace)
- Ragas 0.4.3 API (user_input/response/retrieved_contexts fields) -- verified via ragas.io docs
- Ragas LangchainLLMWrapper for custom LLM -- verified via ragas.io customization docs
- FlagEmbedding 1.3.5 available but not needed -- sentence-transformers covers the use case
- GPU: RTX 4060 Laptop, 8GB VRAM -- verified via torch.cuda

### Secondary (MEDIUM confidence)
- bge-reranker-v2-m3 model size ~568M params, ~1.1GB FP16 -- multiple web sources agree
- Ragas v0.4.x field name changes from v0.2.x -- web documentation, multiple tutorials confirm
- Neo4j 5-hop query performance -- general Neo4j best practices docs

### Tertiary (LOW confidence)
- Exact Ragas token cost per evaluation sample -- depends on evaluator LLM, need to measure empirically
- bge-reranker-v2-m3 exact inference latency on RTX 4060 -- need to benchmark; expect ~50-100ms for 20 pairs based on model size

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - all libraries verified installed or available via pip, versions confirmed
- Architecture: HIGH - follows established Phase 1 patterns (DI, structured logging, singleton services)
- Pitfalls: HIGH - based on codebase analysis (missing text field, provider metadata variance) and verified API changes (Ragas v0.4.x)
- Graph expansion: MEDIUM - Cypher patterns are standard but data content quality depends on curation effort

**Research date:** 2026-04-04
**Valid until:** 2026-05-04 (stable ecosystem, 30-day validity)
