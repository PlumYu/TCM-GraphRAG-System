# Phase 8: 测试补充 - Research

**Researched:** 2026-04-08
**Domain:** pytest backend testing (unit + integration), LangGraph agent testing, FastAPI endpoint testing
**Confidence:** HIGH

## Summary

Phase 8 is a pure test-writing phase targeting three specific gaps: ReAct Agent integration tests with SSE event sequence validation (TEST-01), constitution scoring logic unit tests after extracting a pure function (TEST-02), and session endpoint tests with permission isolation (TEST-03). No new features or refactoring beyond the constitution function extraction required by D-05.

The codebase has a mature test infrastructure: `conftest.py` with `sys.modules` mock blocking CUDA imports, `autouse` service registry mock, established `MockMessage` class, and `@pytest.mark.unit`/`@pytest.mark.integration` markers. All three test targets have clear, well-documented source code, making this a straightforward test-writing phase.

**Primary recommendation:** Follow the existing test patterns exactly (MockMessage, patch context managers, AgentState TypedDict construction). The only code change outside tests is extracting the constitution scoring logic from `routers/user.py` lines 33-98 into `services/constitution.py` as a pure function, then unit testing that function directly.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** Extend existing `test_react_integration.py` for SSE event flow tests, no new file.
- **D-02:** Mock granularity is graph-level integration -- mock LLM + mock tools, let LangGraph graph compile and execute, test routing logic.
- **D-03:** conflict guard test covers trigger path only: LLM answer contains drug names + `conflicts_checked=False` -> verify route to conflict_guard -> inject `check_drug_conflicts` tool call. Skip path already covered.
- **D-04:** SSE event sequence validation: verify complete flow produces `agent_start -> tool_call -> tool_result -> content -> done`.
- **D-05:** Extract constitution scoring from `routers/user.py:28-98` into a pure function (e.g. `services/constitution.py::calculate_constitution`), then unit test the pure function. Router only handles param validation and DB save.
- **D-06:** Full boundary coverage: pro mode (60q) 9 types x 3 intervals (confirmed>=40 / tendency 30-39 / none <30), pinghe special logic, simple mode (9q) threshold >=3 / pinghe >=4 / unclear, empty answers -> 400.
- **D-07:** Pure mock ORM -- mock Tortoise ORM `filter/count/delete/save`, no real DB.
- **D-08:** Dual-user permission isolation -- user_A cannot access/delete/rename user_B sessions (404).
- **D-09:** Cover three endpoints: `GET /chat/sessions`, `PATCH /chat/sessions/{id}`, `DELETE /chat/sessions/{id}`.
- **D-10:** Rename endpoint validates title truncation (>50 chars truncated, >15 chars adds "...").

### Claude's Discretion
- SSE event sequence mock orchestration approach (how to combine LangGraph astream events)
- Constitution pure function signature and return type design
- ORM mock fixture implementation details
- Specific test score values (as long as boundaries are covered)

### Deferred Ideas (OUT OF SCOPE)
None.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| TEST-01 | ReAct Agent complete integration test (mock tool calls + conflict guard trigger + SSE event sequence validation) | Existing `test_react_integration.py` has 8 tests with established patterns (MockMessage, AgentState construction, patch LLM). `event_mapper.py` and `sse_events.py` provide SSE formatting functions testable in isolation. Graph compiles via `build_react_agent_graph()`. |
| TEST-02 | Constitution scoring unit test (60q pro mode + 9q simple mode, all 9 constitution types) | Scoring logic is in `routers/user.py:33-98`, a self-contained ~65 lines. Pure function extraction is mechanical. The algorithm uses a conversion formula `[(raw - n) / (n * 4)] * 100` with clear thresholds. All 9 type IDs and simple mode mappings are explicitly defined. |
| TEST-03 | Session endpoint tests (list/rename/delete + user permission isolation) | Three endpoint functions in `chat.py:310-453` use Tortoise ORM queries (`filter`, `count`, `delete`, `first`, `annotate`, `group_by`). All check `user_id=current_user.id` for isolation. Rename has explicit truncation logic at line 405 and display logic at line 418. |
</phase_requirements>

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| pytest | >= 8.0 | Test framework | Already configured in pyproject.toml |
| pytest-asyncio | >= 0.23 | Async test support | Already configured, asyncio_mode="auto" |
| unittest.mock | stdlib | Mocking (MagicMock, AsyncMock, patch) | Project convention, no third-party mock library |

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| pytest-cov | >= 5.0 | Coverage reporting | Verification after all tests written |
| langchain-core | (transitive) | AIMessage for conflict_guard test | When constructing messages with tool_calls |

