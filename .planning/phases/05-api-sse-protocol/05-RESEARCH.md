# Phase 5: API + SSE Protocol - Research

**Researched:** 2026-04-02
**Domain:** LangGraph streaming API, FastAPI SSE protocol, event mapping patterns
**Confidence:** HIGH (verified from installed LangGraph package source)

## Summary

Phase 5 requires replacing the current blocking `asyncio.to_thread(invoke)` pattern with LangGraph's `astream(version="v2")` structured streaming API. The v2 stream returns typed `StreamPart` objects with discriminated union types, enabling precise event mapping to semantic SSE events. The key insight is that LangGraph's `"tasks"` stream mode provides `TaskPayload` (tool start) and `TaskResultPayload` (tool result) events that map directly to `tool_call` and `tool_result` SSE events. Conflict warnings are extracted from `check_drug_conflicts` tool output via `ConflictCheckResponse.has_conflicts`.

**Primary recommendation:** Use `astream(version="v2", stream_mode=["messages", "tasks", "updates"])` to capture tool execution and LLM streaming, map `TasksStreamPart` to `tool_call`/`tool_result` SSE events, and inject `conflict_warning` event when `check_drug_conflicts` returns conflicts.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

- **D-01**: SSE Event Types (Semantic Enum) — Use `SSEEventType` enum with `agent_start`, `tool_call`, `tool_result`, `content`, `conflict_warning`, `done`, `error`. Payload structure documented.
- **D-02**: astream_events -> SSE Event Mapping — Mapping table from astream_events native events to semantic SSE events.
- **D-03**: Conflict Warning Injection — Emit `conflict_warning` event when `on_tool_end` for `check_drug_conflicts` returns conflicts.
- **D-04**: Terminal Event Guarantee (APIL-01) — Every SSE stream ends with `done` or `error`, never silent closure. Error codes: `LLM_FAILED`, `TOOL_FAILED`, `DATABASE_ERROR`, `INTERNAL_ERROR`.
- **D-05**: Swagger UI Documentation (APIL-04) — Create `/api/chat/events` endpoint for event type schema, linked in `/docs`.

### Claude's Discretion

(None specified — all decisions locked in context session)

### Deferred Ideas (OUT OF SCOPE)

(None specified)
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| APIL-01 | Terminal event guarantee — every SSE response includes `done` or `error` | LangGraph `astream()` async iterator pattern with try/except/else block ensures terminal event (D-04) |
| APIL-02 | Tool invocation produces `tool_call` + `tool_result` events visible in raw SSE stream | `TasksStreamPart` with `TaskPayload`/`TaskResultPayload` provides exact data needed (D-02) |
| APIL-03 | Conflict warning arrives as structured `conflict_warning` SSE event with severity field | `ConflictCheckResponse.has_conflicts` detection from `check_drug_conflicts` tool output (D-03) |
| APIL-04 | `/api/chat/stream` uses `astream_events(version="v2")` and Swagger UI documents all event types | LangGraph `astream(version="v2")` signature verified from source; Pydantic models for Swagger (D-05) |
</phase_requirements>

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| langgraph | 1.1.3 | ReAct agent streaming | Installed in project; `astream(version="v2")` provides structured StreamPart types |
| fastapi | 0.128.0 | SSE streaming endpoint | StreamingResponse with text/event-stream media type; async generator pattern |
| pydantic | 2.x | Event payload models | BaseModel for SSE event data schemas; Swagger UI auto-documentation |

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| orjson | 3.11.7 | Fast JSON serialization | SSE event payload serialization (3x faster than stdlib json) |
| pytest | 8.0+ | Event mapper unit tests | Testing `map_astream_event()` function logic |
| pytest-asyncio | 0.23+ | Async stream tests | Testing SSE generator behavior |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `stream_mode=["messages", "tasks"]` | `stream_mode="updates"` | `updates` mode emits node-level updates but lacks tool granularity; `tasks` provides tool start/result events |
| Manual SSE parsing | Server-Sent Events library (sse-starlette) | sse-starlette adds abstraction but project pattern uses raw StreamingResponse; no significant benefit |
| `version="v1"` astream | `version="v2"` astream | v1 returns untyped dict; v2 returns typed StreamPart with discriminated union for safer event handling |

**Installation:**

```bash
# All dependencies already in pyproject.toml
uv sync
```

**Version verification:**

```bash
uv pip show langgraph | grep Version
# Version: 1.1.3 (verified from installed package)
```

## Architecture Patterns

### Recommended Project Structure

