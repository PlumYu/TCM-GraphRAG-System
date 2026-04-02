---
phase: 01-foundation
plan: 01
type: execute
wave: 1
depends_on: []
files_modified:
  - backend/pyproject.toml
  - backend/uv.lock
  - backend/app/core/config.py
  - backend/.env.example
autonomous: true
requirements:
  - FOUN-04
  - FOUN-03
must_haves:
  truths:
    - "uv sync installs all dependencies from pyproject.toml"
    - "Settings class contains NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD, LLM_PROVIDER, LLM_API_KEY, LOG_FORMAT fields"
    - "DATABASE_URL property returns mysql:// format for Tortoise ORM"
  artifacts:
    - path: "backend/pyproject.toml"
      provides: "Package dependencies and project configuration"
      contains: "tortoise-orm, aerich, python-json-logger, pytest"
      min_lines: 40
    - path: "backend/app/core/config.py"
      provides: "Centralized configuration"
      exports: ["Settings", "settings", "TORTOISE_ORM"]
  key_links:
    - from: "backend/app/core/config.py"
      to: ".env"
      via: "pydantic-settings BaseSettings"
      pattern: "class Settings.*BaseSettings"
---

<objective>
Establish package management with uv + pyproject.toml and extend Settings class to centralize all configuration (MySQL, Neo4j, LLM, Logging). This creates the foundation that all downstream plans depend on.

Purpose: Single source of truth for all backend configuration, eliminating hardcoded credentials scattered across the codebase.
Output: pyproject.toml with managed dependencies, extended Settings class with Neo4j/LLM/LOG_FORMAT fields.
</objective>

<execution_context>
@$HOME/.claude/get-shit-done/workflows/execute-plan.md
@$HOME/.claude/get-shit-done/templates/summary.md
</execution_context>

<context>
@.planning/PROJECT.md
@.planning/ROADMAP.md
@.planning/STATE.md
@.planning/phases/01-foundation/01-CONTEXT.md
@.planning/phases/01-foundation/01-RESEARCH.md
@.planning/codebase/CONVENTIONS.md

<interfaces>
<!-- Key existing patterns executor needs -->

From backend/app/core/config.py (current):
```python
class Settings(BaseSettings):
    DB_HOST: str
    DB_PORT: int
    DB_USER: str
    DB_PASSWORD: str
    DB_NAME: str
    SECRET_KEY: str
    DASHSCOPE_API_KEY: Optional[str] = None
    
    @property
    def DATABASE_URL(self) -> str:
        return f"mysql+aiomysql://..."
    
    model_config = SettingsConfigDict(env_file=".env", env_ignore_empty=True, extra='ignore')
```

From backend/app/agent/nodes.py (hardcoded to remove later):
```python
NEO4J_URI = os.getenv("NEO4J_URI", "neo4j://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "tcm_password_123")
```

From backend/app/services/graph_service.py (hardcoded to remove later):
```python
self.uri = "neo4j://localhost:7687"
self.user = "neo4j"
self.password = "tcm_password_123"
```
</interfaces>
</context>

<tasks>

<task type="auto" tdd="true">
  <name>Task 1: Create pyproject.toml and migrate from requirements.txt</name>
  <files>backend/pyproject.toml, backend/uv.lock</files>
  <read_first>
    - backend/requirements.txt (current dependencies to migrate)
    - .planning/phases/01-foundation/01-RESEARCH.md (Pattern 7: pyproject.toml structure)
  </read_first>
  <behavior>
    - Test 1: `uv sync` completes without errors
    - Test 2: `uv run python -c "import tortoise; import aerich"` succeeds
  </behavior>
  <action>
    1. Run `cd backend && uv init --no-workspace` to create pyproject.toml skeleton
    2. Add core dependencies exactly as specified in RESEARCH.md Pattern 7:
       - tortoise-orm>=1.1.7
       - aerich>=0.9.2
       - python-json-logger>=3.2.1
       - asyncmy>=0.2.0 (MySQL driver for Tortoise)
       - langchain>=1.2.13
       - langchain-openai>=1.1.12
       - langgraph>=1.1.3
       - neo4j>=6.1.0
       - fastapi>=0.128.0
       - uvicorn>=0.40.0
       - pydantic-settings>=2.0.0
       - jieba>=0.42.1
       - typer>=0.20.0
       - httpx>=0.28.1
       - tenacity>=9.1.4
       - tiktoken>=0.12.0
       - orjson>=3.11.7
       - python-dateutil>=2.9.0
       - pytz>=2026.1
       - PyYAML>=6.3.0
    3. Add dev dependencies in [project.optional-dependencies]:
       - pytest>=8.0
       - pytest-asyncio>=0.23
       - pytest-cov>=5.0
       - ruff>=0.1.0
    4. Add [tool.aerich] section:
       ```toml
       [tool.aerich]
       tortoise_orm = "app.core.config.TORTOISE_ORM"
       location = "./migrations"
       src_folder = "./."
       ```
    5. Add [tool.pytest.ini_options]:
       ```toml
       [tool.pytest.ini_options]
       asyncio_mode = "auto"
       testpaths = ["tests"]
       ```
    6. Run `uv sync` to generate uv.lock
    7. Delete backend/requirements.txt (per D-04: no requirements.txt needed)
    8. Add [tool.ruff] section with line-length=88, select=["E","F","I"]
  </action>
  <verify>
    <automated>cd backend && uv sync && uv run python -c "import tortoise; import aerich; import pythonjsonlogger" 2>&1 | grep -v "error"</automated>
  </verify>
  <done>
    - File backend/pyproject.toml exists with tortoise-orm, aerich, python-json-logger in dependencies
    - File backend/uv.lock exists
    - File backend/requirements.txt does NOT exist
    - `uv sync` runs without error
  </done>
