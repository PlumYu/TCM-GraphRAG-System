# Architecture Research

**Domain:** TCM AI Diagnosis System — GraphRAG + ReAct Agent + Persistent Memory
**Researched:** 2026-04-01
**Confidence:** MEDIUM-HIGH (based on codebase analysis + ecosystem knowledge; web access unavailable for live verification)

---

## Standard Architecture

### System Overview

```
┌──────────────────────────────────────────────────────────────────┐
│                         Frontend Layer                           │
│   Vue 3 + Pinia + EventSource (SSE)                             │
│   ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────────┐  │
│   │  Chat UI │  │  Graph   │  │  Profile │  │  Tool Events │  │
│   │ (stream) │  │  Visual  │  │  & Auth  │  │  (visible)   │  │
│   └────┬─────┘  └────┬─────┘  └────┬─────┘  └──────┬───────┘  │
└────────┼─────────────┼─────────────┼────────────────┼───────────┘
         │ SSE + REST  │             │                │
┌────────▼─────────────▼─────────────▼────────────────▼───────────┐
│                          API Layer                               │
│   FastAPI — /api/chat/stream  /api/auth  /api/drugs  /api/graph │
│   ┌──────────────────────────────────────────────────────────┐  │
│   │  JWT Auth Middleware  +  Request Validation (Pydantic)   │  │
│   └──────────────────────────────────────────────────────────┘  │
└───────────────────────────────┬──────────────────────────────────┘
                                │
┌───────────────────────────────▼──────────────────────────────────┐
│                      Agent Orchestration Layer                    │
│                                                                   │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │              LangGraph ReAct Agent                          │ │
│  │                                                             │ │
│  │  ┌──────────┐      ┌──────────┐      ┌──────────────────┐  │ │
│  │  │  Memory  │      │  Tools   │      │  Agent Loop      │  │ │
│  │  │  Node    │ ───> │  Node    │ ───> │  (reason+act)    │  │ │
│  │  └──────────┘      └──────────┘      └──────────────────┘  │ │
│  │       ↑                  ↑                                  │ │
│  │  Mem0 Client       Tool Registry                            │ │
│  └─────────────────────────────────────────────────────────────┘ │
└───────┬─────────────────┬───────────────────────────────────────┘
        │                 │
┌───────▼──────┐  ┌───────▼─────────────────────────────────────┐
│ Memory Layer │  │              Tool Execution Layer            │
│              │  │                                              │
│  ┌─────────┐ │  │ ┌──────────┐ ┌──────────┐ ┌─────────────┐  │
│  │  Mem0   │ │  │ │  Graph   │ │  Vector  │ │  Conflict   │  │
│  │  Client │ │  │ │  Lookup  │ │  Search  │ │  Checker    │  │
│  │  (user  │ │  │ │  Tool    │ │  Tool    │ │  Tool       │  │
│  │  scoped)│ │  │ └────┬─────┘ └────┬─────┘ └──────┬──────┘  │
│  └────┬────┘ │  │      │            │               │         │
│       │      │  └──────┼────────────┼───────────────┼─────────┘
└───────┼──────┘         │            │               │
        │         ┌──────▼──────┐  ┌──▼──────────┐   │
        │         │   Neo4j     │  │ Vector DB   │   │
        │         │  (Cypher)   │  │(Chroma/Milvus)  │
        │         └─────────────┘  └─────────────┘   │
        │                                             │
        │         ┌───────────────────────────────────▼─────────┐
        │         │              MySQL (Tortoise ORM)            │
        │         │  Users  │  ChatHistory  │  Drugs  │  Rules  │
        │         └─────────────────────────────────────────────┘
        │
  ┌─────▼───────────────────────────────────────────────────────┐
  │  Mem0 Storage Backend (PostgreSQL or built-in vector store)  │
  └─────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────────┐
│                     LLM Abstraction Layer                        │
│  ┌────────────┐  ┌────────────┐  ┌────────────┐                 │
│  │   Qwen     │  │   GLM-4    │  │  DeepSeek  │  (swappable)   │
│  │  (default) │  │            │  │            │                 │
│  └────────────┘  └────────────┘  └────────────┘                 │
│  Unified via: langchain-openai (OpenAI-compatible base_url)      │
└──────────────────────────────────────────────────────────────────┘
```