No new dependencies needed. All testing tools are already installed.

## Architecture Patterns

### Test File Organization (existing convention)

```
backend/tests/
├── conftest.py                    # sys.modules mock + autouse service registry
├── fixtures/
│   ├── mock_services.py           # Service mock fixtures
│   └── mock_agent.py              # Agent event mock data
├── test_react_integration.py      # TEST-01 extends this file
├── test_constitution.py           # TEST-02 new file
└── test_session_endpoints.py      # TEST-03 new file
```

### New Source File

```
backend/app/services/
└── constitution.py                # D-05: pure function extracted from router
```

### Pattern 1: Graph-Level Integration Test (TEST-01)

**What:** Mock LLM and tool functions, let LangGraph compile and run the real graph, verify routing and event flow.

**When to use:** Testing that the graph correctly routes between nodes (triage -> agent -> tools -> update_state -> agent -> conflict_guard -> tools -> ...).

**Key insight:** The graph is compiled via `build_react_agent_graph()`. The `agent_node` function calls `get_service("llm_service").get_llm()` which is already mocked by the autouse `mock_service_registry` fixture in conftest.py. The `triage_node` also calls `get_service("llm_service")`. Both need mock LLM returns configured per test scenario.

**Mock chain for SSE event flow test:**
1. `triage_node` needs `get_service("llm_service").get_llm().with_structured_output().ainvoke()` to return a `TriageDecision(is_chat=False, needs_clarification=False, clarify_msg="")`
2. `agent_node` needs `get_service("llm_service").get_llm().bind_tools().ainvoke()` to return an AIMessage with tool_calls
3. Tool execution via `ToolNode` -- the actual tool functions call `get_service("graph_service")` etc., which are already mocked
4. After tools, `update_state_after_tools` records history
5. Second agent_node call returns AIMessage with content (no more tool_calls) containing drug names
6. `should_continue` routes to `conflict_guard` because `conflicts_checked=False` and drug names present
7. `conflict_guard_node` injects `check_drug_conflicts` tool call
8. Tool executes, `update_state_after_tools` marks `conflicts_checked=True`
9. Third agent_node call returns final AIMessage with content (no tool_calls)
10. `should_continue` returns "end"

**Alternative simpler approach (recommended):** Instead of running the full compiled graph (which requires complex multi-step mock orchestration), test the SSE event flow by:
- Testing `map_astream_event()` and `build_conflict_warning()` with mock StreamPart dicts (already done partially in `test_sse_stream.py`)
- Testing the conflict_guard trigger path with `conflict_guard_node()` directly + `should_continue()` routing verification
- Testing event sequence ordering via a mock event generator that simulates the full astream output

### Pattern 2: Pure Function Unit Test (TEST-02)

**What:** Extract scoring logic into a pure function with no DB/network dependencies, test exhaustively.

**Function signature (recommended):**
```python
# backend/app/services/constitution.py
from dataclasses import dataclass

@dataclass(frozen=True)
class ConstitutionResult:
    constitutions: list[str]
    scores: dict[str, float] | None  # Only for pro mode

def calculate_constitution(mode: str, answers: dict[str, int]) -> ConstitutionResult:
    """Calculate constitution types from test answers.
    
    Args:
        mode: "pro" (60 questions) or "simple" (9 questions)
        answers: Question ID (str) -> score (int) mapping
    
    Returns:
        ConstitutionResult with determined constitution types
    
    Raises:
        ValueError: If answers is empty
    """
```

