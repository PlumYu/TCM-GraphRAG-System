# Testing Patterns

**Analysis Date:** 2026-04-04

## Test Framework

**Backend Runner:**
- pytest >= 8.0
- Config: `backend/pyproject.toml` `[tool.pytest.ini_options]`
- asyncio_mode: `auto` (no explicit `@pytest.mark.asyncio` needed for most tests)

**Backend Async Support:**
- pytest-asyncio >= 0.23

**Backend Coverage:**
- pytest-cov >= 5.0

**Frontend Runner:**
- Vitest (via `rolldown-vite`)
- Config: `frontend/vitest.config.ts`
- Environment: `happy-dom`
- Globals: enabled (no explicit imports needed for `describe`, `it`, `expect`)

**Backend Run Commands:**
```bash
cd backend
pytest                                   # Run all tests
pytest tests/test_<module>.py -v         # Run single file verbosely
pytest -m unit                           # Run only unit tests
pytest -m integration                    # Run only integration tests
pytest --cov=app --cov-report=term-missing  # With coverage
```

**Frontend Run Commands:**
```bash
cd frontend
npm run test          # Run all tests (Vitest)
```

## Test File Organization

**Backend Location:**
- All tests in `backend/tests/` (flat structure, no sub-directories for tests)
- Shared fixtures in `backend/tests/fixtures/` sub-directory
- `backend/tests/conftest.py` — session-scoped fixtures (Tortoise ORM, Settings)
- `backend/tests/fixtures/mock_services.py` — service mocks (TCMGraphService, VectorService, User)
- `backend/tests/fixtures/mock_agent.py` — agent-level mocks

**Backend Naming:**
- `test_<module_name>.py` — matches source file, e.g., `test_drug_tools.py` for `app/tools/drug_tools.py`
- Function naming: `test_<scenario>_<expected_result>()`:
  - `test_search_drug_by_name_returns_structured_response`
  - `test_check_drug_conflicts_returns_empty_when_safe`
  - `test_memory_service_singleton`

**Frontend Location:**
- Co-located inside `__tests__/` sub-directory adjacent to the source file:
  ```
  frontend/src/stores/authStore.ts
  frontend/src/stores/__tests__/authStore.test.ts

  frontend/src/composables/useSSEStream.ts
  frontend/src/composables/__tests__/useSSEStream.test.ts

  frontend/src/components/__tests__/ConflictWarningCard.test.ts
  ```
- Setup file: `frontend/tests/setup.ts`
- Test include pattern: `src/**/__tests__/*.test.{ts,js}` and `tests/**/*.test.{ts,js}`

**Frontend Naming:**
- `<module>.test.ts` — mirrors the source file: `authStore.test.ts`, `useSSEStream.test.ts`
- `it('<action> <expected outcome>', ...)` format:
  - `it('initializes with token from localStorage', ...)`
  - `it('handles tool_call event and creates pending ToolCall', ...)`
  - `it('handles error event and sets error message', ...)`

## Test Structure

**Backend Suite Organization:**
```python
"""模块用途说明。"""
import pytest

# Section dividers with === markers for grouping related tests
# ==========================================
# conflict_guard_node tests
# ==========================================

@pytest.mark.unit
def test_<scenario>_<expected>():
    """AGNT-02: 中文描述说明测试意图。"""
    # Arrange: set up state
    state: AgentState = {
        "messages": [MockMessage(content="...")],
        "conflicts_checked": False,
        ...
    }
    # Act
    result = function_under_test(state)
    # Assert
    assert "key" in result
    assert result["key"] == expected_value
```

**Frontend Suite Organization:**
```typescript
import { describe, it, expect, beforeEach, vi } from 'vitest'
import { setActivePinia, createPinia } from 'pinia'

describe('moduleName', () => {
  beforeEach(() => {
    setActivePinia(createPinia())  // Fresh Pinia per test
    vi.clearAllMocks()
  })

  it('action produces expected outcome', () => {
    const store = useStore()
    store.doSomething()
    expect(store.state).toBe(expectedValue)
  })
})
```

**Async test pattern (backend):**
```python
@pytest.mark.unit
@pytest.mark.asyncio
async def test_add_memory_constitution_forever(memory_service):
    """MEMO-06: 体质类型记忆永久保存。"""
    memory_service.memory.add.return_value = {"id": "mem_123"}

    result = await memory_service.add_memory(
        user_id="user_1",
        content="Qi deficiency constitution",
        category="constitution",
    )

    assert result == "mem_123"
```

