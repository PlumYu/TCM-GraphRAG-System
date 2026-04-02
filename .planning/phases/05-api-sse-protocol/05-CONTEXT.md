---
phase: 05-api-sse-protocol
status: context_gathered
created_at: 2026-04-02T17:00:00Z
discussed_areas:
  - SSE 事件类型设计
  - 冲突警告事件
  - 工具调用进度
  - 错误处理与终端事件
dependencies:
  - Phase 03: tools and hybrid retrieval (ALL_TOOLS, ConflictCheckResponse)
  - Phase 04: ReAct agent (AgentState, build_react_agent_graph)
---

# Phase 5: API + SSE Protocol — Implementation Context

## Objective

Replace current `asyncio.to_thread + invoke` pattern with `astream_events(version="v2")` to emit typed, structured SSE events exposing tool call progress and conflict warnings as first-class events.

## Prior Context Applied

### From Phase 03: Tools + Hybrid Retrieval

- **ALL_TOOLS**: `backend/app/tools/__init__.py` — list of all LangChain @tool decorated functions
- **ConflictCheckResponse**: `backend/app/tools/responses.py` — Pydantic model with `has_conflicts`, `conflicts: list[ConflictInfo]`, `checked_drugs`
- **ConflictInfo**: `drugs: tuple[str, str]`, `severity: "CRITICAL"|"WARNING"|"INFO"`, `reason: str`

### From Phase 04: ReAct Agent + Memory

- **AgentState**: `backend/app/agent/state.py` — `messages`, `iterations`, `max_iterations`, `tool_call_history`, `conflicts_checked`, `is_chat`, `entities`
- **build_react_agent_graph()**: `backend/app/agent/graph.py` — returns compiled StateGraph with nodes: triage, agent, tools, conflict_guard, update_state
- **should_continue()**: routing function handles max_steps and duplicate detection
- **conflict_guard_node**: forces `check_drug_conflicts` tool call when drug names present and `conflicts_checked=False`

## Decisions

### D-01: SSE Event Types (Semantic Enum)

**Decision**: Use semantic event types, not astream_events native names.

**Reason**: Decouples frontend from LangGraph internals. If framework changes, frontend code unchanged.

**Definition** (`backend/app/api/sse_events.py`):

```python
class SSEEventType(str, Enum):
    AGENT_START = "agent_start"
    TOOL_CALL = "tool_call"
    TOOL_RESULT = "tool_result"
    CONTENT = "content"
    CONFLICT_WARNING = "conflict_warning"
    DONE = "done"
    ERROR = "error"
```

**Payload structure**: `{"type": "<event_type>", "data": {...}}`

| Event | Data Schema |
|-------|-------------|
| `agent_start` | `{"session_id": str}` |
| `tool_call` | `{"name": str, "args": dict, "id": str}` |
| `tool_result` | `{"name": str, "result": dict, "id": str}` |
| `content` | `{"text": str}` |
| `conflict_warning` | `{"severity": "CRITICAL"|"WARNING"|"INFO", "pairs": list[str], "reasons": list[str]}` |
| `done` | `{"session_id": str, "max_steps_reached": bool}` |
| `error` | `{"message": str, "code": str}` |

**How to apply**: Create SSEEventType enum and `sse_event()` helper function in Phase 5 Plan 01.

---

### D-02: astream_events → SSE Event Mapping

**Decision**: Map astream_events(v2) native events to semantic SSE events.

**Mapping table**:

| astream_events | SSE Event | Condition |
|----------------|-----------|-----------|
| `on_chain_start` (name="agent") | `agent_start` | Filter by name |
| `on_tool_start` | `tool_call` | All tools |
| `on_tool_end` | `tool_result` | All tools; if `name="check_drug_conflicts"` and `has_conflicts=True`, emit `conflict_warning` **after** `tool_result` |
| `on_llm_stream` | `content` | Only token events from agent node |
| stream end (no error) | `done` | Final terminal event |
| exception during stream | `error` | Terminal event with code |

**How to apply**: Implement mapping logic in `event_generator()` function in chat router.

---

### D-03: Conflict Warning Injection

**Decision**: Emit `conflict_warning` event when `on_tool_end` for `check_drug_conflicts` returns conflicts.

**Mechanism**:
1. Listen for `on_tool_end` event with `event["name"] == "check_drug_conflicts"`
2. Parse `event["data"]["output"]` as `ConflictCheckResponse`
3. If `output.has_conflicts == True`, emit `conflict_warning` with `severity`, `pairs`, `reasons` extracted from `output.conflicts`

**No AgentState extension needed** because tool output already contains structured conflict data.