### Component Responsibilities

| Component | Responsibility | Key Boundary |
|-----------|----------------|--------------|
| FastAPI Router | HTTP lifecycle, SSE streaming, JWT validation | Knows nothing about agent internals |
| ReAct Agent (LangGraph) | Reasoning loop, tool dispatch, answer synthesis | Receives user_id + question; returns answer stream |
| Memory Node | Load/save Mem0 memories before/after agent turn | Called at agent boundaries, not inside tool execution |
| Tool Registry | Register TCM-domain tools as LangChain `@tool` functions | Each tool is stateless; side-effects go to databases |
| LLM Abstraction | Swap-able LLM provider behind unified interface | Provider change = config only, no business logic change |
| Hybrid Retriever | Combine vector similarity + graph Cypher results | Returns merged, de-duplicated context string |
| Tortoise ORM Layer | Async DB access for users, history, drugs, rules | No direct SQL strings; query via ORM or raw parameterized |
| Neo4j Service | Graph queries (drug details, conflict detection, visual) | Singleton driver; async session per call |
| Vector Store | Semantic similarity search over TCM entity embeddings | Accessed only through Hybrid Retriever, never directly by agent |
| Mem0 Client | Persistent cross-session user memory (constitution, preferences) | Scoped by `user_id`; never shares memory across users |

---

## Recommended Project Structure

```
backend/
├── app/
│   ├── agent/
│   │   ├── graph.py            # LangGraph graph definition (create_react_agent or custom)
│   │   ├── state.py            # AgentState TypedDict
│   │   ├── memory.py           # Mem0 integration: load_memories(), save_memories()
│   │   └── prompts.py          # System prompt templates (extracted from business logic)
│   ├── tools/                  # NEW — one file per tool domain
│   │   ├── drug_lookup.py      # @tool: search drugs by name/symptom
│   │   ├── conflict_check.py   # @tool: detect 十八反/十九畏
│   │   ├── symptom_search.py   # @tool: find drugs by symptom (hybrid retrieval)
│   │   ├── constitution.py     # @tool: fetch/update user constitution profile
│   │   └── registry.py         # Collect all tools into a list for agent binding
│   ├── retrieval/              # NEW — hybrid retrieval logic
│   │   ├── graph_retriever.py  # Neo4j Cypher queries (moved from graph_service.py)
│   │   ├── vector_retriever.py # Vector store query wrapper
│   │   └── hybrid.py          # Merge and rank results from both retrievers
│   ├── llm/                    # NEW — replaces services/llm.py
│   │   ├── provider.py         # LLMProvider Protocol + factory function
│   │   ├── qwen.py             # Qwen-specific config
│   │   ├── glm.py              # GLM-4 config
│   │   └── deepseek.py         # DeepSeek config
│   ├── models/                 # Tortoise ORM models (replaces SQLAlchemy)
│   │   ├── user.py
│   │   ├── history.py
│   │   ├── drug.py
│   │   └── risk_rule.py
│   ├── routers/
│   │   ├── chat.py             # POST /chat/stream — SSE with tool event emission
│   │   ├── auth.py
│   │   ├── drugs.py
│   │   ├── graph.py
│   │   └── user.py
│   ├── services/
│   │   └── graph_service.py    # Thin wrapper; heavy logic moves to retrieval/
│   ├── core/
│   │   ├── config.py           # Settings (pydantic-settings)
│   │   └── security.py         # JWT
│   ├── db/
│   │   └── init.py             # Tortoise ORM init (register_tortoise)
│   └── main.py
├── prompts/                    # Versioned prompt templates (NOT in business code)
│   ├── system_persona.txt      # 小元 persona
│   ├── strict_grounding.txt    # Anti-hallucination instruction
│   └── conflict_warning.txt    # 配伍禁忌 injection template
├── tests/
│   ├── test_tools.py
│   ├── test_retrieval.py
│   └── test_agent.py
├── pyproject.toml              # uv managed dependencies
└── .env
```

