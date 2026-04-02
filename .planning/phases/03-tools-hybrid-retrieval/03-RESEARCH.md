# Phase 3: Tools + Hybrid Retrieval - Research

**Researched:** 2026-04-02
**Domain:** LangChain Tools, RRF Hybrid Retrieval, Pydantic Structured Outputs
**Confidence:** HIGH

## Summary

Phase 3 implements 6 Agent tools as stable, testable functions with Pydantic response models, and a hybrid retrieval service combining vector (Qdrant) and graph (Neo4j) searches via RRF fusion. Tools wrap existing `TCMGraphService` and `VectorService` with structured outputs, enabling Agent consumption in Phase 4 without null-handling complexity.

**Primary recommendation:** Use LangChain `@tool` decorator with Pydantic response models. Each tool returns a structured model (never None), enabling Agent to process predictable schemas. Hybrid retrieval uses RRF with k=60 (empirically validated), merging vector similarity scores with graph rank positions.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** 每个工具定义专属 Pydantic 模型（如 `DrugDetailResponse`, `ConflictCheckResponse`, `HybridSearchResponse`），字段明确，自动校验，文档友好
- **D-02:** 返回结构包含 `neo4j_id` 字段用于溯源，便于后续查询和结果追踪
- **D-03:** 未找到数据时返回空集合/空模型而非 None，Agent 无需处理 null 检查
- **D-04:** 混合检索结果标注来源（`vector`/`graph`/`both`）和原始分数，支持 RRF 排序透明化

### Claude's Discretion
以下细节由 planner/researcher 决定：
- RRF 融合参数（k 值、各召回源数量）
- Tool 注册模式（LangChain @tool 装饰器 vs 手动 Tool 类）
- tools/ 目录组织方式
- 错误处理策略的具体实现

### Deferred Ideas (OUT OF SCOPE)
None — 讨论保持在 Phase 范围内。
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| RETR-03 | 混合检索实现（向量 + 图谱），使用 RRF 融合排序 | RRF algorithm (k=60), HybridRetrievalService design, source annotation pattern |
| RETR-04 | 结构化来源引用，标注哪个图谱节点/路径支撑了回答 | neo4j_id in payload, source field in response models |
| TOOL-01 | `search_drug_by_name` 工具，按名称查询中药详情 | @tool decorator pattern, DrugDetailResponse model, wrap TCMGraphService.get_drug_details() |
| TOOL-02 | `search_drugs_by_symptom` 工具，按症状查询推荐中药（含体质兼容过滤） | DrugsListResponse model, constitution filtering via User.constitutions field |
| TOOL-03 | `check_drug_conflicts` 工具，检测配伍禁忌 | ConflictCheckResponse model, wrap TCMGraphService.detect_conflicts_in_text() |
| TOOL-04 | `get_constitution_profile` 工具，获取用户体质档案 | ConstitutionProfileResponse model, User.constitutions JSON field |
| TOOL-05 | `retrieve_hybrid` 工具，混合检索（向量 + 图谱） | HybridSearchResponse model, HybridRetrievalService class |
| TOOL-06 | 工具注册表（registry），统一收集所有 @tool 函数 | Tool registry pattern, list comprehension for create_react_agent() |
</phase_requirements>

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| langchain | 1.2.13 | Tool framework (@tool decorator, StructuredTool) | Official LangChain tool definition patterns |
| langgraph | 1.1.3 | Agent tool binding (create_react_agent) | Prebuilt ReAct agent accepts tool list |
| pydantic | Built-in | Structured response models | Field validation, schema documentation for LLM |
| neo4j | 6.1.0 | Graph queries for tools | Existing TCMGraphService wraps driver |
| qdrant-client | 1.17.1 | Vector search for hybrid retrieval | Existing VectorService wraps client |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| langchain-core | (via langchain) | Tool base classes | Only if @tool insufficient for complex tools |
| pytest | 8.0+ | Tool unit testing | Mock Neo4j/Qdrant, validate response models |
| pytest-asyncio | 0.23+ | Async tool testing | Tools calling async services |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| @tool decorator | StructuredTool class | @tool is simpler; StructuredTool for complex initialization |
| Pydantic response | Dict return | Dict loses validation; Pydantic enables Agent schema understanding |
| RRF k=60 | Custom weighted merge | k=60 empirically validated; custom weights need tuning |