**Boundary values for pro mode (conversion formula):**
- Formula: `score = (raw_sum - n) / (n * 4) * 100`
- For a type with n=8 questions (e.g. qi_xu):
  - All answer 1 (default): raw=8, score=0 -> no constitution
  - Score=30 boundary: `30 = (raw-8)/(8*4)*100` -> raw=17.6 -> need raw=18 to hit "tendency"
  - Score=40 boundary: `40 = (raw-8)/(8*4)*100` -> raw=20.8 -> need raw=21 to hit "confirmed"
  - Score=60 (pinghe threshold): for n=3 (pinghe has 3 questions), `60 = (raw-3)/(3*4)*100` -> raw=10.2 -> need raw=11 or answers like {58:4, 59:4, 60:4}=12

### Pattern 3: Mock ORM Endpoint Test (TEST-03)

**What:** Test FastAPI endpoint functions directly (not via TestClient), mock Tortoise ORM query methods.

**Key pattern: Mock the ORM query chain.**

Tortoise ORM uses a chained query API: `ChatHistory.filter(...).order_by(...).first()`. To mock this:

```python
from unittest.mock import AsyncMock, MagicMock, patch

@pytest.fixture
def mock_chat_history():
    with patch("app.routers.chat.ChatHistory") as mock_cls:
        # For filter().order_by().first()
        mock_query = MagicMock()
        mock_cls.filter.return_value = mock_query
        mock_query.order_by.return_value = mock_query
        mock_query.first = AsyncMock(return_value=some_mock_msg)
        mock_query.count = AsyncMock(return_value=1)
        mock_query.delete = AsyncMock(return_value=5)
        # For filter().annotate().group_by().order_by().values()
        mock_query.annotate.return_value = mock_query
        mock_query.group_by.return_value = mock_query
        mock_query.values = AsyncMock(return_value=[...])
        mock_query.limit.return_value = mock_query
        mock_query.all = AsyncMock(return_value=[...])
        yield mock_cls
```

**Key pattern: Mock `get_current_user` dependency for dual-user tests.**

The endpoint functions take `current_user: User = Depends(get_current_user)`. When testing the function directly (not via TestClient), pass a mock user object:

```python
user_a = MagicMock(id=1, username="user_a")
user_b = MagicMock(id=2, username="user_b")

# Call endpoint directly
result = await delete_session("session_1", current_user=user_a)
```

### Anti-Patterns to Avoid

- **DO NOT use httpx.AsyncClient or TestClient:** The project convention is to test endpoint functions directly or test via mock imports. TestClient would require full app setup with Tortoise ORM init, which conflicts with the mock-only approach (D-07).
- **DO NOT create a separate test file for TEST-01:** D-01 explicitly requires extending `test_react_integration.py`.
- **DO NOT test the skip path in conflict_guard:** D-03 says the skip path is already covered in `test_conflict_guard.py`.
- **DO NOT mock at too fine a granularity for TEST-01:** D-02 specifies graph-level integration: mock LLM + mock tools, let the graph run.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Async mock objects | Custom async mock class | `unittest.mock.AsyncMock` | Stdlib handles `await` correctly |
| LangGraph message construction | Custom message dict | `langchain_core.messages.AIMessage` / `HumanMessage` | Graph's `add_messages` reducer expects LangChain message types |
| SSE event parsing in tests | Custom parser | `json.loads(sse_str.replace("data: ", "").strip())` | Project convention from `test_sse_stream.py` |
| Tortoise ORM query chain mock | Individual method mocks | Single `MagicMock` with chained returns | Tortoise queries are fluent API chains |

## Common Pitfalls