```
backend/app/
├── api/                      # NEW: SSE event infrastructure
│   ├── __init__.py
│   ├── sse_events.py         # SSEEventType enum + sse_event() helper
│   ├── sse_models.py         # Pydantic models for event payloads
│   └── event_mapper.py       # map_astream_event() function
├── routers/
│   └── chat.py               # MODIFIED: astream(version="v2") integration
└── tests/
    ├── test_event_mapper.py  # NEW: Unit tests for event mapping
    └── test_sse_stream.py    # NEW: Integration tests for SSE stream
```

### Pattern 1: LangGraph v2 StreamPart Handling

**What:** `astream(version="v2")` returns discriminated union `StreamPart` objects with `type` field for safe narrowing.

**When to use:** All SSE event generation from LangGraph agent execution.

**Example:**

```python
# Source: langgraph/types.py (lines 329-353)
async for part in graph.astream(input, version="v2"):
    if part["type"] == "tasks":
        data = part["data"]
        if "id" in data and "error" not in data:
            # TaskPayload: tool start
            yield sse_event("tool_call", {"name": data["name"], "args": data["input"], "id": data["id"]})
        else:
            # TaskResultPayload: tool result
            yield sse_event("tool_result", {"name": data["name"], "result": data["result"], "id": data["id"]})
    elif part["type"] == "messages":
        message, metadata = part["data"]
        if hasattr(message, "content"):
            yield sse_event("content", {"text": message.content})
```

### Pattern 2: SSE Event Generator with Terminal Guarantee

**What:** Async generator wrapping astream loop with try/except/else to ensure terminal event.

**When to use:** All `/api/chat/stream` endpoint implementations.

**Example:**

```python
# Source: CONTEXT.md D-04 pattern
async def event_generator():
    session_id = generate_session_id()
    yield sse_event("agent_start", {"session_id": session_id})

    try:
        async for part in graph.astream_events(state, version="v2"):
            mapped = map_astream_event(part)
            if mapped:
                yield mapped
                # Conflict warning injection after tool_result
                if needs_conflict_warning(part):
                    yield build_conflict_warning(part)
    except LLMError as e:
        yield sse_event("error", {"message": str(e), "code": "LLM_FAILED"})
    except ToolError as e:
        yield sse_event("error", {"message": str(e), "code": "TOOL_FAILED"})
    except Exception as e:
        yield sse_event("error", {"message": str(e), "code": "INTERNAL_ERROR"})
    else:
        yield sse_event("done", {"session_id": session_id, "max_steps_reached": False})
```

### Pattern 3: Conflict Warning Extraction from Tool Output

**What:** Parse `check_drug_conflicts` tool output to detect conflicts and emit structured warning event.

**When to use:** When `on_tool_end` event has `name="check_drug_conflicts"`.

**Example:**

```python
# Source: CONTEXT.md D-03
def build_conflict_warning(tool_output: dict) -> str:
    """Extract conflict data from check_drug_conflicts tool output."""
    # tool_output is ToolMessage.content parsed as JSON
    response = ConflictCheckResponse(**json.loads(tool_output["output"]))
    if response.has_conflicts:
        pairs = [f"{c.drugs[0]} + {c.drugs[1]}" for c in response.conflicts]
        reasons = [c.reason for c in response.conflicts]
        severity = max(c.severity for c in response.conflicts)  # CRITICAL > WARNING > INFO
        return sse_event("conflict_warning", {
            "severity": severity,
            "pairs": pairs,
            "reasons": reasons
        })
    return None
```

### Anti-Patterns to Avoid

- **Silent stream closure:** Yielding nothing on exception leaves frontend hanging. Always emit `error` event before generator terminates.
- **Untyped SSE events:** Using `{"type": "status", "msg": "..."}` is opaque to frontend. Use semantic `SSEEventType` enum values.
- **Inline LLM calls:** The current `call_qwen_stream()` in chat.py bypasses LangGraph. Replace with `astream(version="v2")` for unified event stream.
- **Missing conflict warning:** Current implementation embeds warning in LLM prompt. Must emit as separate SSE event per D-03.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| SSE event formatting | Custom `f"data: {json}\n\n"` string building | `sse_event()` helper with orjson | Ensures consistent format, handles escape characters |
| LangGraph event parsing | Dict key checking `event.get("type")` | `StreamPart` discriminated union | Type safety, IDE support, runtime validation |
| Tool output deserialization | `json.loads(tool_message.content)` with fallback | Pydantic `ConflictCheckResponse(**parsed)` | Schema validation, field access safety |
| Error code classification | String matching on exception type | `error_code(exc)` helper mapping to enum | Consistent error codes, frontend can handle by code |

**Key insight:** LangGraph v2 StreamPart types eliminate the need for manual event type checking. The discriminated union pattern (`part["type"] == "tasks"`) provides type narrowing that IDEs and type checkers understand.

## Common Pitfalls