</task>

<task type="auto" tdd="true">
  <name>Task 2: Extend Settings class with centralized configuration</name>
  <files>backend/app/core/config.py, backend/.env.example</files>
  <read_first>
    - backend/app/core/config.py (current Settings class)
    - .planning/phases/01-foundation/01-RESEARCH.md (Pattern 4, 6 for Settings extension)
    - .planning/phases/01-foundation/01-CONTEXT.md (D-11: single Settings class)
  </read_first>
  <behavior>
    - Test 1: Settings.NEO4J_URI returns "neo4j://localhost:7687" by default
    - Test 2: Settings.LLM_PROVIDER returns "qwen" by default
    - Test 3: Settings.DATABASE_URL returns "mysql://user:pass@host:port/db" format (NOT mysql+aiomysql://)
  </behavior>
  <action>
    1. Add Neo4j configuration fields to Settings class (per D-03, FOUN-03):
       ```python
       # Neo4j configuration
       NEO4J_URI: str = "neo4j://localhost:7687"
       NEO4J_USER: str = "neo4j"
       NEO4J_PASSWORD: str = "tcm_password_123"
       ```
    2. Add LLM configuration fields (per D-05, D-06, FOUN-02):
       ```python
       # LLM configuration
       LLM_PROVIDER: str = "qwen"  # qwen | glm | deepseek
       LLM_API_KEY: str  # Required - rename from DASHSCOPE_API_KEY
       LLM_BASE_URL: Optional[str] = None  # Optional override
       LLM_MODEL_NAME: Optional[str] = None  # Optional override
       ```
    3. Add LOG_FORMAT field (per D-09, FOUN-05):
       ```python
       # Logging configuration
       LOG_FORMAT: str = "text"  # text (dev) | json (prod)
       ```
    4. Modify DATABASE_URL property to return Tortoise format:
       ```python
       @property
       def DATABASE_URL(self) -> str:
           # Tortoise ORM format: mysql:// (NOT mysql+aiomysql://)
           return f"mysql://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
       ```
    5. Keep DASHSCOPE_API_KEY as alias for backward compatibility during migration:
       ```python
       # Backward compatibility - DASHSCOPE_API_KEY maps to LLM_API_KEY
       DASHSCOPE_API_KEY: Optional[str] = None
       
       @property
       def LLM_API_KEY_RESOLVED(self) -> str:
           return self.LLM_API_KEY or self.DASHSCOPE_API_KEY or ""
       ```
    6. Add TORTOISE_ORM dict for Aerich (per RESEARCH.md Pattern 3):
       ```python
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
    7. Create backend/.env.example with all new fields documented:
       ```
       # Database
       DB_HOST=127.0.0.1
       DB_PORT=3306
       DB_USER=root
       DB_PASSWORD=root
       DB_NAME=tcm_rag
       
       # Neo4j (new)
       NEO4J_URI=neo4j://localhost:7687
       NEO4J_USER=neo4j
       NEO4J_PASSWORD=tcm_password_123
       
       # LLM (new)
       LLM_PROVIDER=qwen
       LLM_API_KEY=sk-your-api-key
       LLM_BASE_URL=
       LLM_MODEL_NAME=
       
       # Logging (new)
       LOG_FORMAT=text
       
       # Security
       SECRET_KEY=your-secret-key
       ```
  </action>
  <verify>
    <automated>cd backend && grep -E "NEO4J_URI|NEO4J_USER|NEO4J_PASSWORD|LLM_PROVIDER|LLM_API_KEY|LOG_FORMAT|TORTOISE_ORM" app/core/config.py | wc -l | grep -q "7"</automated>
  </verify>
  <done>
    - Settings class contains NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD fields
    - Settings class contains LLM_PROVIDER, LLM_API_KEY, LLM_BASE_URL, LLM_MODEL_NAME fields
    - Settings class contains LOG_FORMAT field with default "text"
    - DATABASE_URL property returns mysql:// format (not mysql+aiomysql://)
    - TORTOISE_ORM dict exported at module level
    - File backend/.env.example exists with all new fields
  </done>
</task>

</tasks>

<verification>
After both tasks complete:
1. Run `cd backend && uv sync` - must succeed
2. Run `cd backend && uv run python -c "from app.core.config import settings; print(settings.NEO4J_URI)"` - must print "neo4j://localhost:7687"
3. Run `cd backend && uv run python -c "from app.core.config import settings; print(settings.LLM_PROVIDER)"` - must print "qwen"
4. Verify grep shows all 7 new config fields in config.py
</verification>

<success_criteria>
- [ ] pyproject.toml exists with tortoise-orm, aerich, python-json-logger dependencies
- [ ] uv.lock generated, requirements.txt deleted
- [ ] Settings class extended with NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD, LLM_PROVIDER, LLM_API_KEY, LOG_FORMAT
- [ ] DATABASE_URL returns mysql:// format for Tortoise
- [ ] TORTOISE_ORM dict defined for Aerich
- [ ] .env.example created with all new fields
</success_criteria>

<output>
After completion, create `.planning/phases/01-foundation/01-01-SUMMARY.md`
</output>