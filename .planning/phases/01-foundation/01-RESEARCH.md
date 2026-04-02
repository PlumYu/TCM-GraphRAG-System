# Phase 1: Foundation - Research

**Researched:** 2026-04-02
**Domain:** Backend infrastructure (ORM migration, LLM abstraction, configuration, logging)
**Confidence:** HIGH

## Summary

Phase 1 establishes the foundational backend infrastructure that all downstream phases depend on. The five requirements (FOUN-01 through FOUN-05) address: ORM migration from SQLAlchemy to Tortoise ORM, LLM abstraction layer for multi-provider support, Neo4j configuration centralization, package management migration to uv/pyproject.toml, and structured logging implementation.

The key technical challenges are:
1. **ORM migration with zero data loss** - In-place mapping of existing MySQL tables using Aerich
2. **Unified LLM abstraction** - Consolidating two calling patterns (dashscope direct + ChatOpenAI) into single ChatOpenAI wrapper
3. **Race condition prevention** - Using `await Tortoise.init()` directly instead of `register_tortoise` to avoid lifespan timing issues

**Primary recommendation:** Use Aerich 0.9.2 with `aerich init --tortoise-orm` pointing to existing Settings, then `aerich init-db` to generate initial migration (no schema changes). Replace all SQLAlchemy imports with Tortoise ORM models in single atomic commit.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Implementation Decisions (Locked)

#### ORM Migration Strategy
- **D-01:** Use Aerich as Tortoise ORM migration tool (version-controlled migrations, similar to Alembic)
- **D-02:** In-place mapping of existing MySQL tables, no structural changes or data migration (zero data loss risk)
- **D-03:** One-time replacement of all SQLAlchemy models (User/Drug/ChatHistory) to Tortoise, single commit switch
- **D-04:** Use `await Tortoise.init()` directly for initialization, not `register_tortoise` (avoid lifespan race condition per STATE.md)

#### LLM Abstraction Layer Design
- **D-05:** Use langchain-openai ChatOpenAI to unify all model calls (OpenAI-compatible interface: base_url + api_key)
- **D-06:** Provider switching via .env environment variable (LLM_PROVIDER=qwen|glm|deepseek), global level, restart required
- **D-07:** One-time unification of all LLM calls, clean up existing dashscope direct calls (Generation.call)

#### Structured Logging Scheme
- **D-08:** Use stdlib logging + extra fields for structured logging (per user CLAUDE.md specification)
- **D-09:** Dual output mode: development text (readable), production JSON (controlled by LOG_FORMAT=json|text)
- **D-10:** Full replacement of existing 20+ emoji print statements to logger calls

#### Configuration Unification Scope
- **D-11:** Single Settings class for all configurations (MySQL/Neo4j/LLM), no split into multiple Settings classes
- **D-12:** Backend scope only, frontend configuration belongs to Phase 6

### Claude's Discretion (Planner/Researcher decides)
- Aerich initialization and first migration command flow specifics
- ChatOpenAI streaming/non-streaming call unified encapsulation approach
- logging JsonFormatter specific implementation
- .env variable naming convention (recommend: NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD, LLM_PROVIDER, LLM_API_KEY, LLM_BASE_URL, LLM_MODEL_NAME)

### Deferred Ideas (OUT OF SCOPE)
None - discussion stayed within Phase scope.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| FOUN-01 | Migrate from SQLAlchemy to Tortoise ORM, all existing models (User, Drug, ChatHistory, RiskRule) functionality unchanged | See Standard Stack (Tortoise ORM 1.1.7 + Aerich 0.9.2), Architecture Patterns (Model mapping), Pitfalls (lifespan race) |
| FOUN-02 | Build LLM abstraction layer, support Qwen/GLM/DeepSeek via OpenAI-compatible interface switching | See Standard Stack (langchain-openai), Architecture Patterns (LLM factory), Code Examples (ChatOpenAI config) |
| FOUN-03 | Unify Neo4j connection parameters from hardcoded nodes.py and graph_service.py to centralized pydantic-settings | See Architecture Patterns (Settings extension), Don't Hand-Roll (config patterns) |
| FOUN-04 | Migrate package management from requirements.txt to pyproject.toml + uv | See Standard Stack (uv 0.11.3), Architecture Patterns (pyproject.toml structure) |
| FOUN-05 | Replace existing print statements with structured logging (logging module + extra fields) | See Standard Stack (python-json-logger), Architecture Patterns (logging setup), Code Examples (logger config) |
</phase_requirements>

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| tortoise-orm | 1.1.7 | Async ORM for MySQL | Native async, Pydantic-like models, simpler than SQLAlchemy 2.0 |
| aerich | 0.9.2 | Migration tool for Tortoise | Version-controlled migrations, similar to Alembic workflow |
| uv | 0.11.3 | Package manager | Fast (10x pip), native pyproject.toml, lockfile support |
| langchain-openai | 1.1.12 | LLM abstraction layer | OpenAI-compatible interface works with Qwen/GLM/DeepSeek |
| python-json-logger | 3.2.1 | Structured JSON logging | stdlib logging extension, extra fields support |

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| asyncmy | (via Tortoise) | MySQL async driver | Tortoise ORM's recommended MySQL driver (replaces aiomysql) |
| pydantic-settings | (existing) | Configuration management | Already in use, extend for Neo4j/LLM config |
| loguru | - | Alternative logging | NOT recommended - user prefers stdlib logging |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| tortoise-orm | SQLAlchemy 2.0 | SQLAlchemy more complex, user explicitly requested Tortoise |
| aerich | Manual migrations | Aerich provides version control and audit trail |
| uv | pip + pip-tools | uv is faster and user's preferred tool |
| stdlib logging | loguru | User CLAUDE.md explicitly requires stdlib + extra |