**Installation:** Already in pyproject.toml. No new dependencies needed.

**Version verification:**
```
langchain>=1.2.13 (current)
langgraph>=1.1.3 (current)
pydantic-settings>=2.0.0 (current)
neo4j>=6.1.0 (current)
qdrant-client>=1.17.1 (current)
pytest>=8.0 (dev)
pytest-asyncio>=0.23 (dev)
```

## Architecture Patterns

### Recommended Project Structure
```
backend/app/
├── tools/                    # NEW: Agent tool definitions
│   ├── __init__.py           # Tool registry: ALL_TOOLS list
│   ├── drug_tools.py         # TOOL-01, TOOL-02, TOOL-03
│   ├── user_tools.py         # TOOL-04
│   ├── retrieval_tools.py    # TOOL-05
│   └── responses.py          # Pydantic response models (shared)
├── services/
│   ├── graph_service.py      # EXISTING: TCMGraphService
│   ├── vector_service.py     # EXISTING: VectorService
│   └── hybrid_retrieval.py   # NEW: HybridRetrievalService (RRF)
├── models/
│   ├── user.py               # EXISTING: User.constitutions field
│   └── drug.py               # EXISTING: Drug model
```

### Pattern 1: @tool Decorator with Pydantic Response
**What:** LangChain `@tool` decorator wraps function with Tool metadata. Return type annotation becomes tool schema.
**When to use:** All TOOL-01~06. Simplest pattern for function-based tools.
**Example:**
```python
# Source: LangGraph documentation patterns
from langchain_core.tools import tool
from pydantic import BaseModel, Field
from typing import Literal

class DrugDetailResponse(BaseModel):
    """Structured response for drug detail queries."""
    neo4j_id: int = Field(description="Source Neo4j node ID for traceability")
    name: str = Field(description="Drug name in Chinese")
    ingredients: list[str] = Field(default_factory=list, description="Contained ingredients")
    symptoms: list[str] = Field(default_factory=list, description="Treated symptoms")
    source: Literal["graph"] = "graph"

@tool
def search_drug_by_name(drug_name: str) -> DrugDetailResponse:
    """Search for a TCM drug by its name. Returns drug details with ingredients and symptoms.
    
    Args:
        drug_name: The Chinese name of the drug to search (e.g., "人参", "黄芪")
    
    Returns:
        DrugDetailResponse with drug details, or empty fields if not found.
    """
    result = tcm_graph.get_drug_details(drug_name)
    if not result:
        # D-03: Return empty model, not None
        return DrugDetailResponse(neo4j_id=-1, name=drug_name, ingredients=[], symptoms=[])
    return DrugDetailResponse(
        neo4j_id=result.get("neo4j_id", -1),  # D-02: Include for traceability
        name=result["drug"],
        ingredients=result["ingredients"],
        symptoms=result["symptoms"],
    )
```

### Pattern 2: Tool Registry
**What:** Centralized list collecting all @tool functions for Agent binding.
**When to use:** TOOL-06. Enables `create_react_agent(model, ALL_TOOLS)`.
**Example:**
```python
# backend/app/tools/__init__.py
from app.tools.drug_tools import search_drug_by_name, search_drugs_by_symptom, check_drug_conflicts
from app.tools.user_tools import get_constitution_profile
from app.tools.retrieval_tools import retrieve_hybrid

ALL_TOOLS = [
    search_drug_by_name,
    search_drugs_by_symptom,
    check_drug_conflicts,
    get_constitution_profile,
    retrieve_hybrid,
]

# Usage in Phase 4:
# agent = create_react_agent(llm_service.chat_model, ALL_TOOLS)
```

