"""Tests proving DI isolation works (D-01).

These tests verify that:
1. Tool modules can be imported without real infrastructure
2. Service registry properly provides mock services
3. Missing services raise RuntimeError with helpful message
"""

import pytest

from app.tools.registry import _service_registry, get_service, register_services


def test_tools_import_without_infrastructure():
    """Import tool modules without triggering real DB/GPU connections."""
    # These imports should succeed because tools use get_service() lazily,
    # not module-level singleton imports
    from app.tools.drug_tools import (
        check_drug_conflicts,
        search_drug_by_name,
        search_drugs_by_symptom,
    )
    from app.tools.retrieval_tools import retrieve_hybrid
    from app.tools.user_tools import get_constitution_profile

    # Verify tools are callable
    assert callable(search_drug_by_name.invoke)
    assert callable(search_drugs_by_symptom.invoke)
    assert callable(check_drug_conflicts.invoke)
    assert callable(get_constitution_profile.invoke)
    assert callable(retrieve_hybrid.invoke)


def test_service_registry_populated(mock_service_registry):
    """Service registry returns the mock when queried."""
    graph_service = get_service("graph_service")
    assert graph_service is mock_service_registry["graph_service"]

    llm_service = get_service("llm_service")
    assert llm_service is mock_service_registry["llm_service"]

    hybrid = get_service("hybrid_retrieval")
    assert hybrid is mock_service_registry["hybrid_retrieval"]

    memory = get_service("memory_service")
    assert memory is mock_service_registry["memory_service"]

    vector = get_service("vector_service")
    assert vector is mock_service_registry["vector_service"]


def test_service_registry_raises_on_missing():
    """Requesting a non-existent service raises RuntimeError."""
    with pytest.raises(RuntimeError, match="Service 'nonexistent' not registered"):
        get_service("nonexistent")


def test_register_services_updates_registry():
    """register_services() adds entries to the registry."""
    from unittest.mock import MagicMock

    test_service = MagicMock()
    register_services({"test_service": test_service})

    assert get_service("test_service") is test_service

    # Cleanup: remove test entry
    _service_registry.pop("test_service", None)


def test_agent_graph_imports_without_singletons():
    """Agent graph module can be imported without singleton instantiation."""
    from app.agent.graph import build_react_agent_graph

    # Verify the function exists and is callable
    assert callable(build_react_agent_graph)


def test_agent_nodes_import_without_singletons():
    """Agent node functions can be imported without singleton instantiation."""
    from app.agent.nodes import (
        agent_node,
        conflict_guard_node,
        should_continue,
        triage_node,
        update_state_after_tools,
    )

    assert callable(triage_node)
    assert callable(agent_node)
    assert callable(should_continue)
    assert callable(conflict_guard_node)
    assert callable(update_state_after_tools)