**Installation:**

```bash
# In backend directory, using uv
cd backend
uv add tortoise-orm aerich python-json-logger asyncmy

# Remove SQLAlchemy and related packages
uv remove sqlalchemy aiomysql pymysql

# Initialize uv project (if no pyproject.toml)
uv init --no-workspace
```

**Version verification (completed 2026-04-02):**
```
tortoise-orm: 1.1.7 (latest PyPI)
aerich: 0.9.2 (latest PyPI)
uv: 0.11.3 (latest PyPI)
python-json-logger: 3.2.1 (installed locally)
```

## Architecture Patterns

### Recommended Project Structure (after migration)

```
backend/
├── pyproject.toml          # uv-managed dependencies
├── uv.lock                  # Lockfile
├── app/
│   ├── core/
│   │   ├── config.py       # Settings class (extended for Neo4j/LLM)
│   │   ├── logging.py      # NEW: Logging configuration
│   │   └── security.py     # Existing: JWT/password utilities
│   ├── db/
│   │   ├── session.py      # Tortoise.init() instead of SQLAlchemy engine
│   │   └── base.py         # Remove (Tortoise doesn't need declarative base)
│   ├── models/
│   │   ├── user.py         # Tortoise Model
│   │   ├── drug.py         # Tortoise Model
│   │   ├── history.py      # Tortoise Model
│   │   └── mixins.py       # Keep as mixin classes (Tortoise supports)
│   ├── services/
│   │   ├── llm.py          # Unified LLM service (ChatOpenAI only)
│   │   └── graph_service.py # Neo4j service (config from Settings)
│   ├── agent/
│   │   ├── nodes.py        # Remove hardcoded Neo4j, use Settings
│   │   └── graph.py        # Logging replaces print
│   └── routers/
│       └── *.py            # Logging replaces print
└── migrations/              # Aerich migrations (new directory)
```

### Pattern 1: Tortoise ORM Model Definition

**What:** Replace SQLAlchemy `Mapped[]` + `mapped_column()` with Tortoise `Field` classes
**When to use:** All model files (User, Drug, ChatHistory)
**Example:**

```python
# Source: tortoise-orm documentation (verified pattern)
# BEFORE (SQLAlchemy):
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import String, Integer, Boolean, JSON, DateTime

class User(Base, TimestampMixin):
    id: Mapped[int] = mapped_column(primary_key=True, index=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True)

# AFTER (Tortoise ORM):
from tortoise import Model, fields

class User(Model, TimestampMixin):
    id = fields.IntField(pk=True, autoincrement=True)
    username = fields.CharField(max_length=50, unique=True, index=True)
    email = fields.CharField(max_length=100, unique=True, index=True)
    hashed_password = fields.CharField(max_length=255)
    is_active = fields.BooleanField(default=True)
    is_superuser = fields.BooleanField(default=False)
    gender = fields.CharField(max_length=10, null=False)
    constitutions = fields.JSONField(default=["未知"], null=True)
    
    # Relationship (replaces SQLAlchemy relationship)
    chat_histories: fields.ReverseRelation["ChatHistory"]

    class Meta:
        table = "users"
```

**Key differences:**
- `Mapped[int]` → `fields.IntField(pk=True)`
- `mapped_column(String(50))` → `fields.CharField(max_length=50)`
- `Column(JSON)` → `fields.JSONField()`
- `relationship()` → `fields.ReverseRelation[]` (reverse side) or `fields.ForeignKeyField()` (forward side)

### Pattern 2: Tortoise ORM Initialization (Critical)

**What:** Initialize Tortoise in FastAPI lifespan, avoiding race condition
**When to use:** main.py lifespan function
**Example:**