### Pattern 3: RRF Hybrid Retrieval
**What:** Reciprocal Rank Fusion merges multiple ranking lists into unified score.
**When to use:** TOOL-05, RETR-03. Combines VectorService.search() and TCMGraphService queries.
**Formula:**
```
RRF(d) = sum(1 / (k + rank_i(d))) for each ranking list i

Where:
- k = 60 (empirically validated default)
- rank_i(d) = position of document d in ranking list i (1-indexed)
```
**Example:**
```python
# Source: Cormack, Clarke, & Buettcher (2009) - RRF paper
def reciprocal_rank_fusion(
    vector_results: list[dict],  # From VectorService.search()
    graph_results: list[dict],   # From TCMGraphService
    k: int = 60,
) -> list[dict]:
    """Merge vector and graph results via RRF scoring."""
    rrf_scores: dict[int, float] = {}
    
    # Vector results ranked by cosine similarity
    for rank, hit in enumerate(vector_results, start=1):
        doc_id = hit["payload"]["neo4j_id"]
        rrf_scores[doc_id] = rrf_scores.get(doc_id, 0) + 1 / (k + rank)
    
    # Graph results ranked by query order
    for rank, hit in enumerate(graph_results, start=1):
        doc_id = hit.get("neo4j_id", -1)
        rrf_scores[doc_id] = rrf_scores.get(doc_id, 0) + 1 / (k + rank)
    
    # Sort by combined RRF score (descending)
    sorted_ids = sorted(rrf_scores.keys(), key=lambda x: rrf_scores[x], reverse=True)
    
    # Build merged results with source annotation (D-04)
    merged = []
    for doc_id in sorted_ids:
        in_vector = doc_id in {h["payload"]["neo4j_id"] for h in vector_results}
        in_graph = doc_id in {h.get("neo4j_id") for h in graph_results}
        source: Literal["vector", "graph", "both"] = "both" if (in_vector and in_graph) else ("vector" if in_vector else "graph")
        
        merged.append({
            "neo4j_id": doc_id,
            "rrf_score": rrf_scores[doc_id],
            "source": source,
            # Additional fields from original hits...
        })
    return merged
```

### Pattern 4: Constitution Filtering
**What:** Filter drug recommendations based on User.constitutions field.
**When to use:** TOOL-02. Excludes drugs contraindicated for user's constitution.
**Example:**
```python
# User.constitutions is List[str] (from models/user.py)
# Example: ["气虚质", "阳虚质"]

@tool
def search_drugs_by_symptom(
    symptom: str,
    user_constitutions: list[str],  # Injected from Agent state
) -> DrugsListResponse:
    """Search drugs treating symptom, filtered by constitution compatibility."""
    # Step 1: Get drugs from graph
    drug_names = tcm_graph.find_drugs_by_symptom(symptom)
    
    # Step 2: For each drug, check constitution contraindications
    compatible_drugs = []
    for name in drug_names:
        details = tcm_graph.get_drug_details(name)
        # Constitution filtering logic here (depends on Neo4j CONTRAINDICATED_FOR relationships)
        compatible_drugs.append({
            "name": name,
            "neo4j_id": details.get("neo4j_id", -1) if details else -1,
            "constitution_safe": True,  # Placeholder for actual logic
        })
    
    return DrugsListResponse(drugs=compatible_drugs, symptom=symptom)
```

### Anti-Patterns to Avoid
- **Returning None from tools:** Agent cannot handle None; returns empty Pydantic model per D-03
- **Hardcoded Neo4j connection in tools:** Use TCMGraphService singleton, not direct driver
- **Missing neo4j_id in response:** Breaks RETR-04 traceability requirement
- **RRF without source annotation:** Agent cannot explain which source contributed
- **Dict returns instead of Pydantic:** Loses validation and LLM schema understanding

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Tool metadata/schema | Custom Tool class with manual schema | @tool decorator | Decorator extracts schema from type hints automatically |
| Response validation | Manual dict validation | Pydantic BaseModel | Automatic validation, clear error messages, Agent-friendly |
| Hybrid retrieval scoring | Custom weighted average | RRF algorithm | RRF empirically validated, handles rank normalization |
| Neo4j connection in tools | Direct GraphDatabase.driver() | TCMGraphService singleton | Centralized config, connection pooling, existing patterns |
| Vector search in tools | Direct QdrantClient | VectorService singleton | Model loaded once, embedding cached, existing patterns |

**Key insight:** LangChain's @tool decorator + Pydantic response models eliminate 90% of hand-rolled tool infrastructure. Only HybridRetrievalService needs custom RRF implementation.

## Common Pitfalls

