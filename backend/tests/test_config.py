"""Tests for Settings configuration class."""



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

    s = Settings(
        DB_USER="root",
        DB_PASSWORD="pass",
        DB_HOST="localhost",
        DB_PORT=3306,
        DB_NAME="test",
    )
    assert s.DATABASE_URL.startswith("mysql://")
    assert "mysql+aiomysql://" not in s.DATABASE_URL