### Pitfall 1: AgentState Missing Keys
**What goes wrong:** Tests construct `AgentState` TypedDict without all required keys, causing KeyError at runtime.
**Why it happens:** `AgentState` has 11 fields including `user_id`, `metrics`, `model_tier` added in recent phases. Older tests only set 8 fields.
**How to avoid:** Always include all 11 fields. Create a helper function or fixture:
```python
def make_agent_state(**overrides) -> AgentState:
    defaults: AgentState = {
        "messages": [],
        "question": "test",
        "iterations": 0,
        "max_iterations": 5,
        "tool_call_history": [],
        "conflicts_checked": False,
        "is_chat": False,
        "entities": [],
        "user_id": 1,
        "metrics": {"token_usage": [], "latency_ms": {}},
        "model_tier": "heavy",
    }
    defaults.update(overrides)
    return defaults
```
**Warning signs:** `KeyError: 'metrics'` or `KeyError: 'model_tier'` in node functions.

### Pitfall 2: conftest.py autouse mock_service_registry
**What goes wrong:** Tests try to patch services that are already mocked by the autouse fixture, causing double-mock confusion.
**Why it happens:** `conftest.py` has an `autouse=True` fixture that registers mocks for `graph_service`, `vector_service`, `llm_service`, `hybrid_retrieval`, `memory_service` into the service registry.
**How to avoid:** For TEST-01, configure the behavior of the autouse mocks rather than patching services again. Access via `mock_service_registry` fixture's return dict:
```python
def test_something(mock_service_registry):
    mock_llm = mock_service_registry["llm_service"]
    mock_llm.get_llm.return_value.bind_tools.return_value.ainvoke = AsyncMock(return_value=some_response)
```
**Warning signs:** Mock not taking effect, or "Service not registered" errors.

### Pitfall 3: async vs sync node functions
**What goes wrong:** Tests mark sync functions as async or vice versa.
**Why it happens:** `triage_node` and `agent_node` are `async`, but `should_continue`, `conflict_guard_node`, and `update_state_after_tools` are sync. The existing tests in `test_conflict_guard.py` call sync functions without `await`.
**How to avoid:** Check the function definition. Only `await` async functions. With `asyncio_mode="auto"`, async test functions are auto-detected, but calling a sync function with `await` will raise `TypeError`.
**Warning signs:** `TypeError: object dict can't be used in 'await' expression`.

### Pitfall 4: Tortoise ORM query chain mock ordering
**What goes wrong:** Mock query chain breaks because `.filter()` returns a different mock than `.order_by()`.
**Why it happens:** Each chained method must return the same mock object for the chain to continue.
**How to avoid:** Use a single mock queryset that returns itself for all chain methods:
```python
qs = MagicMock()
qs.filter.return_value = qs
qs.order_by.return_value = qs
qs.annotate.return_value = qs
qs.group_by.return_value = qs
qs.limit.return_value = qs
```
**Warning signs:** `AttributeError: 'MagicMock' object has no attribute 'order_by'` (when `.filter()` returns a new MagicMock without `.order_by`).

### Pitfall 5: Constitution scoring formula boundary values
**What goes wrong:** Tests use arbitrary answer values and miss the exact boundary conditions.
**Why it happens:** The conversion formula `(raw_sum - n) / (n * 4) * 100` means the boundary score values depend on the number of questions per type (n varies: 8, 7, 8, 8, 6, 7, 7, 6, 3).
**How to avoid:** For each type, calculate the exact raw_sum needed for score thresholds:
- `score = 30`: `raw = 0.3 * n * 4 + n = 1.2n + n = 2.2n` -> round up
- `score = 40`: `raw = 0.4 * n * 4 + n = 1.6n + n = 2.6n` -> round up
- Test with `raw = threshold_raw - 1` (below) and `raw = threshold_raw` (at/above)
**Warning signs:** Flaky boundary tests when `int` rounding causes off-by-one.

### Pitfall 6: rename_session display title logic edge case
**What goes wrong:** The display title logic `new_title + "..." if len(new_title) >= 15` means exactly 15 chars get "..." appended, not just >15.
**Why it happens:** The condition is `>=15`, not `>15`. And the 50-char truncation uses `>50`.
**How to avoid:** Test exact boundary: 14 chars (no "..."), 15 chars (gets "..."), 50 chars (no truncation), 51 chars (truncated to 50 + gets "...").
**Warning signs:** Assertion error on title comparison for exactly 15-char titles.

