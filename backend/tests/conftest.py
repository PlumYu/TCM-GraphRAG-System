"""后端测试共享 fixtures。"""

import sys
from unittest.mock import AsyncMock, MagicMock

import pytest

# Mock heavy modules before any app imports to avoid CUDA/DB initialization
mock_vector_service_module = MagicMock()
sys.modules["app.services.vector_service"] = mock_vector_service_module

from app.core.config import Settings
from app.tools.registry import register_services

# Import mock fixtures for service testing
from tests.fixtures.mock_services import (  # noqa: F401
    mock_graph_service,
    mock_user,
    mock_vector_service,
)


@pytest.fixture(autouse=True)
def mock_service_registry():
    """Populate service registry with mocks for all tests (D-01 DI)."""
    mock_graph = MagicMock()
    mock_vector = MagicMock()
    mock_llm = MagicMock()
    mock_hybrid = AsyncMock()
    mock_memory = MagicMock()

    register_services(
        {
            "graph_service": mock_graph,
            "vector_service": mock_vector,
            "llm_service": mock_llm,
            "hybrid_retrieval": mock_hybrid,
            "memory_service": mock_memory,
        }
    )
    yield {
        "graph_service": mock_graph,
        "vector_service": mock_vector,
        "llm_service": mock_llm,
        "hybrid_retrieval": mock_hybrid,
        "memory_service": mock_memory,
    }


@pytest.fixture
def test_settings():
    """提供具有默认值的测试 Settings 实例。"""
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
