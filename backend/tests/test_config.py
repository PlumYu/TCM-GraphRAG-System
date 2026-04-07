"""Settings 配置类测试。"""

import os

import pytest
from pydantic import ValidationError


def test_settings_exists():
    """验证 Settings 类可正常导入。"""
    from app.core.config import Settings

    assert Settings is not None


def test_settings_neo4j_uri_and_user_defaults():
    """验证 Neo4j URI 和 User 默认值（无 .env 干扰）。"""
    from app.core.config import Settings

    # 构造 Settings 时显式提供必填字段，不使用 .env
    s = Settings(
        _env_file=None,
        DB_HOST="localhost",
        DB_PORT=3306,
        DB_USER="root",
        DB_PASSWORD="root",
        DB_NAME="test",
        SECRET_KEY="key",
        LLM_API_KEY="sk-test",
        NEO4J_PASSWORD="test",
    )
    assert s.NEO4J_URI == "neo4j://localhost:7687"
    assert s.NEO4J_USER == "neo4j"


def test_settings_neo4j_password_required():
    """验证 NEO4J_PASSWORD 为必填字段，缺失时抛出 ValidationError。"""
    from app.core.config import Settings

    env_backup = os.environ.pop("NEO4J_PASSWORD", None)
    try:
        with pytest.raises(ValidationError):
            Settings(
                _env_file=None,
                DB_HOST="localhost",
                DB_PORT=3306,
                DB_USER="root",
                DB_PASSWORD="root",
                DB_NAME="test",
                SECRET_KEY="key",
                LLM_API_KEY="sk-test",
            )
    finally:
        if env_backup is not None:
            os.environ["NEO4J_PASSWORD"] = env_backup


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


def test_settings_cors_origins_default():
    """验证 CORS_ORIGINS 默认值和解析。"""
    from app.core.config import Settings

    s = Settings()
    assert s.CORS_ORIGINS == "http://localhost:5173"
    assert s.cors_origins_list == ["http://localhost:5173"]


def test_settings_cors_origins_multiple():
    """验证多个 CORS origin 解析。"""
    from app.core.config import Settings

    s = Settings(CORS_ORIGINS="http://localhost:5173, http://localhost:3000")
    assert s.cors_origins_list == ["http://localhost:5173", "http://localhost:3000"]


def test_settings_access_token_expire_hours_default():
    """验证 ACCESS_TOKEN_EXPIRE_HOURS 默认值。"""
    from app.core.config import Settings

    s = Settings()
    assert s.ACCESS_TOKEN_EXPIRE_HOURS == 24