**Async test pattern (frontend — Vitest async):**
```typescript
it('loadSessions fetches from API and populates sessions', async () => {
  vi.mocked(chatApi.getSessions).mockResolvedValue(mockSessions)
  const store = useChatStore()
  await store.loadSessions()
  expect(store.sessions).toEqual(mockSessions)
})
```

## Test Markers (Backend)

Defined in `backend/pyproject.toml`:
- `@pytest.mark.unit` — isolated component tests with no external I/O
- `@pytest.mark.integration` — tests requiring multiple components or imports

Usage:
```python
@pytest.mark.unit
def test_something():
    ...

@pytest.mark.integration
def test_chat_router_imports_sse_events():
    ...
```

**Class-based grouping** is used in some test files to logically group related tests:
```python
class TestSSEStreamTerminalEvent:
    """APIL-01 测试：终端事件保证。"""

    @pytest.mark.asyncio
    async def test_error_event_on_llm_failure(self):
        ...
```

## Mocking

**Backend Framework:** `unittest.mock` (stdlib) — `MagicMock`, `patch`

**Service Mocking — `patch` context manager (preferred for isolation):**
```python
@pytest.fixture
def mock_graph():
    """用于隔离测试的模拟 TCMGraphService。"""
    with patch("app.tools.drug_tools.tcm_graph") as mock:
        yield mock

@pytest.mark.unit
def test_search_drug_by_name_returns_structured_response(mock_graph):
    mock_graph.get_drug_details.return_value = {
        "drug": "人参",
        "ingredients": ["人参皂苷"],
        "symptoms": ["气虚", "脾虚"],
    }
    result = search_drug_by_name.invoke({"drug_name": "人参"})
    assert isinstance(result, DrugDetailResponse)
```

**Module-level mocking in `conftest.py`** (for CUDA-heavy imports):
```python
# conftest.py — blocks before any imports
mock_vector_service_module = MagicMock()
sys.modules["app.services.vector_service"] = mock_vector_service_module
```

**Shared fixture mocks** in `backend/tests/fixtures/mock_services.py`:
- `mock_graph_service` — MagicMock with `side_effect` functions for deterministic responses
- `mock_vector_service` — MagicMock with `side_effect` based on collection_name/query
- `mock_user` — MagicMock with fixed id, username, constitutions

**What to Mock:**
- Neo4j `TCMGraphService` (requires live DB)
- Qdrant `VectorService` (requires GPU + live DB)
- Mem0 `Memory` client (requires live Qdrant)
- External LLM API calls (requires API key)

**What NOT to Mock:**
- Pydantic models — validate real data
- `Settings` class — instantiate directly with test values
- `AgentState`/`GraphState` TypedDicts — use real dicts

**Frontend Mocking — `vi.mock()` for module-level:**
```typescript
vi.mock('../../api/chat', () => ({
  chatApi: {
    getSessions: vi.fn(),
    getHistory: vi.fn(),
    renameSession: vi.fn(),
    deleteSession: vi.fn(),
  }
}))
```

**Frontend Mocking — `localStorage` override:**
```typescript
const localStorageMock = (() => {
  let store: Record<string, string> = {}
  return {
    getItem: vi.fn((key: string) => store[key] || null),
    setItem: vi.fn((key: string, value: string) => { store[key] = value }),
    removeItem: vi.fn((key: string) => { delete store[key] }),
    clear: vi.fn(() => { store = {} }),
  }
})()
Object.defineProperty(global, 'localStorage', { value: localStorageMock })
```

## Fixtures and Factories

**Backend Fixtures Location:**
- `backend/tests/conftest.py` — `tortoise_session`, `test_settings`
- `backend/tests/fixtures/mock_services.py` — `mock_graph_service`, `mock_vector_service`, `mock_user`
- `backend/tests/fixtures/mock_agent.py` — agent mocks
- Local inline fixtures inside test files for file-scoped mocks

**Tortoise ORM Integration Fixture:**
```python
@fixture
async def tortoise_session():
    """为测试初始化 Tortoise ORM，使用内存或测试数据库。"""
    test_config = {
        "connections": {"default": "mysql://root:root@127.0.0.1:3306/tcm_rag_test"},
        "apps": {"models": {"models": [...], "default_connection": "default"}},
    }
    await Tortoise.init(config=test_config)
    await Tortoise.generate_schemas(safe=True)
    yield
    await Tortoise.close_connections()
```