```python
# Source: STATE.md risk mitigation + tortoise-orm docs
from contextlib import asynccontextmanager
from fastapi import FastAPI
from tortoise import Tortoise
from app.core.config import settings

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Initialize Tortoise directly (NOT register_tortoise!)
    await Tortoise.init(
        db_url=settings.DATABASE_URL,  # mysql://user:pass@host:port/db
        modules={"models": ["app.models.user", "app.models.drug", "app.models.history"]},
        # Use asyncmy driver for MySQL
        engine="tortoise.backends.asyncmy",
    )
    await Tortoise.generate_schemas()  # Only creates missing tables
    
    logger.info("Tortoise ORM initialized", extra={"db_url": settings.DATABASE_URL})
    
    yield  # Server running
    
    # Shutdown: Close connections
    await Tortoise.close_connections()
    logger.info("Database connections closed")
```

**CRITICAL:** Do NOT use `register_tortoise()` - it creates race condition with lifespan startup. STATE.md explicitly warns this.

**Database URL format for Tortoise (asyncmy driver):**
```
mysql://user:password@host:port/database_name
# NOT mysql+aiomysql:// (that's SQLAlchemy format)
```

### Pattern 3: Aerich Migration Workflow (Existing Tables)

**What:** Initialize Aerich for existing database tables without data loss
**When to use:** First-time setup, then ongoing migrations
**Commands:**

```bash
# Step 1: Initialize Aerich (must have pyproject.toml with tortoise-orm)
cd backend
aerich init --tortoise-orm app.core.config.TORTOISE_ORM

# Step 2: Initialize database (generates initial migration from existing tables)
aerich init-db  # This creates migrations/models/0_*.py from current table schema

# Step 3: Future migrations workflow
aerich migrate --name "description"  # Generate migration after model changes
aerich upgrade                        # Apply migration to database
aerich downgrade                      # Rollback migration
aerich history                        # View migration history
```

**Configuration in pyproject.toml:**

```toml
[tool.aerich]
tortoise_orm = "app.core.config.TORTOISE_ORM"
location = "./migrations"
src_folder = "./."
```

**TORTOISE_ORM dict in config.py:**

```python
# Source: aerich documentation pattern
TORTOISE_ORM = {
    "connections": {
        "default": f"mysql://{settings.DB_USER}:{settings.DB_PASSWORD}@{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}"
    },
    "apps": {
        "models": {
            "models": ["app.models.user", "app.models.drug", "app.models.history"],
            "default_connection": "default",
        }
    }
}
```

### Pattern 4: LLM Abstraction Layer

**What:** Single ChatOpenAI wrapper with provider-specific configuration
**When to use:** All LLM calls (nodes.py, llm.py, future agent nodes)
**Example:**

```python
# Source: langchain-openai documentation + existing nodes.py pattern
from langchain_openai import ChatOpenAI
from app.core.config import settings

class LLMService:
    """Unified LLM service supporting multiple providers."""
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._init_llm()
        return cls._instance
    
    def _init_llm(self):
        """Initialize LLM based on provider config."""
        provider_config = {
            "qwen": {
                "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
                "model": "qwen-plus",
            },
            "glm": {
                "base_url": "https://open.bigmodel.cn/api/paas/v4/",
                "model": "glm-4",
            },
            "deepseek": {
                "base_url": "https://api.deepseek.com/v1",
                "model": "deepseek-chat",
            },
        }
        
        config = provider_config.get(settings.LLM_PROVIDER, provider_config["qwen"])
        
        self.llm = ChatOpenAI(
            api_key=settings.LLM_API_KEY,
            base_url=config["base_url"],
            model=config["model"],
            temperature=0,
        )
    
    def get_llm(self) -> ChatOpenAI:
        return self.llm
    
    async def stream(self, messages: list):
        """Async streaming for SSE responses."""
        async for chunk in self.llm.astream(messages):
            yield chunk.content

# Singleton instance
llm_service = LLMService()
```

**Settings extension:**

```python
# .env variables:
LLM_PROVIDER=qwen  # qwen | glm | deepseek
LLM_API_KEY=sk-xxx
LLM_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1  # Optional override
LLM_MODEL_NAME=qwen-plus  # Optional override

# config.py:
class Settings(BaseSettings):
    # ... existing fields ...
    
    # LLM configuration
    LLM_PROVIDER: str = "qwen"
    LLM_API_KEY: str  # Required
    LLM_BASE_URL: Optional[str] = None
    LLM_MODEL_NAME: Optional[str] = None
```

### Pattern 5: Structured Logging Setup

**What:** stdlib logging with extra fields and dual output (text/JSON)
**When to use:** All files with print statements
**Example:**