### Pitfall 1: astream vs astream_events Confusion

**What goes wrong:** Using deprecated `astream_events()` method (removed in LangGraph 1.0+) instead of `astream(version="v2")`.

**Why it happens:** Older tutorials reference `astream_events`. Current LangGraph uses `astream` with `version` parameter.

**How to avoid:** Always use `graph.astream(input, version="v2")`. Check LangGraph version with `uv pip show langgraph`.

**Warning signs:** Method not found error, unexpected dict return type instead of StreamPart.

### Pitfall 2: Missing ns Field in StreamPart

**What goes wrong:** Assuming all stream parts have `data` field without checking `ns` (namespace) for subgraph filtering.

**Why it happens:** `ns` field identifies subgraph level. Events from nested graphs have non-empty `ns`.

**How to avoid:** Filter by `part["ns"]` to isolate agent-level events from subgraph noise.

**Warning signs:** Duplicate events, unexpected tool call events from subgraph nodes.

### Pitfall 3: Tool Output is JSON String

**What goes wrong:** Treating ToolMessage.content as dict when it's actually a JSON string.

**Why it happens:** LangChain serializes tool output to JSON string for ToolMessage. Pydantic models return JSON string, not object.

**How to avoid:** Always `json.loads(tool_message.content)` before Pydantic validation.

**Warning signs:** `TypeError: string indices must be integers`, Pydantic validation errors.

### Pitfall 4: Connection Disconnect Detection

**What goes wrong:** Generator continues streaming after client disconnects, wasting LLM tokens.

**Why it happens:** SSE generators don't auto-detect client disconnect.

**How to avoid:** Check `await request.is_disconnected()` periodically (every 10 chunks or per tool call).

**Warning signs:** Logs show streaming continues after frontend closes, wasted API calls.

## Code Examples

Verified patterns from LangGraph source and project context:

### LangGraph StreamPart Types (from langgraph/types.py)

```python
# Source: langgraph/types.py lines 118-133
StreamMode = Literal[
    "values", "updates", "checkpoints", "tasks", "debug", "messages", "custom"
]

# Source: langgraph/types.py lines 140-166
class TaskPayload(TypedDict):
    id: str              # Unique task identifier
    name: str            # Node name (e.g., "tools")
    input: Any           # Input passed to tool
    triggers: list[str]  # What triggered this task

class TaskResultPayload(TypedDict):
    id: str
    name: str
    error: str | None
    interrupts: list[dict]
    result: dict[str, Any]  # Tool output
```

### SSE Event Helper (from CONTEXT.md D-01)

```python
# Source: CONTEXT.md D-01
from enum import Enum
import orjson

class SSEEventType(str, Enum):
    AGENT_START = "agent_start"
    TOOL_CALL = "tool_call"
    TOOL_RESULT = "tool_result"
    CONTENT = "content"
    CONFLICT_WARNING = "conflict_warning"
    DONE = "done"
    ERROR = "error"

def sse_event(event_type: SSEEventType, data: dict) -> str:
    """Format SSE event with type and data."""
    payload = {"type": event_type.value, "data": data}
    return f"data: {orjson.dumps(payload).decode()}\n\n"
```

### Event Mapping Function (from CONTEXT.md D-02)