## Code Examples

### Example 1: Conflict Guard Trigger Path Test (TEST-01 D-03)

```python
# Source: app/agent/nodes.py + existing test_conflict_guard.py pattern
@pytest.mark.integration
def test_conflict_guard_trigger_path_full():
    """TEST-01/D-03: conflict_guard trigger: drug names + conflicts_checked=False."""
    from app.agent.nodes import conflict_guard_node, should_continue

    state = make_agent_state(
        messages=[MockMessage(content="人参和附子可以一起用", tool_calls=[])],
        conflicts_checked=False,
    )
    # Step 1: should_continue routes to conflict_guard
    route = should_continue(state)
    assert route == "conflict_guard"

    # Step 2: conflict_guard_node injects tool call
    result = conflict_guard_node(state)
    assert "messages" in result
    ai_msg = result["messages"][0]
    assert ai_msg.tool_calls[0]["name"] == "check_drug_conflicts"
    assert "人参" in ai_msg.tool_calls[0]["args"]["drug_names"]
    assert "附子" in ai_msg.tool_calls[0]["args"]["drug_names"]
```

### Example 2: SSE Event Sequence Validation (TEST-01 D-04)

```python
# Source: app/api/event_mapper.py + test_sse_stream.py pattern
import json
from app.api.event_mapper import map_astream_event, build_conflict_warning
from app.api.sse_events import SSEEventType, sse_event

def test_sse_event_sequence_ordering():
    """TEST-01/D-04: verify agent_start -> tool_call -> tool_result -> content -> done."""
    events = []

    # Simulate the event sequence a full flow would produce
    events.append(sse_event(SSEEventType.AGENT_START, {"session_id": "test"}))

    # Tool call event
    tool_call_part = {"type": "tasks", "data": {"id": "tc_1", "name": "search_drug_by_name", "input": {"drug_name": "人参"}, "triggers": []}}
    events.append(map_astream_event(tool_call_part))

    # Tool result event
    tool_result_part = {"type": "tasks", "data": {"id": "tc_1", "name": "search_drug_by_name", "error": None, "result": {"output": "{}"}}}
    events.append(map_astream_event(tool_result_part))

    # Content event
    from unittest.mock import MagicMock
    content_part = {"type": "messages", "data": [MagicMock(content="人参补气")]}
    events.append(map_astream_event(content_part))

    events.append(sse_event(SSEEventType.DONE, {"session_id": "test", "max_steps_reached": False}))

    # Parse and verify sequence
    types = []
    for e in events:
        if e:
            payload = json.loads(e.replace("data: ", "").strip())
            types.append(payload["type"])

    assert types == ["agent_start", "tool_call", "tool_result", "content", "done"]
```

### Example 3: Constitution Scoring Pro Mode Boundary (TEST-02)

```python
# Source: routers/user.py:39-72 formula
def test_pro_mode_qi_xu_confirmed():
    """TEST-02/D-06: qi_xu score >= 40 -> confirmed."""
    # qi_xu has IDs 1-8 (n=8)
    # score=40: raw = 0.4 * 8 * 4 + 8 = 20.8 -> need raw=21
    # Distribute: 7 questions score 3, 1 question score 1 (not answered) = 7*3=21
    answers = {str(i): 3 for i in range(1, 8)}  # IDs 1-7 = 3
    # ID 8 not provided, defaults to 1 -> raw = 7*3 + 1 = 22
    result = calculate_constitution("pro", answers)
    assert "气虚质" in result.constitutions
```

### Example 4: Session Delete with Permission Isolation (TEST-03)

