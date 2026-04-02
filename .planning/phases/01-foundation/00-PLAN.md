---
phase: 01-foundation
plan: 00
type: execute
wave: 0
depends_on: []
files_modified:
  - backend/tests/conftest.py
  - backend/tests/test_config.py
  - backend/tests/test_tortoise_models.py
  - backend/tests/test_llm_provider.py
  - backend/tests/test_logging.py
autonomous: true
requirements: []
must_haves:
  truths:
    - "tests/conftest.py exists with Tortoise test fixtures"
    - "tests/test_config.py exists with Settings validation tests"
    - "tests/test_tortoise_models.py exists with model field tests"
    - "pytest can discover all test files"
  artifacts:
    - path: "backend/tests/conftest.py"
      provides: "Shared test fixtures"
      exports: ["tortoise_session", "test_settings"]
      min_lines: 20
    - path: "backend/tests/test_config.py"
      provides: "Settings class tests"
      contains: "def test_settings_"
    - path: "backend/tests/test_tortoise_models.py"
      provides: "Tortoise model tests"
      contains: "def test_user_model"
    - path: "backend/tests/test_llm_provider.py"
      provides: "LLMService tests"
      contains: "def test_llm_service"
    - path: "backend/tests/test_logging.py"
      provides: "Logging tests"
      contains: "def test_setup_logging"
  key_links:
    - from: "backend/tests/conftest.py"
      to: "backend/app/core/config.py"
      via: "test_settings fixture"
      pattern: "Settings.*test_settings"
---

<objective>
Create pytest test infrastructure scaffold for Phase 1. This Wave 0 plan establishes the test files and fixtures that all subsequent plans' verification tests will use. Tests are minimal stubs that pass - actual test logic will be added as implementation progresses.

Purpose: Nyquist compliance - every task needs an automated verify command, and Wave 0 creates the test scaffolds first.
Output: tests/ directory with conftest.py, test_config.py, test_tortoise_models.py, test_llm_provider.py, test_logging.py.
</objective>

<execution_context>
@$HOME/.claude/get-shit-done/workflows/execute-plan.md
@$HOME/.claude/get-shit-done/templates/summary.md
</execution_context>

<context>
@.planning/PROJECT.md
@.planning/ROADMAP.md
@.planning/STATE.md
@.planning/phases/01-foundation/01-VALIDATION.md
@.planning/phases/01-foundation/01-CONTEXT.md
@.planning/phases/01-foundation/01-RESEARCH.md
@.planning/codebase/CONVENTIONS.md

<interfaces>
<!-- Test patterns from user CLAUDE.md and RESEARCH.md -->

Test file naming: test_<module_name>.py
Test function naming: test_<scenario>_<expected_result>()
Fixture pattern: pytest-asyncio with auto mode

From pyproject.toml (Plan 01 will add):
```toml
[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
```
</interfaces>
</context>

<tasks>

<task type="auto">
  <name>Task 1: Create tests/conftest.py with shared fixtures</name>
  <files>backend/tests/conftest.py</files>
  <action>
    Create backend/tests/conftest.py with Tortoise ORM test fixtures and Settings fixture:

    ```python
    """Shared pytest fixtures for TCM-GraphRAG backend tests."""

    import pytest
    from pytest_asyncio import fixture
    from tortoise import Tortoise
    from app.core.config import Settings

    @fixture
    async def tortoise_session():
        """Initialize Tortoise ORM for tests with in-memory or test database."""
        # Use test database configuration
        test_config = {
            "connections": {
                "default": "mysql://root:root@127.0.0.1:3306/tcm_rag_test"
            },
            "apps": {
                "models": {
                    "models": ["app.models.user", "app.models.drug", "app.models.history"],
                    "default_connection": "default",
                }
            }
        }
        await Tortoise.init(config=test_config)
        await Tortoise.generate_schemas(safe=True)
        yield
        await Tortoise.close_connections()

    @fixture
    def test_settings():
        """Provide test Settings instance with defaults."""
        return Settings(
            DB_HOST="127.0.0.1",
            DB_PORT=3306,
            DB_USER="root",
            DB_PASSWORD="root",
            DB_NAME="tcm_rag_test",
            SECRET_KEY="test-secret-key",
            NEO4J_URI="neo4j://localhost:7687",
            NEO4J_USER="neo4j",
            NEO4J_PASSWORD="tcm_password_123",
            LLM_PROVIDER="qwen",
            LLM_API_KEY="sk-test-key",
            LOG_FORMAT="text"
        )
    ```

    Note: This creates the fixture scaffold. Actual test database setup may need adjustment based on test environment.
  </action>
  <verify>
    <automated>ls backend/tests/conftest.py 2>/dev/null | grep -q "conftest.py"</automated>
  </verify>
  <done>
    - File backend/tests/conftest.py exists
    - Contains tortoise_session fixture
    - Contains test_settings fixture
    - pytest can import the fixtures
  </done>
</task>