### Pitfall 1: Tool Returns None on Empty Result
**What goes wrong:** Agent receives None, cannot process, may crash or loop.
**Why it happens:** Developer follows standard Python "return None if not found" pattern.
**How to avoid:** Per D-03, return empty Pydantic model with default values.
**Warning signs:** `if result is None:` checks in Agent code; tool returns `None` in docstring.

### Pitfall 2: Missing neo4j_id in Response
**What goes wrong:** RETR-04 traceability broken; cannot link answer to source node.
**Why it happens:** Developer forgets to include neo4j_id field in response model.
**How to avoid:** All response models must have `neo4j_id: int` field (D-02).
**Warning signs:** Response model without neo4j_id; test not checking for neo4j_id presence.

### Pitfall 3: RRF Score Not Normalized
**What goes wrong:** Scores incomparable across queries; ranking unstable.
**Why it happens:** Using raw similarity scores instead of rank positions.
**How to avoid:** RRF uses rank position (1, 2, 3...), not raw scores. Formula: `1/(k+rank)`.
**Warning signs:** HybridSearchResponse has vector_score/graph_score but no rrf_score.

### Pitfall 4: Constitution Filtering Not Implemented
**What goes wrong:** TOOL-02 returns all drugs without safety filtering.
**Why it happens:** Constitution contraindication data may not exist in Neo4j.
**How to avoid:** Check Neo4j for CONTRAINDICATED_FOR relationships; if absent, return all drugs with warning flag.
**Warning signs:** search_drugs_by_symptom returns unfiltered list; no constitution check in implementation.

### Pitfall 5: Tool Registry Not Centralized
**What goes wrong:** Agent binding requires manual tool list; easy to miss tools.
**Why it happens:** Tools scattered across files without collection point.
**How to avoid:** Use tools/__init__.py with ALL_TOOLS list (TOOL-06).
**Warning signs:** create_react_agent() call has incomplete tool list.

## Code Examples

Verified patterns from existing codebase:

### Existing TCMGraphService Pattern
```python
# Source: backend/app/services/graph_service.py
class TCMGraphService:
    def get_drug_details(self, drug_name: str) -> dict | None:
        """Returns dict with drug, ingredients, symptoms, or None."""
        query = """
        MATCH (d:Drug)
        WHERE d.name CONTAINS $drug_name
        OPTIONAL MATCH (d)-[:CONTAINS]->(i:Ingredient)
        OPTIONAL MATCH (d)-[:TREATS]->(s:Symptom)
        RETURN d.name AS drug, 
               collect(DISTINCT i.name) AS ingredients, 
               collect(DISTINCT s.name) AS symptoms
        LIMIT 1
        """
        # ... returns dict or None

    def detect_conflicts_in_text(self, user_text: str) -> list:
        """Returns list of conflict pairs with type and reason."""
        # Returns [] if no conflicts (already follows D-03)
```

### Existing VectorService Pattern
```python
# Source: backend/app/services/vector_service.py
def search(self, collection_name: str, query: str, limit: int = 10) -> list[dict]:
    """Returns list of {id, score, payload} dicts."""
    # Returns [] if no results (already follows D-03)
```