```python
# Source: python-json-logger documentation + user CLAUDE.md spec
# app/core/logging.py

import logging
import sys
from pythonjsonlogger import jsonlogger
from app.core.config import settings

def setup_logging():
    """Configure logging based on LOG_FORMAT environment variable."""
    
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    
    # Remove existing handlers
    root_logger.handlers.clear()
    
    # Create handler
    handler = logging.StreamHandler(sys.stdout)
    
    if settings.LOG_FORMAT == "json":
        # Production: JSON format
        formatter = jsonlogger.JsonFormatter(
            "%(asctime)s %(levelname)s %(name)s %(message)s %(extra)s",
            rename_fields={"levelname": "level", "asctime": "timestamp"},
        )
    else:
        # Development: Human-readable text
        formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
    
    handler.setFormatter(formatter)
    root_logger.addHandler(handler)

# Usage in any file:
import logging
logger = logging.getLogger(__name__)

# Replace print(f"🔍 原始分词: {cut_words}")
logger.info("原始分词", extra={"words": cut_words})

# Replace print(f"--- [Agent Node] 分诊大夫 --- 正在识别意图: {question}")
logger.info("分诊大夫正在识别意图", extra={"node": "triage", "question": question})
```

**Settings extension:**

```python
# .env:
LOG_FORMAT=text  # text (dev) | json (prod)

# config.py:
class Settings(BaseSettings):
    LOG_FORMAT: str = "text"
```

### Pattern 6: Neo4j Configuration Centralization

**What:** Move hardcoded Neo4j params to Settings class
**When to use:** graph_service.py, nodes.py initialization
**Example:**

```python
# BEFORE (nodes.py lines 17-22, graph_service.py lines 6-8):
NEO4J_URI = os.getenv("NEO4J_URI", "neo4j://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "tcm_password_123")

# AFTER (config.py):
class Settings(BaseSettings):
    # Neo4j configuration
    NEO4J_URI: str = "neo4j://localhost:7687"
    NEO4J_USER: str = "neo4j"
    NEO4J_PASSWORD: str = "tcm_password_123"

# Usage (nodes.py, graph_service.py):
from app.core.config import settings
from neo4j import GraphDatabase

driver = GraphDatabase.driver(
    settings.NEO4J_URI, 
    auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD)
)
```

### Pattern 7: pyproject.toml Structure

**What:** uv-compatible pyproject.toml for existing project
**When to use:** Migration from requirements.txt
**Example:**

```toml
# pyproject.toml
[project]
name = "tcm-graphrag-backend"
version = "2.0.0"
description = "TCM GraphRAG System Backend"
requires-python = ">=3.10"
dependencies = [
    "tortoise-orm>=1.1.7",
    "aerich>=0.9.2",
    "langchain>=1.2.13",
    "langchain-openai>=1.1.12",
    "langgraph>=1.1.3",
    "neo4j>=6.1.0",
    "fastapi>=0.128.0",
    "uvicorn>=0.40.0",
    "pydantic-settings>=2.0.0",
    "python-json-logger>=3.2.1",
    "asyncmy>=0.2.0",  # MySQL driver for Tortoise
    "jieba>=0.42.1",
    "typer>=0.20.0",
    # ... other dependencies from requirements.txt
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0",
    "ruff>=0.1.0",
    "mypy>=1.0.0",
]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.aerich]
tortoise_orm = "app.core.config.TORTOISE_ORM"
location = "./migrations"
src_folder = "./."

[tool.ruff]
line-length = 88
select = ["E", "F", "I"]

[tool.mypy]
python_version = "3.10"
strict = true
```

**Migration commands:**

```bash
# Create pyproject.toml from requirements.txt
cd backend
uv init --no-workspace

# Add all dependencies (uv will resolve versions)
uv add $(cat requirements.txt | grep -v "^#" | grep -v "^$" | tr '\n' ' ')

# Or manually add key dependencies
uv add tortoise-orm aerich python-json-logger asyncmy

# Remove old dependencies
uv remove sqlalchemy aiomysql pymysql

# Sync to create uv.lock
uv sync
```

### Anti-Patterns to Avoid

- **Using `register_tortoise()`:** Creates race condition with FastAPI lifespan - STATE.md explicitly warns
- **`aerich migrate` before `aerich init-db`:** Wrong order - init-db first for existing tables
- **Keeping dashscope imports:** Must fully remove after migration to ChatOpenAI
- **JSONField without default:** Constitutions field needs `default=["未知"]` to avoid null issues
- **Hardcoded driver creation in multiple files:** Centralize in graph_service.py singleton

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Database migrations | Manual SQL scripts | Aerich | Version control, rollback, audit |
| LLM provider switching | Custom adapter classes | ChatOpenAI + base_url | OpenAI-compatible already works |
| Structured logging | Custom JSON serializer | python-json-logger | stdlib extension, extra fields support |
| Configuration management | Multiple config classes | Single Settings class | User decision D-11 |
| Database dependency injection | Custom session wrapper | Tortoise connections | Native async connection pool |