```python
# Source: routers/chat.py:422-453
@pytest.mark.unit
@pytest.mark.asyncio
async def test_delete_session_permission_isolation():
    """TEST-03/D-08: user_B cannot delete user_A's session."""
    user_b = MagicMock(id=2, username="user_b")

    with patch("app.routers.chat.ChatHistory") as mock_cls:
        qs = MagicMock()
        mock_cls.filter.return_value = qs
        qs.count = AsyncMock(return_value=0)  # No records for user_B

        with pytest.raises(HTTPException) as exc:
            await delete_session("session_of_user_a", current_user=user_b)

        assert exc.value.status_code == 404
        mock_cls.filter.assert_called_with(user_id=2, session_id="session_of_user_a")
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Direct function calls | `.invoke({})` for LangChain tools | Project convention | Tool tests must use `.invoke()` |
| Module-level singleton imports | DI via `get_service()` registry | Phase 5 D-01 | Tests configure via `mock_service_registry` autouse fixture |
| Individual `@pytest.mark.asyncio` | `asyncio_mode = "auto"` in pyproject.toml | Phase 5 | Async tests auto-detected, but mark still acceptable |
| English drug names in tests | Chinese drug names (DRUG_LIST) | BUG-03 fix | `_contains_drug_names` checks Chinese chars only |

**Important note:** Existing tests in `test_react_integration.py` still use English drug names in some places (e.g. "Ren shen"), which works for some assertions but NOT for `_contains_drug_names()` checks. New conflict_guard tests must use Chinese names.

## Open Questions

1. **Graph-level integration test complexity vs. value**
   - What we know: D-02 requires "mock LLM + mock tools, let LangGraph graph compile and execute." Running the compiled graph requires orchestrating multi-step mock returns (triage LLM call, then agent LLM call, then tool execution, then second agent call, etc.)
   - What's unclear: Whether the compiled graph's `astream()` / `ainvoke()` can be reliably tested with the current mock setup, given the complex async orchestration needed
   - Recommendation: Test individual node routing (already proven pattern in `test_conflict_guard.py`) plus SSE event mapping (using `map_astream_event` with mock StreamPart dicts). Reserve full graph `ainvoke()` test for a single happy-path scenario with carefully orchestrated mocks. If graph-level test proves too brittle, document it and focus on node-level + event-mapping tests instead.

2. **Constitution function extraction import impact**
   - What we know: Extracting from `routers/user.py` to `services/constitution.py` requires updating the router import
   - What's unclear: Whether any other module imports from `routers/user.py` that could break
   - Recommendation: Grep for `from app.routers.user import` before extraction. Based on codebase analysis, no other module imports from this router.

## Sources

### Primary (HIGH confidence)
- `backend/tests/conftest.py` -- autouse `mock_service_registry` fixture pattern
- `backend/tests/test_conflict_guard.py` -- 12 existing tests, established MockMessage and AgentState patterns
- `backend/tests/test_react_integration.py` -- 8 existing tests, graph-level integration patterns
- `backend/tests/test_sse_stream.py` -- SSE event format testing patterns
- `backend/tests/fixtures/mock_agent.py` -- StreamPart mock event data
- `backend/tests/fixtures/mock_services.py` -- Service mock fixtures
- `backend/app/agent/nodes.py` -- All node functions (sync/async distinction verified)
- `backend/app/agent/graph.py` -- Graph topology (5 nodes, conditional edges)
- `backend/app/agent/state.py` -- AgentState TypedDict (11 fields)
- `backend/app/routers/user.py` -- Constitution scoring logic (lines 33-98)
- `backend/app/routers/chat.py` -- Session endpoints (lines 310-453)
- `backend/app/api/event_mapper.py` -- SSE event mapping functions
- `backend/app/api/sse_events.py` -- SSEEventType enum and sse_event serializer
- `backend/pyproject.toml` -- pytest config (asyncio_mode="auto", markers)

### Secondary (MEDIUM confidence)
- `.planning/codebase/TESTING.md` -- Comprehensive testing patterns documentation (verified against actual code)

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH -- All tools already in use, no new dependencies
- Architecture: HIGH -- All patterns directly observed from existing test files and source code
- Pitfalls: HIGH -- Identified from actual code analysis (AgentState fields, async/sync mismatch, ORM chain mocking, boundary formula calculations)

**Research date:** 2026-04-08
**Valid until:** 2026-05-08 (stable -- testing infrastructure unlikely to change)