**Settings Fixture:**
```python
@fixture
def test_settings():
    return Settings(
        DB_HOST="127.0.0.1",
        DB_USER="root",
        DB_PASSWORD="root",
        DB_NAME="tcm_rag_test",
        SECRET_KEY="test-secret-key",
        LLM_PROVIDER="qwen",
        LLM_API_KEY="sk-test-key",
        LOG_FORMAT="text",
    )
```

**Local Mock Classes** (defined inside test files for structural mocks):
```python
class MockMessage:
    """用于测试的模拟消息。"""
    def __init__(self, content: str, tool_calls: list | None = None, name: str | None = None):
        self.content = content
        self.tool_calls = tool_calls or []
        self.name = name
```

**Frontend Fixture Pattern:**
- `beforeEach` used for Pinia setup: `setActivePinia(createPinia())`
- `vi.clearAllMocks()` called in every `beforeEach` for mock reset

## Coverage

**Requirements:** No enforced minimum coverage threshold in config

**View Coverage (backend):**
```bash
cd backend && pytest --cov=app --cov-report=term-missing
```

## Test Types

**Backend Unit Tests (`@pytest.mark.unit`):**
- Scope: Single function or method, all dependencies mocked
- Examples: `test_drug_tools.py`, `test_conflict_guard.py`, `test_responses.py`, `test_memory_service.py`
- Use `patch()` or `MagicMock()` to isolate from DB/GPU/LLM

**Backend Integration Tests (`@pytest.mark.integration`):**
- Scope: Multiple components together, may import real modules
- Examples: `test_sse_stream.py` (imports real router/agent)
- Use `pytest.importorskip()` to skip gracefully if dependencies unavailable:
  ```python
  @pytest.mark.integration
  def test_chat_router_imports_sse_events():
      pytest.importorskip("jieba")
      from app.routers import chat
      assert hasattr(chat, "SSEEventType")
  ```

**Backend Smoke/Structural Tests:**
- Import assertions verifying module structure
- Attribute existence checks: `assert hasattr(result, "neo4j_id")`
- Default value validation: config defaults, empty model states

**Frontend Unit Tests (Vitest):**
- Scope: Pinia stores and composable logic, no real HTTP calls
- All API calls mocked via `vi.mock()`
- DOM interactions tested through store state, not element rendering

**E2E Tests:** Not present in this codebase.

## Common Patterns

**Testing LangGraph node functions — pass TypedDict state directly:**
```python
state: AgentState = {
    "messages": [MockMessage(content="人参 and 黄芪")],
    "conflicts_checked": False,
    "question": "test",
    "iterations": 0,
    "max_iterations": 5,
    "tool_call_history": [],
    "is_chat": False,
    "entities": [],
}
result = conflict_guard_node(state)
assert "messages" in result
assert result["messages"][0].tool_calls[0]["name"] == "check_drug_conflicts"
```

**Testing tool invocation — use `.invoke({})` not direct call:**
```python
result = search_drug_by_name.invoke({"drug_name": "人参"})
assert isinstance(result, DrugDetailResponse)
```

**Testing empty/safe fallback (D-03 convention) — never None:**
```python
result = check_drug_conflicts.invoke({"drug_names": ["人参", "黄芪"]})
assert result is not None
assert isinstance(result, ConflictCheckResponse)
assert result.has_conflicts is False
assert result.conflicts == []
```

**Testing service unavailability — mock client to None:**
```python
async def test_add_memory_service_unavailable():
    service = MemoryService()
    service._memory = None
    with patch("app.services.memory_service._get_memory_client", return_value=None):
        result = await service.add_memory("user_1", "test", "history")
    assert result == ""
```

**Testing SSE event format — parse the raw string:**
```python
done_sse = sse_event(SSEEventType.DONE, {"session_id": "test123", "max_steps_reached": False})
data_json = done_sse.replace("data: ", "").strip()
payload = json.loads(data_json)
assert payload["type"] == "done"
assert payload["data"]["session_id"] == "test123"
```

**Testing Pinia store actions (frontend):**
```typescript
it('login action sets token and persists to localStorage', () => {
  const store = useAuthStore()
  store.login('new-token', 'new-user')
  expect(store.token).toBe('new-token')
  expect(store.isAuthenticated).toBe(true)
  expect(localStorageMock.setItem).toHaveBeenCalledWith('token', 'new-token')
})
```

**Testing composable event handlers (frontend) — export `handleEvent` from composable:**
```typescript
const { handleEvent, content } = useSSEStream()
handleEvent({ type: 'content', data: { text: 'Hello' } })
handleEvent({ type: 'content', data: { text: ' World' } })
expect(content.value).toBe('Hello World')
```

---

*Testing analysis: 2026-04-04*