### Response Model Pattern
```python
# Source: CONTEXT.md D-01 specification
from pydantic import BaseModel, Field
from typing import Literal

class DrugDetailResponse(BaseModel):
    neo4j_id: int = Field(description="Source Neo4j node ID")
    name: str = Field(description="Drug name")
    ingredients: list[str] = Field(default_factory=list)
    symptoms: list[str] = Field(default_factory=list)
    source: Literal["graph"] = "graph"

class ConflictCheckResponse(BaseModel):
    has_conflicts: bool = Field(description="Whether conflicts detected")
    conflicts: list[dict] = Field(default_factory=list, description="Conflict pairs with severity")
    source: Literal["graph"] = "graph"

class HybridSearchResult(BaseModel):
    neo4j_id: int
    name: str
    source: Literal["vector", "graph", "both"]
    vector_score: float | None = None
    graph_score: float | None = None
    rrf_score: float

class HybridSearchResponse(BaseModel):
    query: str
    results: list[HybridSearchResult] = Field(default_factory=list)
    vector_count: int = 0
    graph_count: int = 0
    merged_count: int = 0
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Dict returns from tools | Pydantic response models | LangChain 0.1+ | LLM understands schema, validation automatic |
| Manual tool registration | @tool decorator + registry | LangChain 0.1+ | Schema extraction automatic, type-safe |
| Weighted score merging | RRF rank fusion | Cormack et al. 2009 | Normalized scores, rank-based stability |

**Deprecated/outdated:**
- `Tool` class with manual `args_schema`: Use `@tool` decorator instead
- Raw similarity score merging: Use RRF for hybrid retrieval

## Open Questions

1. **Constitution Contradication Data**
   - What we know: User.constitutions field exists (List[str])
   - What's unclear: Whether Neo4j has CONTRAINDICATED_FOR relationships for constitution filtering
   - Recommendation: Query Neo4j schema; if absent, implement placeholder with warning flag

2. **Graph Score in RRF**
   - What we know: Vector search returns cosine similarity score
   - What's unclear: What "score" to use for graph results (Cypher has no similarity)
   - Recommendation: Use rank position only (no raw score); graph_score field can be None

## Environment Availability

> Phase depends on Neo4j and Qdrant services (existing from Phase 2).

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Neo4j | TCMGraphService | Docker | 5.15.0 | — |
| Qdrant | VectorService | Docker | 1.17.1 | — |
| sentence-transformers | VectorService.embed_query | pip | 5.3.0 | — |
| pytest | Tool testing | pip | 8.0+ | — |
| pytest-asyncio | Async tool tests | pip | 0.23+ | — |

**Missing dependencies with no fallback:**
- None — All dependencies in pyproject.toml

**Missing dependencies with fallback:**
- None

## Validation Architecture

> nyquist_validation is enabled in .planning/config.json.

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 8.0+ |
| Config file | pyproject.toml (tool.pytest.ini_options) |
| Quick run command | `pytest tests/test_tools.py -v -x` |
| Full suite command | `pytest tests/ -v --cov=app/tools --cov-report=term-missing` |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| TOOL-01 | search_drug_by_name returns DrugDetailResponse with neo4j_id | unit | `pytest tests/test_drug_tools.py::test_search_drug_by_name_returns_structured_response -x` | Wave 0 |
| TOOL-02 | search_drugs_by_symptom filters by constitution | unit | `pytest tests/test_drug_tools.py::test_search_drugs_by_symptom_filters_constitution -x` | Wave 0 |
| TOOL-03 | check_drug_conflicts returns ConflictCheckResponse | unit | `pytest tests/test_drug_tools.py::test_check_drug_conflicts_returns_conflicts -x` | Wave 0 |
| TOOL-04 | get_constitution_profile returns user constitutions | unit | `pytest tests/test_user_tools.py::test_get_constitution_profile_returns_user_constitutions -x` | Wave 0 |
| TOOL-05 | retrieve_hybrid returns RRF-ranked results with source annotation | unit | `pytest tests/test_retrieval_tools.py::test_retrieve_hybrid_rrf_scoring -x` | Wave 0 |
| TOOL-06 | ALL_TOOLS registry contains all 5 tool functions | unit | `pytest tests/test_tools_registry.py::test_all_tools_registered -x` | Wave 0 |
| RETR-03 | RRF algorithm correctly merges vector+graph results | unit | `pytest tests/test_hybrid_retrieval.py::test_rrf_merges_vector_and_graph -x` | Wave 0 |
| RETR-04 | All responses include neo4j_id field | unit | `pytest tests/test_responses.py::test_all_responses_have_neo4j_id -x` | Wave 0 |

### Sampling Rate
- **Per task commit:** `pytest tests/test_tools.py -v -x` (affected tool tests only)
- **Per wave merge:** `pytest tests/ -v --cov=app/tools` (all tool tests + coverage)
- **Phase gate:** Full suite green + coverage > 80% before `/gsd:verify-work`

### Wave 0 Gaps
- [ ] `tests/test_drug_tools.py` — covers TOOL-01, TOOL-02, TOOL-03 (mock Neo4j)
- [ ] `tests/test_user_tools.py` — covers TOOL-04 (mock User model)
- [ ] `tests/test_retrieval_tools.py` — covers TOOL-05 (mock VectorService + TCMGraphService)
- [ ] `tests/test_tools_registry.py` — covers TOOL-06 (import verification)
- [ ] `tests/test_hybrid_retrieval.py` — covers RETR-03 (RRF algorithm unit tests)
- [ ] `tests/test_responses.py` — covers RETR-04 (Pydantic model validation)
- [ ] `tests/fixtures/mock_services.py` — shared fixtures for mock Neo4j/Qdrant
- [ ] Update `tests/conftest.py` — add mock service fixtures

### Mocking Strategy
| Service | Mock Approach | Key Methods to Mock |
|---------|---------------|---------------------|
| TCMGraphService | `unittest.mock.patch` or pytest-mock `mocker` | `get_drug_details()`, `find_drugs_by_symptom()`, `detect_conflicts_in_text()` |
| VectorService | Mock Qdrant client response | `search()`, `embed_query()` |
| User model | Tortoise mock or in-memory test DB | `User.get(id=...)` returning mock user with constitutions |

**Example mock fixture:**
```python
# tests/fixtures/mock_services.py
from unittest.mock import MagicMock, patch
import pytest