<task type="auto">
  <name>Task 2: Create test stub files for Settings, Models, LLM, Logging</name>
  <files>backend/tests/test_config.py, backend/tests/test_tortoise_models.py, backend/tests/test_llm_provider.py, backend/tests/test_logging.py</files>
  <action>
    Create minimal test stub files that pass. Actual test logic added during implementation.

    **backend/tests/test_config.py:**
    ```python
    """Tests for Settings configuration class."""

    import pytest

    def test_settings_exists():
        """Verify Settings class can be imported."""
        from app.core.config import Settings
        assert Settings is not None

    def test_settings_neo4j_defaults():
        """Verify Neo4j default values."""
        from app.core.config import Settings
        s = Settings()
        assert s.NEO4J_URI == "neo4j://localhost:7687"
        assert s.NEO4J_USER == "neo4j"
        assert s.NEO4J_PASSWORD == "tcm_password_123"

    def test_settings_llm_defaults():
        """Verify LLM default values."""
        from app.core.config import Settings
        s = Settings()
        assert s.LLM_PROVIDER == "qwen"
        assert s.LOG_FORMAT == "text"

    def test_settings_database_url_format():
        """Verify DATABASE_URL returns mysql:// format."""
        from app.core.config import Settings
        s = Settings(DB_USER="root", DB_PASSWORD="pass", DB_HOST="localhost", DB_PORT=3306, DB_NAME="test")
        assert s.DATABASE_URL.startswith("mysql://")
        assert "mysql+aiomysql://" not in s.DATABASE_URL
    ```

    **backend/tests/test_tortoise_models.py:**
    ```python
    """Tests for Tortoise ORM models."""

    import pytest

    def test_user_model_exists():
        """Verify User model can be imported."""
        from app.models.user import User
        assert User is not None

    def test_drug_model_exists():
        """Verify Drug model can be imported."""
        from app.models.drug import Drug
        assert Drug is not None

    def test_chat_history_model_exists():
        """Verify ChatHistory model can be imported."""
        from app.models.history import ChatHistory
        assert ChatHistory is not None

    @pytest.mark.asyncio
    async def test_user_model_fields():
        """Verify User model has expected fields."""
        from app.models.user import User
        from tortoise import fields
        # Check field types exist on model class
        assert hasattr(User, "id")
        assert hasattr(User, "username")
        assert hasattr(User, "email")
        assert hasattr(User, "hashed_password")
        assert hasattr(User, "gender")
        assert hasattr(User, "constitutions")
    ```

    **backend/tests/test_llm_provider.py:**
    ```python
    """Tests for LLMService abstraction layer."""

    import pytest

    def test_llm_service_exists():
        """Verify LLMService can be imported."""
        from app.services.llm import LLMService
        assert LLMService is not None

    def test_llm_service_provider_configs():
        """Verify PROVIDER_CONFIGS contains expected providers."""
        from app.services.llm import LLMService
        assert "qwen" in LLMService.PROVIDER_CONFIGS
        assert "glm" in LLMService.PROVIDER_CONFIGS
        assert "deepseek" in LLMService.PROVIDER_CONFIGS

    def test_llm_service_singleton():
        """Verify llm_service singleton is exported."""
        from app.services.llm import llm_service
        assert llm_service is not None
        assert isinstance(llm_service, LLMService)

    def test_no_dashscope_imports():
        """Verify no dashscope direct imports in llm.py."""
        import ast
        with open("app/services/llm.py", "r") as f:
            tree = ast.parse(f.read())
        imports = [node.names[0].name for node in ast.walk(tree) if isinstance(node, ast.Import)]
        from_imports = [node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom) and node.module]
        all_imports = imports + from_imports
        assert "dashscope" not in all_imports
    ```

    **backend/tests/test_logging.py:**
    ```python
    """Tests for structured logging configuration."""

    import pytest

    def test_logging_module_exists():
        """Verify logging module can be imported."""
        from app.core.logging import setup_logging, get_logger
        assert setup_logging is not None
        assert get_logger is not None

    def test_setup_logging_text_mode():
        """Verify setup_logging accepts text mode."""
        from app.core.logging import setup_logging
        import logging
        setup_logging("text")
        logger = logging.getLogger("test")
        assert logger is not None

    def test_setup_logging_json_mode():
        """Verify setup_logging accepts json mode."""
        from app.core.logging import setup_logging
        import logging
        setup_logging("json")
        logger = logging.getLogger("test")
        assert logger is not None

    def test_get_logger_returns_logger():
        """Verify get_logger returns Logger instance."""
        from app.core.logging import get_logger
        import logging
        logger = get_logger("test_module")
        assert isinstance(logger, logging.Logger)
    ```
  </action>
  <verify>
    <automated>ls backend/tests/test_config.py backend/tests/test_tortoise_models.py backend/tests/test_llm_provider.py backend/tests/test_logging.py 2>/dev/null | wc -l | grep -q "4"</automated>
  </verify>
  <done>
    - backend/tests/test_config.py exists with 4 test functions
    - backend/tests/test_tortoise_models.py exists with 4 test functions
    - backend/tests/test_llm_provider.py exists with 4 test functions
    - backend/tests/test_logging.py exists with 4 test functions
    - All test files use correct naming pattern (test_<module>.py)
  </done>
</task>

</tasks>

<verification>
After both tasks complete (requires pyproject.toml with pytest from Plan 01):
1. After Plan 01 completes: `cd backend && uv run pytest tests/ -x -q` - must pass
2. `ls backend/tests/*.py` - must show 5 files (conftest + 4 test files)
3. `grep -r "def test_" backend/tests/*.py | wc -l` - must show at least 16 test functions
</verification>

<success_criteria>
- [ ] backend/tests/conftest.py exists with tortoise_session and test_settings fixtures
- [ ] backend/tests/test_config.py exists with Settings tests
- [ ] backend/tests/test_tortoise_models.py exists with model tests
- [ ] backend/tests/test_llm_provider.py exists with LLMService tests
- [ ] backend/tests/test_logging.py exists with logging tests
- [ ] After Plan 01 completes: pytest runs without import errors
</success_criteria>

<output>
After completion, create `.planning/phases/01-foundation/01-00-SUMMARY.md`
</output>