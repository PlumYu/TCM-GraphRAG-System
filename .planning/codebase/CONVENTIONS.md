# Coding Conventions

**Analysis Date:** 2026-04-01

## Naming Patterns

**Files:**
- Python modules: `snake_case` (e.g., `llm.py`, `graph_service.py`)
- Router files: `snake_case` (e.g., `auth.py`, `chat.py`)
- Model files: `snake_case` (e.g., `user.py`, `drug.py`)
- JavaScript files: `camelCase` (e.g., `chat.js`, `user.js`)

**Functions:**
- Python: `snake_case` (e.g., `call_qwen_multi_turn`, `extract_entities`, `retrieve_from_neo4j`)
- JavaScript: `camelCase` (e.g., `eventGenerator`)

**Variables:**
- Python: `snake_case` (e.g., `user_msg`, `graph_context`, `past_messages`)
- Python constants: `UPPER_SNAKE_CASE` (e.g., `STOP_WORDS`, `NEO4J_URI`)

**Types/Classes:**
- Python: `PascalCase` (e.g., `User`, `ChatHistory`, `TriageDecision`, `TCMEntities`)
- Pydantic models: `PascalCase` (e.g., `UserCreate`, `UserLogin`, `Token`)

## Code Style

**Formatting:**
- No explicit formatter configured (black/ruff not detected)
- Indentation: 4 spaces (Python standard)
- Line length: No strict limit observed, but generally kept reasonable

**Linting:**
- No linting configuration detected (.eslintrc, .prettierrc absent)
- Code follows PEP 8 conventions informally

**Import Organization:**

Order observed:
1. Standard library imports (`os`, `asyncio`, `json`, `datetime`)
2. Third-party imports (`fastapi`, `sqlalchemy`, `pydantic`, `langchain`, `neo4j`, `dashscope`)
3. Local imports (`from app.db.session`, `from app.models`, `from app.services`)

Example from `backend/app/routers/chat.py`:
```python
from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_, update
from fastapi.responses import StreamingResponse
import jieba
import json
import asyncio
import anyio

from app.db.session import get_db
from app.models.history import ChatHistory
from app.services.llm import call_qwen_multi_turn, call_qwen_stream
```

**Path Aliases:**
- Relative imports from `app` package root (e.g., `from app.db.session import get_db`)
- No explicit path alias configuration detected

## Error Handling

**Patterns:**
- FastAPI `HTTPException` for API errors with status codes and detail messages
- Try-except blocks with specific error messages (e.g., in `llm.py`)
- Graceful degradation: return error strings instead of raising (e.g., `"❌ AI 调用失败: {response.code}"`)
- Exception handling in streaming contexts uses `anyio.CancelScope(shield=True)` for cleanup

Example from `backend/app/routers/auth.py`:
```python
if result.scalars().first():
    raise HTTPException(
        status_code=400, 
        detail="用户名或邮箱已存在"
    )
```

Example from `backend/app/services/llm.py`:
```python
try:
    response = Generation.call(...)
    if response.status_code == HTTPStatus.OK:
        return response.output.choices[0].message.content
    else:
        return f"❌ AI 调用失败: {response.code} - {response.message}"
except Exception as e:
    return f"❌ 发生错误: {str(e)}"
```

## Logging

**Framework:** `print()` statements (no structured logging library detected)

**Patterns:**
- Debug output with emoji prefixes (e.g., `print(f"🔍 原始分词: {cut_words}")`)
- Status messages with emoji indicators (e.g., `"🌱 系统启动"`, `"✅ 表结构校验完成"`)
- Agent node logging: `print(f"--- [Agent Node] {node_name} --- {message}")`

Example from `backend/app/agent/nodes.py`:
```python
print(f"--- [Agent Node] 分诊大夫 --- 正在识别意图: {question}")
print(f"   -> 意图判定: {'[闲聊]' if decision.is_chat else '[医疗]'}")
```

## Comments

**When to Comment:**
- Inline comments explain non-obvious logic (e.g., `# 👈 核心改动：逐个提取实体进行模糊包含匹配`)
- Section headers with emoji and dashes (e.g., `# ==========================================`)
- Chinese comments for business logic and domain-specific explanations

**JSDoc/TSDoc:**
- Not detected in codebase
- Python docstrings used minimally (e.g., in `llm.py` functions)

Example from `backend/app/agent/nodes.py`:
```python
def triage_node(state: GraphState) -> dict:
    """
    负责意图识别：将流量分发给 [闲聊] 或 [问药]。
    """
```

## Function Design

**Size:** Functions range from 10-50 lines; longer functions (100+ lines) exist for complex workflows (e.g., `chat_stream` in `chat.py`)

**Parameters:**
- Explicit parameter types with type hints (e.g., `question: str`, `db: AsyncSession`)
- Dependency injection via FastAPI `Depends()` for database and authentication
- Pydantic models for request validation

**Return Values:**
- Explicit return type hints (e.g., `-> dict`, `-> str`)
- Functions return dictionaries for state updates in LangGraph nodes
- Streaming functions use generators with `yield`

Example from `backend/app/agent/nodes.py`:
```python
def extract_entities(state: GraphState) -> dict:
    question = state["question"]
    # ... logic ...
    return {"entities": result.entities}
```

## Module Design

**Exports:**
- Router modules export `router` object (e.g., `router = APIRouter()`)
- Service modules export functions and class instances (e.g., `tcm_graph`, `tcm_agent`)
- Configuration modules export singleton instances (e.g., `settings = Settings()`)

**Barrel Files:**
- Not used; imports are direct from specific modules

Example from `backend/app/main.py`:
```python
from app.routers import drugs, chat, graph, auth, user
app.include_router(auth.router, prefix="/api/auth", tags=["用户认证"])
```

## Type Annotations

**Strictness:** Type hints present on function signatures and class attributes

**Patterns:**
- SQLAlchemy `Mapped` type hints for ORM models (e.g., `id: Mapped[int]`)
- Pydantic `BaseModel` for request/response schemas
- Optional types: `Optional[str]`, `str | None` (Python 3.10+ union syntax not observed)
- List types: `List[str]` from `typing`

Example from `backend/app/models/user.py`:
```python
id: Mapped[int] = mapped_column(primary_key=True, index=True, autoincrement=True)
username: Mapped[str] = mapped_column(String(50), unique=True, index=True)
```

## Async/Await Patterns

**Async Functions:**
- FastAPI route handlers are async (e.g., `async def register(...)`)
- Database operations use `await` with `AsyncSession`
- LLM calls wrapped in `asyncio.to_thread()` for sync-to-async bridging

Example from `backend/app/routers/chat.py`:
```python
rag_result = await asyncio.to_thread(tcm_agent.invoke, {
    "question": agent_input,
    "user_profile": {...}
})
```

## Configuration Management

**Environment Variables:**
- Loaded via Pydantic `BaseSettings` in `backend/app/core/config.py`
- `.env` file support with `env_file=".env"`
- Optional fields with defaults (e.g., `DASHSCOPE_API_KEY: Optional[str] = None`)

Example from `backend/app/core/config.py`:
```python
class Settings(BaseSettings):
    DB_HOST: str
    DB_PORT: int
    DASHSCOPE_API_KEY: Optional[str] = None
    
    model_config = SettingsConfigDict(
        env_file=".env", 
        env_ignore_empty=True,
        extra='ignore'
    )
```

---

*Convention analysis: 2026-04-01*