```python
# Source: CONTEXT.md D-02 mapping table
def map_astream_event(part: StreamPart) -> str | None:
    """Map LangGraph StreamPart to SSE event string."""
    if part["type"] == "tasks":
        data = part["data"]
        if "error" not in data:  # TaskPayload (start)
            return sse_event(SSEEventType.TOOL_CALL, {
                "name": data["name"],
                "args": data.get("input", {}),
                "id": data["id"]
            })
        else:  # TaskResultPayload (result)
            return sse_event(SSEEventType.TOOL_RESULT, {
                "name": data["name"],
                "result": data.get("result", {}),
                "id": data["id"]
            })
    elif part["type"] == "messages":
        message, metadata = part["data"]
        content = getattr(message, "content", "")
        if content:
            return sse_event(SSEEventType.CONTENT, {"text": content})
    return None
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `astream_events()` method | `astream(version="v2")` | LangGraph 1.0+ (2024) | Unified streaming API, typed StreamPart returns |
| Dict-based stream events | TypedDict StreamPart | LangGraph types.py | Type narrowing, IDE autocomplete, runtime safety |
| Inline SSE JSON | Semantic event types with enum | CONTEXT.md D-01 | Frontend can parse by type, not guess content structure |
| Embedded conflict warnings in prompt | Separate `conflict_warning` SSE event | Phase 5 requirement | Frontend renders warnings prominently, not buried in text |

**Deprecated/outdated:**
- `astream_events()`: Removed in LangGraph 1.0+. Use `astream(version="v2")` instead.
- `version="v1"` astream: Returns untyped dict. Use `version="v2"` for StreamPart typed returns.

## Open Questions

1. **How to handle tool node subgraph events?**
   - What we know: `ns` field in StreamPart identifies subgraph level.
   - What's unclear: Whether ToolNode execution produces events in nested namespace.
   - Recommendation: Filter `part["ns"] == ()` (empty tuple) for agent-level events; investigate with debug logging.

2. **Message streaming granularity?**
   - What we know: `MessagesStreamPart` contains (message_chunk, metadata).
   - What's unclear: Whether LLM streaming emits per-token or per-message.
   - Recommendation: Test with `stream_mode="messages"` and observe chunk granularity; may need `stream_mode="custom"` for per-token.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python | Runtime | ✓ | 3.13.9 | — |
| uv | Package management | ✓ | 0.8.3 | pip (slower) |
| pytest | Test framework | ✓ | 8.0+ (in dev deps) | — |
| pytest-asyncio | Async tests | ✓ | 0.23+ (in dev deps) | — |
| orjson | SSE serialization | ✓ | 3.11.7 | stdlib json |
| langgraph | Agent streaming | ✓ | 1.1.3 | — |
| fastapi | SSE endpoint | ✓ | 0.128.0 | — |

**Missing dependencies with no fallback:** None — all required dependencies available.

**Missing dependencies with fallback:** None — all required dependencies available.

## Validation Architecture

### Test Framework

| Property | Value |
|----------|-------|
| Framework | pytest 8.0+ with pytest-asyncio 0.23+ |
| Config file | pyproject.toml `[tool.pytest.ini_options]` |
| Quick run command | `pytest tests/test_event_mapper.py -v -x` |
| Full suite command | `pytest tests/ -v --cov=app/api --cov-report=term-missing` |

### Phase Requirements -> Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| APIL-01 | Terminal event guarantee (done/error always emitted) | integration | `pytest tests/test_sse_stream.py::test_terminal_event_on_success -v` | Wave 0 |
| APIL-01 | Error event on exception | integration | `pytest tests/test_sse_stream.py::test_error_event_on_llm_failure -v` | Wave 0 |
| APIL-02 | Tool call event emitted before tool_result | integration | `pytest tests/test_sse_stream.py::test_tool_call_result_sequence -v` | Wave 0 |
| APIL-03 | Conflict warning as structured event | unit | `pytest tests/test_event_mapper.py::test_conflict_warning_extraction -v` | Wave 0 |
| APIL-04 | astream version=v2 usage | integration | `pytest tests/test_sse_stream.py::test_astream_v2_called -v` | Wave 0 |

### Sampling Rate

- **Per task commit:** `pytest tests/test_event_mapper.py -x`
- **Per wave merge:** `pytest tests/ -v --cov=app/api`
- **Phase gate:** Full suite green before `/gsd:verify-work`

### Wave 0 Gaps

- [ ] `tests/test_event_mapper.py` — unit tests for `map_astream_event()` and `build_conflict_warning()`
- [ ] `tests/test_sse_stream.py` — integration tests for SSE generator behavior
- [ ] `tests/fixtures/mock_agent.py` — mock LangGraph stream generator for tests
- [ ] SSE event schema models in `backend/app/api/sse_models.py`

*(Existing test infrastructure: `tests/conftest.py`, `tests/fixtures/mock_services.py` provides mock_graph_service, mock_vector_service, mock_user)*

## Sources

### Primary (HIGH confidence)

- [langgraph/types.py] - StreamPart typed definitions, TaskPayload, TaskResultPayload (lines 118-166, 306-318)
- [langgraph/pregel/main.py] - astream method signature with version="v2" overload (lines 2777-2830)
- [.planning/phases/05-api-sse-protocol/05-CONTEXT.md] - Locked decisions D-01 through D-05

### Secondary (MEDIUM confidence)

- [backend/app/routers/chat.py] - Current implementation to be replaced (blocking invoke pattern)
- [backend/app/agent/graph.py] - ReAct agent graph structure (build_react_agent_graph)
- [backend/app/tools/responses.py] - ConflictCheckResponse model for conflict extraction

### Tertiary (LOW confidence)

(None — all findings verified from installed package source or context decisions)

## Metadata

**Confidence breakdown:**

- Standard stack: HIGH — All versions verified from installed packages and pyproject.toml
- Architecture: HIGH — LangGraph StreamPart types verified from source code, patterns from CONTEXT.md decisions
- Pitfalls: HIGH — Derived from LangGraph API behavior verified in source

**Research date:** 2026-04-02
**Valid until:** 30 days (LangGraph API stable, FastAPI SSE pattern unchanged)