@pytest.fixture
def mock_graph_service():
    """Mock TCMGraphService for tool testing."""
    with patch("app.tools.drug_tools.tcm_graph") as mock:
        mock.get_drug_details.return_value = {
            "drug": "人参",
            "ingredients": ["人参皂苷"],
            "symptoms": ["气虚", "脾虚"],
            "neo4j_id": 123,
        }
        mock.find_drugs_by_symptom.return_value = ["人参", "黄芪"]
        mock.detect_conflicts_in_text.return_value = []
        yield mock

@pytest.fixture
def mock_vector_service():
    """Mock VectorService for hybrid retrieval testing."""
    with patch("app.services.hybrid_retrieval.vector_service") as mock:
        mock.search.return_value = [
            {"id": 1, "score": 0.85, "payload": {"name": "人参", "neo4j_id": 123}},
        ]
        yield mock
```

### Acceptance Criteria (Programmatic)
1. **TOOL-01:** `search_drug_by_name("人参")` returns `DrugDetailResponse` with `neo4j_id >= 0`
2. **TOOL-02:** `search_drugs_by_symptom("脾虚", ["气虚质"])` returns `DrugsListResponse` with filtered drugs
3. **TOOL-03:** `check_drug_conflicts(["人参", "藜芦"])` returns `ConflictCheckResponse(has_conflicts=True)`
4. **TOOL-04:** `get_constitution_profile(user_id=1)` returns user's constitutions list
5. **TOOL-05:** `retrieve_hybrid("补气")` returns `HybridSearchResponse` with `rrf_score > 0` for all results
6. **TOOL-06:** `len(ALL_TOOLS) == 5` and all are callable tool functions
7. **RETR-03:** RRF formula correctly merges two ranking lists (verify with known input/output)
8. **RETR-04:** All response models have `neo4j_id: int` field defined

## Sources

### Primary (HIGH confidence)
- LangGraph Tool Documentation: https://langchain-ai.github.io/langgraph/how-tos/tool-calling/
- LangChain Tool Patterns: https://python.langchain.com/docs/modules/tools/
- RRF Algorithm: Cormack, Clarke, & Buettcher (2009) — "Reciprocal Rank Fusion outperforms Condorcet and individual Rank Learning Methods"
- Existing codebase: `backend/app/services/graph_service.py`, `backend/app/services/vector_service.py`

### Secondary (MEDIUM confidence)
- LangGraph ReAct Tutorial: https://langchain-ai.github.io/langgraph/tutorials/quickstart/
- pytest Mocking Patterns: https://docs.pytest.org/en/stable/explanation/fixtures.html
- LangChain Testing Guide: https://python.langchain.com/docs/how_to/testing/

### Tertiary (LOW confidence)
- Web search results for constitution filtering patterns (no authoritative source found)

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — All libraries already in pyproject.toml, versions verified
- Architecture: HIGH — LangChain @tool pattern is standard; RRF algorithm is well-documented
- Pitfalls: HIGH — Derived from CONTEXT.md decisions and existing code patterns
- Validation: HIGH — pytest framework established in Phase 1; mock patterns standard

**Research date:** 2026-04-02
**Valid until:** 30 days (stable patterns; LangChain API stable)

---
*Phase: 03-tools-hybrid-retrieval*
*Research complete: 2026-04-02*