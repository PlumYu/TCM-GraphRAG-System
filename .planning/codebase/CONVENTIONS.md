# Coding Conventions

**Analysis Date:** 2026-04-04

## Naming Patterns

**Files (Python):**
- `snake_case` for all Python modules: `graph_service.py`, `hybrid_retrieval.py`, `memory_service.py`
- `conftest.py` for pytest fixtures, `test_<module_name>.py` for test files

**Files (TypeScript/Vue):**
- `camelCase` for composables with `use` prefix: `useSSEStream.ts`
- `PascalCase` for Vue component files: `ConflictWarningCard.vue`, `MarkdownRenderer.vue`
- `camelCase` for stores: `authStore.ts`, `chatStore.ts`
- `camelCase` for utilities: `request.js`, `message.js`
- Test files inside co-located `__tests__/` directory: `useSSEStream.test.ts`

**Python Classes:**
- `PascalCase`: `VectorService`, `MemoryService`, `HybridRetrievalService`, `TriageDecision`, `SSEEventType`
- Pydantic models use `PascalCase` with descriptive suffix: `DrugDetailResponse`, `ConflictCheckResponse`, `HybridSearchResult`
- TypedDicts use `PascalCase`: `GraphState`, `AgentState`

**Python Functions/Methods:**
- `snake_case` for all functions: `embed_query`, `stable_point_id`, `get_password_hash`
- Private helpers prefixed with `_`: `_contains_drug_names`, `_extract_drug_names_from_message`, `_get_memory_client`, `_calculate_expiry`
- Async node functions suffixed with `_node`: `triage_node`, `agent_node`, `conflict_guard_node`

**Python Variables/Constants:**
- `UPPER_SNAKE_CASE` for module-level constants: `ALGORITHM`, `BGE_QUERY_PREFIX`, `COLLECTIONS`, `VECTOR_DIMENSION`, `DRUG_LIST`, `STOP_WORDS`
- `snake_case` for local variables and instance attributes

**TypeScript Interfaces/Types:**
- `PascalCase` for interfaces: `SSEEventData`, `UserConstitution`, `ToolCall`, `ConflictWarning`
- Imports use `type` keyword for type-only imports: `import type { ToolCall, ConflictWarning }`

## Code Style

**Python Formatting:**
- Tool: `ruff format`
- Line length: 88 characters (configured in `backend/pyproject.toml`)
- Quote style: double quotes
- Indent style: spaces (4-space indentation)

**Python Linting:**
- Tool: `ruff check`
- Enabled rules: `E` (pycodestyle errors), `F` (pyflakes), `I` (isort)

**TypeScript/Vue:**
- No explicit formatter config detected; follows Vue 3 Composition API conventions
- 2-space indentation in `.ts` and `.vue` files

## Import Organization

**Python - Standard Order (enforced by ruff isort):**
1. Standard library: `from datetime import datetime`, `import logging`, `import asyncio`
2. Third-party packages: `from fastapi import ...`, `from pydantic import ...`, `from tortoise import ...`
3. Local application: `from app.core.config import settings`, `from app.models.user import User`

**Python - Pattern in use:**
```python
# stdlib
import logging
from datetime import datetime, timedelta

# third-party
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

# local
from app.core.config import settings
from app.deps import get_current_user
```

**TypeScript - Pattern in use:**
```typescript
import { ref, computed } from 'vue'
import { defineStore } from 'pinia'
import type { ToolCall, ConflictWarning } from '../stores/chatStore'
```

**Path Aliases:**
- None configured — relative imports used throughout the frontend
- Backend uses `app.*` absolute package paths (installed via `uv`)

## Error Handling

**Python - API Layer:**
- FastAPI `HTTPException` for client errors with explicit HTTP status codes:
  ```python
  raise HTTPException(status_code=404, detail="Session not found")
  raise HTTPException(status_code=403, detail="Not authorized")
  raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Could not validate credentials")
  ```
- JWT errors caught specifically as `JWTError`, not bare `Exception`

**Python - Service Layer:**
- `try/except Exception as e` with structured logging, then return safe fallback (empty model or `False`):
  ```python
  except Exception as e:
      logger.error("记忆添加失败", extra={"user_id": user_id, "error": str(e)})
      return ""
  ```
- Services never raise to caller on third-party failures — degrade gracefully and log

**Python - SSE Streaming:**
- Inner event loop uses `except Exception` + `continue` to skip bad events without terminating the stream
- Outer generator catches `Exception` and emits `SSEEventType.ERROR` event
- `finally` block with `anyio.CancelScope(shield=True)` protects database writes from cancellation

**TypeScript - SSE Client:**
- `AbortError` (DOMException) treated as user-initiated, not an error
- Other errors set `error.value` for UI display; stream reset via `finally` block:
  ```typescript
  } catch (e: unknown) {
    if (e instanceof DOMException && e.name === 'AbortError') return
    error.value = e instanceof Error ? e.message : 'Stream failed'
  }
  ```