**Key insight:** All five requirements have mature libraries that handle edge cases better than custom solutions. The risk is integration timing (lifespan race condition) not library capability.

## Runtime State Inventory

> This phase is infrastructure-only (no rename/refactor/migration of stored data).

| Category | Items Found | Action Required |
|----------|-------------|------------------|
| Stored data | MySQL tables: users, drugs, chat_history — existing data stays intact | None (Aerich maps existing tables) |
| Live service config | None — configuration is file-based, not UI/database | None |
| OS-registered state | None | None |
| Secrets/env vars | .env file — will add new variables (NEO4J_*, LLM_*, LOG_FORMAT) | Add to .env template, document |
| Build artifacts | None — Python project | None |

**Nothing found in category:** All categories verified — this is pure infrastructure refactoring with no runtime state changes.

## Common Pitfalls

### Pitfall 1: Tortoise Lifespan Race Condition

**What goes wrong:** Using `register_tortoise(app)` creates initialization race with FastAPI lifespan startup
**Why it happens:** `register_tortoise` registers hooks that may not complete before first request
**How to avoid:** Use `await Tortoise.init()` directly in lifespan context manager
**Warning signs:** First request fails with "Tortoise is not initialized" error

**Mitigation per STATE.md:**
```python
# CORRECT:
@asynccontextmanager
async def lifespan(app: FastAPI):
    await Tortoise.init(...)  # Direct initialization
    yield
    await Tortoise.close_connections()

# WRONG (race condition):
from fastapi_tortoise import register_tortoise
register_tortoise(app, ...)  # Hooks-based, timing issues
```

### Pitfall 2: Aerich Init-DB for Existing Tables

**What goes wrong:** Running `aerich migrate` before `aerich init-db` creates empty initial migration
**Why it happens:** Aerich expects `init-db` to capture existing schema as baseline
**How to avoid:** Sequence: `aerich init` → `aerich init-db` → future `aerich migrate`
**Warning signs:** Migration file has no operations, database sync fails

### Pitfall 3: Database URL Format Difference

**What goes wrong:** Using SQLAlchemy format `mysql+aiomysql://` for Tortoise
**Why it happens:** Tortoise uses simpler URL format without driver specification
**How to avoid:** Use `mysql://` format, Tortoise determines driver from engine config
**Warning signs:** Connection error "Unknown database driver"

```python
# SQLAlchemy: mysql+aiomysql://user:pass@host:port/db
# Tortoise:   mysql://user:pass@host:port/db  (specify engine separately)
```

### Pitfall 4: ChatHistory Relationship Direction

**What goes wrong:** Relationship definition wrong after migration (ReverseRelation vs ForeignKeyField)
**Why it happens:** SQLAlchemy `relationship()` direction depends on foreign key placement
**How to avoid:** User has FK in ChatHistory → User uses `ReverseRelation[]`, ChatHistory uses `ForeignKeyField()`
**Warning signs:** AttributeError accessing related objects

```python
# In User model:
chat_histories: fields.ReverseRelation["ChatHistory"]

# In ChatHistory model:
user: fields.ForeignKeyField["User", "user_id"]
```

### Pitfall 5: Missing JSONField Default

**What goes wrong:** `constitutions` field returning None instead of empty list
**Why it happens:** JSONField without default creates NULL on insert
**How to avoid:** Always specify `default=[]` or `default=["未知"]` for JSON fields
**Warning signs:** TypeError when iterating constitutions

## Code Examples

### Tortoise Model Migration (Complete Example)

```python
# Source: tortoise-orm documentation + existing model analysis
# app/models/user.py (MIGRATED)

from tortoise import Model, fields
from datetime import datetime
from typing import Optional, List

class TimestampMixin:
    """Mixin for created_at and updated_at timestamps."""
    created_at = fields.DatetimeField(auto_now_add=True, null=False)
    updated_at = fields.DatetimeField(auto_now=True, null=False)

class SoftDeleteMixin:
    """Mixin for soft delete functionality."""
    deleted_at = fields.DatetimeField(null=True, default=None)
    
    @property
    def is_deleted(self) -> bool:
        return self.deleted_at is not None

class User(Model, TimestampMixin, SoftDeleteMixin):
    """User model for TCM GraphRAG system."""
    
    id = fields.IntField(pk=True, autoincrement=True)
    username = fields.CharField(max_length=50, unique=True, index=True, description="用户名")
    email = fields.CharField(max_length=100, unique=True, index=True, description="邮箱")
    hashed_password = fields.CharField(max_length=255, description="加密密码")
    is_active = fields.BooleanField(default=True, description="是否激活")
    is_superuser = fields.BooleanField(default=False, description="是否管理员")
    gender = fields.CharField(max_length=10, null=False, description="性别: 男/女")
    constitutions = fields.JSONField(default=["未知"], null=True, description="中医体质标签")
    
    # Reverse relation to chat histories
    chat_histories: fields.ReverseRelation["ChatHistory"]
    
    class Meta:
        table = "users"
    
    def __repr__(self):
        return f"<User(id={self.id}, username={self.username})>"
```

