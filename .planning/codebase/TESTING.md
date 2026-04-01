# Testing Patterns

**Analysis Date:** 2026-04-01

## Test Framework

**Runner:**
- No test framework detected in codebase
- `package.json` (frontend) has no test scripts
- No `pytest.ini`, `vitest.config.js`, or `jest.config.js` found
- No test files (`test_*.py`, `*.test.js`, `*.spec.js`) present

**Assertion Library:**
- Not applicable (no tests present)

**Run Commands:**
- Not configured

## Test File Organization

**Location:**
- No `tests/` directory exists
- No co-located test files detected

**Naming:**
- Not established

**Structure:**
- Not applicable

## Test Structure

**Suite Organization:**
- Not established

**Patterns:**
- Not applicable

## Mocking

**Framework:**
- Not configured

**Patterns:**
- Not applicable

**What to Mock:**
- External API calls (LLM services like Qwen, Neo4j database)
- Database operations (AsyncSession)
- File I/O operations

**What NOT to Mock:**
- Core business logic (entity extraction, graph retrieval)
- Configuration loading

## Fixtures and Factories

**Test Data:**
- Not established

**Location:**
- Not applicable

## Coverage

**Requirements:** None enforced

**View Coverage:**
- Not configured

## Test Types

**Unit Tests:**
- Not implemented
- Candidates for unit testing:
  - `backend/app/services/llm.py` - LLM call functions
  - `backend/app/agent/nodes.py` - Individual agent nodes (triage, extraction, retrieval)
  - `backend/app/core/security.py` - Password hashing and token creation

**Integration Tests:**
- Not implemented
- Candidates for integration testing:
  - Database operations (user registration, chat history storage)
  - Neo4j graph queries
  - LLM + graph retrieval pipeline

**E2E Tests:**
- Not implemented
- Candidates for E2E testing:
  - Full chat flow: user question → agent processing → LLM response → history storage
  - User authentication flow: register → login → token validation
  - Graph visualization endpoints

## Common Patterns

**Async Testing:**
- Not established
- Recommendation: Use `pytest-asyncio` for async route testing

Example pattern (not yet implemented):
```python
import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_chat_stream():
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post("/api/chat/stream", json={"question": "test"})
        assert response.status_code == 200
```

**Error Testing:**
- Not established
- Recommendation: Test error paths in auth (invalid credentials), LLM failures, graph query failures

Example pattern (not yet implemented):
```python
@pytest.mark.asyncio
async def test_login_with_invalid_password():
    # Setup: create user
    # Act: attempt login with wrong password
    # Assert: HTTPException with 401 status
    pass
```

## Testing Gaps

**Critical untested areas:**
- `backend/app/routers/auth.py` - User registration and login logic
- `backend/app/routers/chat.py` - Chat streaming and history retrieval
- `backend/app/agent/nodes.py` - Agent node execution and state transitions
- `backend/app/services/graph_service.py` - Graph conflict detection and drug lookup
- Database session management and transaction handling

**Frontend testing:**
- No tests for Vue 3 components
- No API integration tests for frontend

## Recommended Testing Setup

**For Python backend:**
```bash
# Install test dependencies
pip install pytest pytest-asyncio pytest-cov httpx

# Run tests
pytest tests/ -v

# With coverage
pytest tests/ --cov=app --cov-report=term-missing
```

**Test file structure:**
```
backend/
├── tests/
│   ├── __init__.py
│   ├── conftest.py              # Shared fixtures
│   ├── test_auth.py             # Auth router tests
│   ├── test_chat.py             # Chat router tests
│   ├── test_agent_nodes.py      # Agent node tests
│   ├── test_graph_service.py    # Graph service tests
│   └── fixtures/
│       ├── users.py             # User test data
│       └── chat_data.py         # Chat history test data
```

**Fixture example (not yet implemented):**
```python
# tests/conftest.py
import pytest
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from app.models.user import User

@pytest.fixture
async def db_session():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    async_session = AsyncSession(engine)
    yield async_session
    await async_session.close()

@pytest.fixture
async def test_user(db_session):
    user = User(
        username="testuser",
        email="test@example.com",
        hashed_password="hashed_pwd",
        gender="男"
    )
    db_session.add(user)
    await db_session.commit()
    return user
```

---

*Testing analysis: 2026-04-01*
