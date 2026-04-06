"""Settings 配置类测试。"""


def test_settings_exists():
    """验证 Settings 类可正常导入。"""
    from app.core.config import Settings

    assert Settings is not None


def test_settings_neo4j_defaults():
    """验证 Neo4j 默认值。"""
    from app.core.config import Settings

    s = Settings()
    assert s.NEO4J_URI == "neo4j://localhost:7687"
    assert s.NEO4J_USER == "neo4j"
    assert s.NEO4J_PASSWORD == "tcm_password_123"


def test_settings_llm_defaults():
    """验证 LLM 默认值。"""
    from app.core.config import Settings

    s = Settings()
    assert s.LLM_PROVIDER == "qwen"
    assert s.LOG_FORMAT == "text"


def test_settings_database_url_format():
    """验证 DATABASE_URL 返回 mysql:// 格式。"""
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