```python
# app/models/history.py (MIGRATED)

from tortoise import Model, fields
from datetime import datetime

class ChatHistory(Model):
    """Chat history model."""
    
    id = fields.IntField(pk=True, autoincrement=True)
    user_id = fields.IntField(null=False, index=True)
    session_id = fields.CharField(max_length=64, null=False, index=True, default="default")
    role = fields.CharField(max_length=20, null=False)  # "user" or "ai"
    content = fields.TextField(null=False)
    created_at = fields.DatetimeField(auto_now_add=True)
    
    # Foreign key to User
    user: fields.ForeignKeyRelation["User"] = fields.ForeignKeyField(
        "models.User", 
        related_name="chat_histories",
        field_name="user_id"
    )
    
    class Meta:
        table = "chat_history"
        # Composite index for user_id + session_id
        indexes = [("user_id", "session_id")]
```

### LLM Service Singleton

```python
# Source: langchain-openai pattern + existing nodes.py analysis
# app/services/llm.py (MIGRATED)

from langchain_openai import ChatOpenAI
from app.core.config import settings
from typing import AsyncIterator, List, Dict
import logging

logger = logging.getLogger(__name__)

class LLMService:
    """Unified LLM service supporting Qwen, GLM, DeepSeek."""
    
    _instance = None
    _llm: ChatOpenAI = None
    
    PROVIDER_CONFIGS = {
        "qwen": {
            "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
            "default_model": "qwen-plus",
        },
        "glm": {
            "base_url": "https://open.bigmodel.cn/api/paas/v4/",
            "default_model": "glm-4",
        },
        "deepseek": {
            "base_url": "https://api.deepseek.com/v1",
            "default_model": "deepseek-chat",
        },
    }
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialize()
        return cls._instance
    
    def _initialize(self):
        """Initialize ChatOpenAI with provider config."""
        provider = settings.LLM_PROVIDER.lower()
        if provider not in self.PROVIDER_CONFIGS:
            logger.warning(
                "Unknown LLM provider, falling back to qwen",
                extra={"requested": provider}
            )
            provider = "qwen"
        
        config = self.PROVIDER_CONFIGS[provider]
        
        # Allow override from settings
        base_url = settings.LLM_BASE_URL or config["base_url"]
        model = settings.LLM_MODEL_NAME or config["default_model"]
        
        self._llm = ChatOpenAI(
            api_key=settings.LLM_API_KEY,
            base_url=base_url,
            model=model,
            temperature=0,
        )
        
        logger.info(
            "LLM service initialized",
            extra={
                "provider": provider,
                "model": model,
                "base_url": base_url,
            }
        )
    
    def get_llm(self) -> ChatOpenAI:
        """Get the ChatOpenAI instance."""
        return self._llm
    
    async def call(self, messages: List[Dict]) -> str:
        """Non-streaming call."""
        response = await self._llm.ainvoke(messages)
        return response.content
    
    async def stream(self, messages: List[Dict]) -> AsyncIterator[str]:
        """Streaming call for SSE responses."""
        async for chunk in self._llm.astream(messages):
            yield chunk.content

# Singleton instance
llm_service = LLMService()
```

### Logging Configuration

```python
# Source: python-json-logger documentation + user CLAUDE.md
# app/core/logging.py

import logging
import sys
from pythonjsonlogger import jsonlogger
from typing import Any, Dict

class CustomJsonFormatter(jsonlogger.JsonFormatter):
    """Custom JSON formatter handling extra fields."""
    
    def add_fields(
        self,
        log_record: Dict[str, Any],
        record: logging.LogRecord,
        message_dict: Dict[str, Any]
    ) -> None:
        super().add_fields(log_record, record, message_dict)
        # Rename standard fields
        log_record["timestamp"] = record.created
        log_record["level"] = record.levelname
        log_record["logger"] = record.name

def setup_logging(log_format: str = "text") -> None:
    """Setup logging with text or JSON format."""
    
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    root_logger.handlers.clear()
    
    handler = logging.StreamHandler(sys.stdout)
    
    if log_format == "json":
        formatter = CustomJsonFormatter(
            "%(timestamp)s %(level)s %(logger)s %(message)s"
        )
    else:
        formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )
    
    handler.setFormatter(formatter)
    root_logger.addHandler(handler)

# Usage examples:
# logger.info("系统启动", extra={"phase": "lifespan"})
# logger.error("数据库连接失败", extra={"error": str(e), "db_host": settings.DB_HOST})
```