**How to apply**: Add conflict check logic in event mapping function.

---

### D-04: Terminal Event Guarantee (APIL-01)

**Decision**: Every SSE stream ends with `done` or `error`, never silent closure.

**Implementation pattern**:

```python
async def event_generator():
    session_id = generate_session_id()
    yield sse_event("agent_start", {"session_id": session_id})

    try:
        async for event in graph.astream_events(state, version="v2"):
            mapped = map_event(event)
            if mapped:
                yield mapped
                # Special: conflict warning after tool_result
                if needs_conflict_warning(event):
                    yield build_conflict_warning(event)
    except Exception as e:
        yield sse_event("error", {"message": str(e), "code": error_code(e)})
    else:
        yield sse_event("done", {"session_id": session_id, "max_steps_reached": state.get("iterations") >= state.get("max_iterations")})
```

**Error codes**:
- `LLM_FAILED` — LLM API call error
- `TOOL_FAILED` — Tool execution error
- `DATABASE_ERROR` — Neo4j/MySQL connection error
- `INTERNAL_ERROR` — Catch-all for unexpected exceptions

**How to apply**: Wrap astream_events loop in try/except/else block in chat router.

---

### D-05: Swagger UI Documentation (APIL-04)

**Decision**: Document SSE event types in FastAPI Swagger UI.

**Approach**: Create a `/api/chat/events` endpoint that returns event type schema as JSON, linked in `/docs` via response model documentation.

**How to apply**: Add SSE event schema to OpenAPI models in Plan 02.

---

## Implementation Sequence

### Wave 1: Core SSE Infrastructure

**Plan 01: SSE Event Types + Helpers**
- Create `backend/app/api/sse_events.py`:
  - `SSEEventType` enum
  - `sse_event(type, data)` helper
  - `error_code(exception)` helper
- Create `backend/app/api/sse_models.py`:
  - Pydantic models for each event payload (for Swagger documentation)

**Plan 02: Event Mapping Logic**
- Create `backend/app/api/event_mapper.py`:
  - `map_astream_event(event: dict) -> str | None` — returns SSE JSON string or None
  - `build_conflict_warning(tool_output: dict) -> str` — extracts conflict data and formats warning event
- Unit tests for event mapping

### Wave 2: Router Integration

**Plan 03: Chat Router Refactor**
- Modify `backend/app/routers/chat.py`:
  - Replace `asyncio.to_thread(tcm_agent.invoke)` with `graph.astream_events(version="v2")`
  - Implement `event_generator()` with terminal event guarantee
  - Inject memory context via MemoryService before stream start
- Integration test verifying event stream structure

---

## Requirements Coverage

| Requirement | Decision | Plan |
|-------------|----------|------|
| APIL-01 | D-04: Terminal event guarantee | Plan 03 |
| APIL-02 | D-02: Tool call/result events via on_tool_start/on_tool_end | Plan 02, 03 |
| APIL-03 | D-03: Conflict warning as structured SSE event | Plan 02, 03 |
| APIL-04 | D-05: Swagger UI documentation + astream_events v2 | Plan 02, 03 |

---

## Risk Mitigation

**R-01: astream_events API Stability**

LangGraph astream_events(v2) API may change in future versions.

Mitigation: Semantic event types (D-01) decouple frontend from internal event names. If LangGraph changes, only mapping logic needs update.

**R-02: Tool Output Parsing**

Tool outputs are ToolMessage objects with JSON string content. Parsing may fail if format differs.

Mitigation: Tools return Pydantic models (Phase 03), LangChain serializes to JSON. Use `json.loads()` with fallback to raw string on parse error.

---

## Files to Create/Modify

### New Files

- `backend/app/api/__init__.py` (if not exists)
- `backend/app/api/sse_events.py` — SSEEventType enum and helpers
- `backend/app/api/sse_models.py` — Pydantic models for event payloads
- `backend/app/api/event_mapper.py` — astream_events → SSE mapping logic
- `backend/tests/test_event_mapper.py` — unit tests for mapping

### Modified Files

- `backend/app/routers/chat.py` — replace invoke with astream_events, add event_generator
- `backend/app/routers/__init__.py` — include new API module if needed

---

## Verification Checklist

Before Phase 5 completion, verify:

- [ ] SSE stream always ends with `done` or `error` (APIL-01)
- [ ] Tool invocation produces `tool_call` + `tool_result` events (APIL-02)
- [ ] Conflict warning arrives as `conflict_warning` event, not embedded in content (APIL-03)
- [ ] `/api/chat/stream` uses `astream_events(version="v2")` (APIL-04)
- [ ] Swagger UI documents event types (APIL-04)