- Axios interceptor handles 401 globally in `frontend/src/utils/request.js`

## Logging

**Framework:** Python `logging` module with structlog-style `extra` dict

**Configuration:** `backend/app/core/logging.py` — `setup_logging()` called in `lifespan`
- `text` format for development (human-readable)
- `json` format for production (pythonjsonlogger `CustomJsonFormatter`)

**Pattern — all logging uses structured `extra` dict, never string interpolation:**
```python
logger = logging.getLogger(__name__)   # module-level logger

logger.info("向量检索完成", extra={"query": query, "count": len(vector_results)})
logger.warning("跳过事件: %s (kind=%s)", str(event_err), event.get("event", "unknown"))
logger.error("记忆添加失败", extra={"user_id": user_id, "category": category, "error": str(e)})
```
- String interpolation only used for positional `%s` args in warning/error (stdlib `logging` style)
- `extra={}` dict used for all contextual fields (user_id, session_id, collection, error)

## Comments

**Module-level docstrings:** All Python files open with a `"""..."""` docstring explaining purpose:
```python
"""向量检索服务，封装 Qdrant 客户端与 SentenceTransformer 嵌入模型。

提供嵌入生成、集合管理、数据写入和语义检索功能，
服务于中医药知识图谱的向量索引。
"""
```

**Function docstrings:** All public functions/methods have docstrings with Args/Returns sections in Chinese:
```python
def embed_query(self, query: str) -> list[float]:
    """对查询文本生成嵌入向量（用于检索）。

    添加 BGE_QUERY_PREFIX 实现非对称检索。
    """
```

**Inline comments:**
- Written in Chinese for business logic notes
- Written in English for technical implementation notes
- Decision/rationale comments reference ticket codes: `# D-09`, `# AGNT-02`, `# MEMO-06`

**Section dividers:** Used in long modules with `# ========= Section Name =========` style

## Function Design

**Size:** Functions generally stay under 40 lines; long router handlers are broken into numbered sections with inline comment headers (e.g., `# --- 1. 保存用户消息 ---`)

**Async:** All I/O-bound operations use `async def`. Synchronous blocking calls (Neo4j driver, Mem0) are wrapped in `asyncio.to_thread()`:
```python
context_list = await asyncio.to_thread(_run_query)
result = await asyncio.to_thread(self.memory.add, content, user_id=user_id, metadata=full_metadata)
```

**Return types:** All functions have explicit return type annotations:
```python
def stable_point_id(label: str, name: str) -> int:
def embed_texts(self, texts: list[str]) -> list[list[float]]:
async def add_memory(self, user_id: str, content: str, ...) -> str:
```

**Parameters:** Use `| None` union syntax (Python 3.10+) over `Optional[X]` in new code:
```python
async def get_memory_by_id(self, memory_id: str) -> dict[str, Any] | None:
```
Note: Some older files still use `Optional` from `typing` — preference is `X | None`.

## Module Design

**Singleton Pattern:** All services are module-level singletons instantiated at bottom of file:
```python
# backend/app/services/vector_service.py
vector_service = VectorService()

# backend/app/services/memory_service.py
memory_service = MemoryService.get_instance()

# backend/app/services/hybrid_retrieval.py
hybrid_retrieval = HybridRetrievalService()
```

**Class-based singleton alternative** (for services needing deferred init):
```python
class MemoryService:
    _instance: "MemoryService | None" = None

    @classmethod
    def get_instance(cls) -> "MemoryService":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance
```

**Pydantic models for all tool responses:** Agent tools return typed Pydantic models, not dicts:
- `backend/app/tools/responses.py` — defines all tool response models with `source: Literal[...]` field
- Tools never return `None` — return empty model instances on not-found (e.g., `neo4j_id=-1`)

**FastAPI router pattern:**
```python
router = APIRouter()
# or with prefix:
router = APIRouter(prefix="/memories", tags=["memories"])
```
All routers imported and registered in `backend/app/main.py` with explicit prefixes and tags.

**TypeScript — Pinia store pattern (Composition API style):**
```typescript
export const useAuthStore = defineStore('auth', () => {
  const token = ref<string | null>(...)
  const isAuthenticated = computed(() => !!token.value)
  function login(...) { ... }
  return { token, isAuthenticated, login, ... }
})
```

**TypeScript — Composables export `handleEvent` for testing:**
```typescript
return {
  content,
  error,
  streamChat,
  reset,
  abort,
  handleEvent  // Export for testing
}
```

## Type Annotations

**Python generics:** Use built-in generics (Python 3.9+) over `typing` equivalents:
- `list[str]` not `List[str]`
- `dict[str, Any]` not `Dict[str, Any]`
- `tuple[str, str]` not `Tuple[str, str]`

Note: Some files import `List` from `typing` (legacy) — new code should use `list[...]`.

**TypeScript:** Explicit type annotations on all `ref<T>` calls, function parameters, and interface definitions.

---

*Convention analysis: 2026-04-04*
