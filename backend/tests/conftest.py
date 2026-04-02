"""Shared pytest fixtures for TCM-GraphRAG backend tests."""

import sys
from unittest.mock import MagicMock

# Mock VectorService before any imports to avoid CUDA initialization
mock_vector_service_module = MagicMock()
sys.modules["app.services.vector_service"] = mock_vector_service_module

from pytest_asyncio import fixture
from tortoise import Tortoise

from app.core.config import Settings

# Import mock fixtures for service testing
from tests.fixtures.mock_services import (  # noqa: F401
    mock_graph_service,
    mock_user,
    mock_vector_service,
)


@fixture
async def tortoise_session():
    """Initialize Tortoise ORM for tests with in-memory or test database."""
    # Use test database configuration
    test_config = {
        "connections": {"default": "mysql://root:root@127.0.0.1:3306/tcm_rag_test"},
        "apps": {
            "models": {
                "models": ["app.models.user", "app.models.drug", "app.models.history"],
                "default_connection": "default",
            }
        },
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
        LOG_FORMAT="text",
    )