### Structure Rationale

- **tools/**: Each tool is an independent, testable unit. The registry pattern (`registry.py`) makes adding/removing tools a one-line change without touching agent code.
- **retrieval/**: Separates hybrid retrieval from both the agent and the Neo4j service. The agent calls `hybrid.py`; it doesn't know which backend returned what.
- **llm/**: Provider abstraction decouples business logic from vendor API specifics. Adding a new model = adding one config file.
- **prompts/**: Version-controlled, not interpolated in Python strings. Load at startup; parameterize at call time.
- **models/**: Tortoise ORM models are 1:1 replacement for SQLAlchemy models in structure, so migration is mechanical.

---

## Architectural Patterns

### Pattern 1: LangGraph ReAct Agent with Custom TCM Tools

**What:** Replace the fixed 3-node pipeline (triage → extract → retrieve) with a ReAct loop. The agent reasons about which tool to call, calls it, observes the result, and repeats until it can answer.

**When to use:** Multi-step reasoning, open-ended tool selection, complex queries requiring multiple graph lookups.

**Trade-offs:**
- Pro: Handles queries the fixed pipeline would misroute; tool calls are inspectable
- Con: More LLM calls per request; harder to guarantee termination; needs max_iterations guard

**Implementation approach:**

```python
# app/agent/graph.py
from langgraph.prebuilt import create_react_agent
from app.tools.registry import ALL_TCM_TOOLS
from app.llm.provider import get_llm
from app.agent.prompts import build_system_prompt

def build_tcm_agent(user_id: str, constitutions: list[str]) -> CompiledGraph:
    llm = get_llm()  # returns ChatOpenAI-compatible instance
    system_prompt = build_system_prompt(user_id, constitutions)
    
    return create_react_agent(
        model=llm,
        tools=ALL_TCM_TOOLS,
        state_modifier=system_prompt,  # injects persona + anti-hallucination rules
        checkpointer=None,  # Mem0 handles persistence, not LangGraph checkpointer
    )
```

**Key detail:** `create_react_agent` from `langgraph.prebuilt` (LangGraph 0.2+) handles the ReAct loop. The `state_modifier` parameter injects the system prompt (persona + grounding rules) without polluting the tool definitions.

**Tool definition pattern:**

```python
# app/tools/drug_lookup.py
from langchain_core.tools import tool
from app.retrieval.hybrid import hybrid_retrieve

@tool
def search_drug_by_name(drug_name: str) -> str:
    """
    Search the TCM knowledge graph for a specific drug.
    Returns ingredients, indications, and contraindications.
    Use this when the user asks about a specific herbal medicine by name.
    
    Args:
        drug_name: Chinese name of the drug (e.g., 人参, 黄芪)
    """
    return hybrid_retrieve(query=drug_name, mode="drug_detail")


@tool
def check_drug_conflicts(drugs: list[str]) -> str:
    """
    Check for 十八反/十九畏 (eighteen incompatibles / nineteen antagonists) conflicts.
    Always call this when the user mentions combining multiple drugs.
    
    Args:
        drugs: List of drug names to check for mutual conflicts
    """
    from app.retrieval.graph_retriever import detect_conflicts
    return detect_conflicts(drugs)
```

**Critical tool design rules:**
1. Docstrings ARE the tool descriptions the LLM sees — write them as instructions to the model
2. Return plain strings (not dicts) so the agent can read results directly
3. No side effects in tools; database writes happen only in the router after the agent completes
4. `conflict_check` must always appear in the tool list — the agent should learn to call it whenever drug names appear

---

### Pattern 2: Mem0 Memory Architecture — Alongside Agent, Not Inside Tools

**What:** Mem0 sits at the conversation boundary (before agent invocation, after agent response), not inside the ReAct loop. The agent reads memories via a memory-context string injected into the system prompt; it never calls Mem0 as a tool.

**When to use:** Cross-session personalization — user constitution, preferences, past drug reactions.

**Why NOT as a tool:** If memory retrieval is a tool, the agent may choose not to call it. Memory about user constitution must always be present.

**Data flow:**

```
Request arrives
    │
    ▼
1. memory.load_memories(user_id, question)
   → Returns: "用户已知体质: 气虚质, 阳虚质; 上次提到: 对黄连苦寒敏感"
    │
    ▼
2. Inject memory_context into system prompt
    │
    ▼
3. Run ReAct agent (tools available: drug_lookup, conflict_check, symptom_search)
    │
    ▼
4. Stream agent output to client
    │
    ▼
5. memory.save_memories(user_id, question, answer)
   → Extracts: new constitution mentions, drug preferences, important facts
```

**Implementation:**

```python
# app/agent/memory.py
from mem0 import MemoryClient  # or AsyncMemoryClient
from app.core.config import settings

_client = MemoryClient(api_key=settings.MEM0_API_KEY)

def load_user_memories(user_id: str, query: str) -> str:
    """Retrieve relevant memories for this user+query as a context string."""
    memories = _client.search(query=query, user_id=str(user_id), limit=5)
    if not memories:
        return ""
    facts = [m["memory"] for m in memories]
    return "【用户记忆档案】：" + "；".join(facts)

def save_turn_memories(user_id: str, question: str, answer: str) -> None:
    """Save important facts extracted from this conversation turn."""
    messages = [
        {"role": "user", "content": question},
        {"role": "assistant", "content": answer},
    ]
    _client.add(messages=messages, user_id=str(user_id))
```

**Mem0 storage backend choice:**
- Default (Mem0 cloud): Easiest, requires API key; stores in Mem0's managed vector DB
- Self-hosted: Run `mem0` with a local Qdrant instance for full data control
- For MVP: Use Mem0 cloud with `user_id` scoping; migrate to self-hosted if needed

**Confidence:** MEDIUM — Mem0's LangGraph integration pattern is based on Mem0 0.x API conventions. Verify against `mem0ai` PyPI package docs before implementation.

---

### Pattern 3: Hybrid Retrieval — Vector + Graph Merged Results

**What:** Two retrieval backends run in parallel; results are merged by a simple deduplication + interleaving strategy.

**When to use:** All TCM knowledge queries. Vector search handles semantic similarity ("something for cough" → finds 止咳化痰药), graph search handles structured facts and relationships (CONTAINS, TREATS, CONFLICTS_WITH).

**Architecture:**

```
user query: "治疗阳虚的药有哪些"
     │
     ├─────────────────────────────────────────────────────┐
     ▼                                                     ▼
Vector Search                                     Neo4j Graph Search
(embedding similarity)                            (Cypher TREATS lookup)
     │                                                     │
Results: [附子, 肉桂, 干姜 ...]                   Results: [附子→TREATS→阳虚, 鹿茸→TREATS→肾阳虚 ...]
     │                                                     │
     └──────────────────────┬──────────────────────────────┘
                            ▼
                    Hybrid Merger
                    - Deduplicate by drug name
                    - Graph results get higher weight (grounded facts)
                    - Vector results fill semantic gaps
                    - Format as structured text for LLM context
                            │
                            ▼
         "图谱数据：附子 可以治疗 阳虚；...
          语义检索补充：肉桂（相似度0.87）..."
```

**Vector DB choice:** Chroma (local, no infra) for development; Milvus or Qdrant for production scale. Use `langchain-chroma` for integration.

**Embedding choice:** `text-embedding-v3` from DashScope (same vendor as Qwen, unified billing) or `BAAI/bge-large-zh-v1.5` (local, zero cost, high Chinese performance).

**Implementation:**

```python
# app/retrieval/hybrid.py
import asyncio
from app.retrieval.graph_retriever import graph_search
from app.retrieval.vector_retriever import vector_search

async def hybrid_retrieve(query: str, mode: str = "general") -> str:
    graph_task = asyncio.create_task(graph_search(query, mode))
    vector_task = asyncio.create_task(vector_search(query, top_k=5))
    
    graph_results, vector_results = await asyncio.gather(graph_task, vector_task)
    return merge_results(graph_results, vector_results)

def merge_results(graph: list[str], vector: list[str]) -> str:
    # Graph facts always listed first (higher authority)
    seen: set[str] = set()
    merged = []
    for fact in graph + vector:
        key = fact[:20]  # rough dedup by prefix
        if key not in seen:
            seen.add(key)
            merged.append(fact)
    return "\n".join(merged[:20])  # hard cap to prevent context overflow
```

---

### Pattern 4: Multi-Model Abstraction Layer

**What:** A factory function returns a `ChatOpenAI`-compatible client. All providers (Qwen, GLM, DeepSeek) expose OpenAI-compatible endpoints, so only `base_url` and `model` change.

**When to use:** Any LLM call in the system.

**Implementation:**

```python
# app/llm/provider.py
from langchain_openai import ChatOpenAI
from app.core.config import settings

_PROVIDER_CONFIGS: dict[str, dict] = {
    "qwen": {
        "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "api_key": settings.DASHSCOPE_API_KEY,
        "model": settings.QWEN_MODEL,  # e.g. "qwen-plus"
    },
    "glm": {
        "base_url": "https://open.bigmodel.cn/api/paas/v4/",
        "api_key": settings.GLM_API_KEY,
        "model": settings.GLM_MODEL,
    },
    "deepseek": {
        "base_url": "https://api.deepseek.com/v1",
        "api_key": settings.DEEPSEEK_API_KEY,
        "model": settings.DEEPSEEK_MODEL,
    },
}

def get_llm(provider: str | None = None) -> ChatOpenAI:
    name = provider or settings.DEFAULT_LLM_PROVIDER
    cfg = _PROVIDER_CONFIGS[name]
    return ChatOpenAI(
        base_url=cfg["base_url"],
        api_key=cfg["api_key"],
        model=cfg["model"],
        temperature=0,
        streaming=True,
    )
```

**Confidence:** HIGH — all three providers (Qwen, GLM-4, DeepSeek) maintain OpenAI-compatible `/chat/completions` endpoints.

---

### Pattern 5: SQLAlchemy → Tortoise ORM Migration Path

**What:** Replace SQLAlchemy models and session management with Tortoise ORM equivalents. The domain model (columns, relationships) stays the same; only the ORM syntax changes.

**Migration sequence (low risk):**

```
Phase 1: Add Tortoise alongside SQLAlchemy (dual-ORM, read new write new)
Phase 2: Migrate models file-by-file: user.py → history.py → drug.py
Phase 3: Migrate all queries in routers and services
Phase 4: Remove SQLAlchemy, remove db/session.py, remove db/base.py
```

**Tortoise ORM setup:**

```python
# app/db/init.py
from tortoise.contrib.fastapi import register_tortoise

def setup_db(app):
    register_tortoise(
        app,
        db_url=settings.DATABASE_URL,  # "mysql://user:pass@host/db"
        modules={"models": ["app.models.user", "app.models.history", "app.models.drug"]},
        generate_schemas=True,
        add_exception_handlers=True,
    )
```

**Model equivalence example:**

```python
# BEFORE (SQLAlchemy)
class User(Base, TimestampMixin):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True)

# AFTER (Tortoise ORM)
from tortoise import fields
from tortoise.models import Model

class User(Model):
    id = fields.IntField(pk=True)
    username = fields.CharField(max_length=50, unique=True)
    
    class Meta:
        table = "users"
```

**Critical note:** Tortoise ORM requires `aerich` for migrations. Run `aerich init-db` after model definitions. Do NOT rely on `generate_schemas=True` in production — it skips migrations.

**Confidence:** HIGH — Tortoise ORM is well-established for async FastAPI; aerich is the standard migration tool.

---

### Pattern 6: Streaming Agent Response with Tool Call Visibility

**What:** The SSE stream emits three event types: `status` (tool being called), `tool_result` (what the tool returned), and `content` (LLM token delta). The frontend renders tool calls as collapsible "思考过程" panels.

**SSE event protocol:**

```
data: {"type": "tool_call", "tool": "search_drug_by_name", "args": {"drug_name": "人参"}}

data: {"type": "tool_result", "tool": "search_drug_by_name", "result": "人参 可以治疗 气虚..."}

data: {"type": "content", "delta": "根据图谱记录，"}

data: [DONE]
```

**LangGraph streaming approach:**

```python
# In router — astream_events gives granular tool call visibility
async def event_generator():
    async for event in agent.astream_events(
        {"messages": [HumanMessage(content=agent_input)]},
        config={"configurable": {"thread_id": session_id}},
        version="v2",
    ):
        kind = event["event"]
        
        if kind == "on_tool_start":
            yield f"data: {json.dumps({'type': 'tool_call', 'tool': event['name'], 'args': event['data'].get('input', {})})}\n\n"
        
        elif kind == "on_tool_end":
            yield f"data: {json.dumps({'type': 'tool_result', 'tool': event['name'], 'result': str(event['data'].get('output', ''))[:200]})}\n\n"
        
        elif kind == "on_chat_model_stream":
            chunk = event["data"]["chunk"]
            if chunk.content:
                yield f"data: {json.dumps({'type': 'content', 'delta': chunk.content})}\n\n"
    
    yield "data: [DONE]\n\n"
```

**Confidence:** HIGH — `astream_events` with `version="v2"` is the canonical LangGraph pattern for granular streaming as of LangGraph 0.2.x.

---

## Data Flow

### Primary Request Flow: ReAct Agent with Memory

```
POST /api/chat/stream
    │
    ├─ 1. JWT validation → extract user_id
    ├─ 2. Persist user message → MySQL (ChatHistory)
    ├─ 3. Load memories → Mem0.search(user_id, question)
    │     returns: memory_context string
    │
    ├─ 4. Build agent input:
    │     {messages: [system(persona+memory+grounding), human(question)]}
    │
    └─ 5. agent.astream_events(input, config={thread_id: session_id})
              │
              ├─ Reason: "User asking about 气虚, should search drugs"
              │
              ├─ Tool call: search_drug_by_name("气虚")
              │   ├─ Vector search: embedding similarity
              │   └─ Graph search: MATCH (d:Drug)-[:TREATS]->(s:Symptom WHERE s.name CONTAINS '气虚')
              │   → merge results → return context string
              │
              ├─ Reason: "Should check if user mentioned multiple drugs"
              │
              ├─ Tool call: check_drug_conflicts([...])
              │   → Neo4j CONFLICTS_WITH query → return conflict list or "无禁忌"
              │
              └─ Generate: stream tokens → SSE content events
                        │
    ├─ 6. Collect full_answer from stream
    ├─ 7. Update ChatHistory with full_answer → MySQL
    └─ 8. save_memories(user_id, question, full_answer) → Mem0
```

### Memory Data Flow

```
Turn N                           Mem0 Storage
─────                           ────────────
Question: "我气虚，推荐点药"       user_id: 42
Answer: "推荐人参、黄芪..."        memories:
    │                            - "体质: 气虚质"
    └──── save_turn_memories ──> - "偏好: 不喜欢苦味"
                                 - "推荐过: 人参, 黄芪"

Turn N+3 (different session)
────────────────────────────
Question: "最近睡不好"
    │
    └──── load_user_memories ──> returns:
                                 "用户已知体质: 气虚质; 上次推荐: 人参"
                                 (injected into system prompt)
```

### Hybrid Retrieval Data Flow

```
Tool: symptom_search("阳虚头晕")
    │
    ├─ vector_search("阳虚头晕", top_k=5)
    │   → embed query → cosine search → [附子, 肉桂, ...]
    │
    └─ graph_search("阳虚头晕")
        → UNWIND ['阳虚', '头晕'] AS e
          MATCH (n)-[r]-(m) WHERE n.name CONTAINS e
          RETURN labels, names, rel_type LIMIT 50
        → [附子 TREATS 阳虚, 吴茱萸 TREATS 头晕, ...]
    │
    └─ merge:
        graph facts first (authoritative)
        + vector results that add new drugs
        → "图谱记录：附子 可以治疗 阳虚；..."
        → inject into agent observation
```

---

## Component Boundaries

| Boundary | What crosses it | What stays out |
|----------|----------------|----------------|
| Router ↔ Agent | user_id, question, session_id, constitutions | DB session object (agent does not touch DB directly) |
| Agent ↔ Tools | Tool arguments (strings/lists), tool return strings | Agent state object, Mem0 client, user identity |
| Tools ↔ Neo4j | Cypher query parameters (strings/lists), result rows | Tool logic, ORM session |
| Agent ↔ Memory | user_id, query string, answer string | Agent internal messages, LangGraph state |
| Router ↔ DB | Tortoise ORM model instances, session | Agent logic, tool results |
| LLM Provider ↔ Agent | `ChatOpenAI` instance | Provider-specific API calls (abstracted by langchain-openai) |

**Key invariant:** Tools are stateless functions. They call read-only services (Neo4j queries, vector search, Mem0 search). Write operations (history persistence, memory save) happen only in the router, after the agent completes a turn.

---

## Build Order (Phase Dependencies)

```
Phase 1: Foundation (no dependencies)
├── LLM abstraction layer (llm/provider.py)
├── Tortoise ORM model migration (user, history, drug)
└── Configuration consolidation (env vars, settings)

Phase 2: Retrieval (depends on Phase 1 infra)
├── Neo4j service refactor (single connection, async)
├── Vector store setup + embedding pipeline
└── Hybrid retriever (depends on both Neo4j and vector)

Phase 3: Tools (depends on Phase 2 retrieval)
├── drug_lookup tool (uses hybrid retriever)
├── conflict_check tool (uses Neo4j directly)
├── symptom_search tool (uses hybrid retriever)
├── constitution tool (uses MySQL via Tortoise)
└── tool registry

Phase 4: Agent (depends on Phase 3 tools)
├── Mem0 integration (memory.py)
├── ReAct agent graph (graph.py with create_react_agent)
└── System prompt templates

Phase 5: API + Streaming (depends on Phase 4 agent)
├── Chat router refactor (astream_events, SSE protocol)
└── Tool call visibility events

Phase 6: Frontend
├── Pinia store (auth, chat sessions, tool events)
├── Chat UI with tool call panels
└── Graph visualization upgrades
```

**Critical path:** ORM migration (Phase 1) must complete before any router touches the DB. Tool definitions (Phase 3) must stabilize before agent prompt engineering (Phase 4) — changing tool descriptions after agent tuning forces re-testing.

---

## Scaling Considerations

| Scale | Architecture Adjustments |
|-------|--------------------------|
| 0-500 users | Monolith is fine; Chroma local; Mem0 cloud; single uvicorn process |
| 500-5k users | Add gunicorn workers; move Chroma to Qdrant container; Redis for session cache |
| 5k+ users | Separate agent service; async Neo4j driver pool tuning; Celery for memory writes |

### Scaling Priorities

1. **First bottleneck:** Synchronous Neo4j driver in `nodes.py` (currently uses `asyncio.to_thread` wrapper). Replace with `neo4j-async` driver natively.
2. **Second bottleneck:** LLM API rate limits. Add per-user request queuing and retry with exponential backoff.
3. **Third bottleneck:** Mem0 search latency on large user bases. Cache `load_user_memories` result per (user_id, session turn) with 60s TTL.

---

## Anti-Patterns

### Anti-Pattern 1: Hardcoded Neo4j Credentials in Two Places

**What people do:** Current code has Neo4j URI/password in both `nodes.py` and `graph_service.py`.
**Why it's wrong:** Two sources of truth → deployment errors; credentials in code → security risk.
**Do this instead:** Single `settings.NEO4J_URI` / `settings.NEO4J_PASSWORD` from `pydantic-settings`; one shared driver instance in `app/db/neo4j.py`, imported everywhere.

### Anti-Pattern 2: DB Session Passed Into Agent

**What people do:** Pass `AsyncSession` (ORM session) as part of agent state so tools can write to DB.
**Why it's wrong:** Sessions have lifecycle tied to the HTTP request; agent tools running across async boundaries will hit "detached instance" errors. Tools can't be unit tested without a real DB session.
**Do this instead:** Tools are read-only. All writes happen in the router, synchronously, after `agent.astream_events()` finishes.

### Anti-Pattern 3: Memory as a ReAct Tool

**What people do:** Define `mem0_search(query)` as a LangChain tool the agent can optionally call.
**Why it's wrong:** Agent may skip calling it. User constitution must always be present — it's not optional context.
**Do this instead:** Memory is loaded unconditionally before agent invocation, injected into the system prompt as non-optional context. Only "volatile" memory lookups (e.g., "have I recommended drug X before?") could be tools.

### Anti-Pattern 4: One Giant Tool for All TCM Operations

**What people do:** Create a single `tcm_search(query, mode)` tool with a `mode` parameter.
**Why it's wrong:** Mode parameters violate KISS; the agent can't learn when to use each mode; it also can't call multiple modes in parallel.
**Do this instead:** Separate, single-purpose tools: `search_drug_by_name`, `check_drug_conflicts`, `search_drugs_by_symptom`, `get_constitution_profile`. The agent selects based on context.

### Anti-Pattern 5: Blocking LLM Calls in Async Context

**What people do:** Current `call_qwen_stream()` uses `dashscope` SDK synchronously inside `asyncio.to_thread()`.
**Why it's wrong:** Blocks a thread pool worker; doesn't integrate with LangGraph's async streaming.
**Do this instead:** Use `langchain-openai`'s `ChatOpenAI` with `async_stream` natively — it's already used in `nodes.py` via `with_structured_output`. Unify all LLM calls through this one client.

---

## Integration Points

### External Services

| Service | Integration Pattern | Notes |
|---------|---------------------|-------|
| Qwen/GLM/DeepSeek | `langchain-openai` ChatOpenAI with custom `base_url` | All expose OpenAI-compatible endpoints |
| Mem0 (cloud) | `mem0ai` Python client, `MemoryClient` | Scoped by `user_id`; async client available in mem0 >= 0.1 |
| Neo4j | `neo4j` async driver; singleton in `app/db/neo4j.py` | Upgrade from sync driver in current `graph_service.py` |
| Vector DB (Chroma) | `langchain-chroma` with `Chroma.from_documents()` | Swap to Qdrant later: only change `vector_retriever.py` |
| MySQL | Tortoise ORM with `aiomysql` driver | `DATABASE_URL = "mysql://user:pass@host/db"` |

### Internal Boundaries

| Boundary | Communication | Notes |
|----------|---------------|-------|
| Router ↔ Agent | Direct Python function call (`astream_events`) | Not REST; same process |
| Agent ↔ Tools | LangChain tool protocol (JSON schema + invocation) | Tools registered at agent build time |
| Tools ↔ Retrievers | Direct async function call | Retrievers are not tools themselves |
| Router ↔ Mem0 | Direct client call (pre/post agent) | Not inside agent loop |
| Agent ↔ LLM | `ChatOpenAI.astream()` via LangGraph | Provider-agnostic |

---

## Sources

- Existing codebase analysis: `backend/app/agent/`, `backend/app/services/`, `backend/app/routers/chat.py`
- LangGraph `create_react_agent` + `astream_events`: LangGraph 0.2.x documentation (HIGH confidence — stable API)
- Mem0 integration pattern: mem0.ai documentation + mem0ai PyPI 0.x (MEDIUM confidence — verify exact async API)
- Tortoise ORM + aerich: tortoise-orm.readthedocs.io (HIGH confidence — stable, well-documented)
- OpenAI-compatible endpoints: Qwen, GLM-4, DeepSeek official documentation (HIGH confidence)
- Hybrid RAG architecture: LangChain RAG documentation + community patterns (MEDIUM confidence)

---
*Architecture research for: TCM GraphRAG System v2 — ReAct Agent upgrade*
*Researched: 2026-04-01*