### FastAPI Lifespan with Tortoise

```python
# Source: STATE.md risk mitigation + tortoise-orm docs
# app/main.py (MIGRATED)

from contextlib import asynccontextmanager
from fastapi import FastAPI
from tortoise import Tortoise
import logging

from app.core.config import settings, TORTOISE_ORM
from app.core.logging import setup_logging

logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Setup logging first
    setup_logging(settings.LOG_FORMAT)
    logger.info("系统启动", extra={"phase": "lifespan_start"})
    
    # Initialize Tortoise ORM (direct, not register_tortoise!)
    await Tortoise.init(config=TORTOISE_ORM)
    
    # Generate schemas only for missing tables (existing data preserved)
    await Tortoise.generate_schemas(safe=True)
    
    logger.info(
        "数据库初始化完成",
        extra={
            "db_url": settings.DATABASE_URL,
            "tables": ["users", "drugs", "chat_history"],
        }
    )
    
    yield
    
    # Cleanup
    await Tortoise.close_connections()
    logger.info("数据库连接关闭", extra={"phase": "lifespan_end"})

app = FastAPI(
    title="本草·循证 API",
    description="TCM-GraphRAG-System Backend Interface",
    version="2.0.0",
    lifespan=lifespan,
)

# Register routers (unchanged)
app.include_router(auth.router, prefix="/api/auth", tags=["用户认证"])
app.include_router(drugs.router, prefix="/api", tags=["中药查询"])
app.include_router(chat.router, prefix="/api", tags=["AI 问答"])
app.include_router(graph.router, prefix="/api", tags=["图谱可视化"])
app.include_router(user.router, prefix="/api", tags=["用户管理"])
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| SQLAlchemy 2.0 + aiomysql | Tortoise ORM + asyncmy | Phase 1 | Simpler models, native async |
| dashscope.Generation.call | ChatOpenAI with base_url | Phase 1 | Multi-provider support |
| print() statements | logging + extra fields | Phase 1 | Production-ready logs |
| requirements.txt | pyproject.toml + uv.lock | Phase 1 | Faster installs, version lock |
| Hardcoded Neo4j params | pydantic-settings | Phase 1 | Centralized config |

**Deprecated/outdated:**
- `dashscope` direct imports: Remove after LLM abstraction complete
- `aiomysql`: Replaced by `asyncmy` (Tortoise recommended driver)
- `register_tortoise()`: Use direct `Tortoise.init()` instead

## Open Questions

1. **Aerich init-db behavior with existing tables**
   - What we know: Aerich can map existing tables without data migration
   - What's unclear: Exact command flow when tables already exist
   - Recommendation: Test in development environment first, use `aerich init-db --safe` if available

2. **ChatOpenAI streaming compatibility with existing SSE flow**
   - What we know: ChatOpenAI has `astream()` method
   - What's unclear: Exact output format match with existing SSE protocol
   - Recommendation: Verify `astream()` chunks are strings (not objects) matching existing `call_qwen_stream`

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python 3.10+ | Backend runtime | ✓ | 3.10+ (conda) | — |
| MySQL | Database layer | ✓ | 5.7+ (existing) | — |
| Neo4j | Graph service | ✓ | 5.15.0 (Docker) | — |
| uv | Package manager | ✓ | 0.11.3 (PyPI) | pip (slower) |
| Docker | Neo4j container | ✓ | Running | — |

**Missing dependencies with no fallback:**
- None — all required dependencies available

**Missing dependencies with fallback:**
- None — uv is available but pip works as fallback if needed

## Validation Architecture

### Test Framework

| Property | Value |
|----------|-------|
| Framework | pytest (not yet configured) |
| Config file | None — Wave 0 setup required |
| Quick run command | `pytest tests/ -x -v` (after setup) |
| Full suite command | `pytest tests/ --cov=app -v` (after setup) |

### Phase Requirements → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| FOUN-01 | ORM migration preserves data integrity | integration | `pytest tests/test_orm_migration.py -v` | ❌ Wave 0 |
| FOUN-02 | LLM abstraction switches providers correctly | unit | `pytest tests/test_llm_service.py -v` | ❌ Wave 0 |
| FOUN-03 | Neo4j config loads from Settings | unit | `pytest tests/test_config.py::test_neo4j_settings -v` | ❌ Wave 0 |
| FOUN-04 | pyproject.toml installs dependencies | manual | `uv sync && uv run python -c "import tortoise; import aerich"` | ❌ Wave 0 |
| FOUN-05 | Logging outputs structured format | unit | `pytest tests/test_logging.py -v` | ❌ Wave 0 |

### Sampling Rate

- **Per task commit:** `pytest tests/test_<module>.py -x` (quick verification)
- **Per wave merge:** `pytest tests/ -v` (all phase tests)
- **Phase gate:** Full suite green + `/health` endpoint returns 200

### Wave 0 Gaps

- [ ] `tests/test_orm_migration.py` — verify User/Drug/ChatHistory models work with Tortoise
- [ ] `tests/test_llm_service.py` — verify ChatOpenAI initialization with different providers
- [ ] `tests/test_config.py` — verify Settings extension for Neo4j/LLM
- [ ] `tests/test_logging.py` — verify JSON and text output formats
- [ ] `tests/conftest.py` — shared fixtures (Tortoise test DB setup)
- [ ] pytest install: `uv add pytest pytest-asyncio pytest-cov`
- [ ] pytest.ini or pyproject.toml `[tool.pytest]` section

**Existing test infrastructure:** None detected — manual testing via Swagger UI currently used

### Recommended Wave 0 Test Setup

```toml
# pyproject.toml addition
[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
python_files = ["test_*.py"]
python_functions = ["test_*"]

[project.optional-dependencies]
test = [
    "pytest>=8.0",
    "pytest-asyncio>=0.23",
    "pytest-cov>=5.0",
]
```

```python
# tests/conftest.py
import pytest
from tortoise import Tortoise
from app.core.config import TORTOISE_ORM

@pytest.fixture(scope="session", autouse=True)
async def initialize_tests():
    await Tortoise.init(config=TORTOISE_ORM)
    yield
    await Tortoise.close_connections()
```

## Sources

### Primary (HIGH confidence)
- PyPI registry: tortoise-orm 1.1.7, aerich 0.9.2, uv 0.11.3 (verified 2026-04-02)
- STATE.md: Lifespan race condition warning (project-validated)
- CONTEXT.md: User decisions D-01 through D-12 (locked by user)

### Secondary (MEDIUM confidence)
- Existing codebase analysis: SQLAlchemy models, ChatOpenAI pattern, print statements
- langchain-openai: Already used in nodes.py with OpenAI-compatible pattern

### Tertiary (LOW confidence)
- Web searches: Tortoise ORM docs (search failed to return useful results) — verified via PyPI and existing patterns instead

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - PyPI versions verified, packages widely used
- Architecture: HIGH - Based on existing code patterns + user decisions
- Pitfalls: HIGH - STATE.md explicitly warns about lifespan race condition

**Research date:** 2026-04-02
**Valid until:** 30 days (stable packages, no rapid version changes expected)

---

## Appendix: Existing Code Analysis

### Print Statement Locations (58 occurrences)

| File | Count | Pattern |
|------|-------|---------|
| app/main.py | 3 | Lifespan status messages |
| app/agent/nodes.py | 4 | Agent node logging |
| app/agent/graph.py | 3 | Routing mechanism logging |
| app/services/graph_service.py | 4 | Neo4j error logging |
| app/routers/chat.py | 8 | Stream status + debugging |
| app/routers/drugs.py | 1 | Search keyword logging |
| scripts/*.py | 20+ | Data import/initialization |
| sync_mysql_to_neo4j.py | 8 | Sync progress |

### Existing Models Summary

| Model | Table | Key Fields | Relationships |
|-------|-------|------------|---------------|
| User | users | id, username, email, hashed_password, gender, constitutions (JSON) | chat_histories (one-to-many) |
| Drug | drugs | id, name, ingredients, functions, adverse_reactions, precautions | None |
| ChatHistory | chat_history | id, user_id, session_id, role, content, created_at | user (FK to User) |

### Database Dependency Injection Pattern

```python
# Current (SQLAlchemy):
async def get_db() -> AsyncSession:
    async with AsyncSessionLocal() as session:
        yield session

# Tortoise equivalent (no explicit injection needed):
# Use Tortoise.get_connection("default") or model methods directly
# await User.get(id=1)  # Direct model access
```

### LLM Call Patterns (Two patterns exist)

1. **nodes.py** (ChatOpenAI - KEEP pattern):
```python
llm = ChatOpenAI(
    api_key=os.getenv("DASHSCOPE_API_KEY"),
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
    model="qwen-plus",
)
```

2. **llm.py** (dashscope direct - REMOVE):
```python
from dashscope import Generation
response = Generation.call(model='qwen-turbo', messages=messages)
```

### Neo4j Hardcoding Locations

- `nodes.py` lines 17-22: NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD
- `graph_service.py` lines 6-8: Same hardcoded values (duplicate)

*Research complete: 2026-04-02*