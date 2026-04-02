"""Tests for tool registry (TOOL-06)."""

import pytest

from app.tools import ALL_TOOLS
from app.tools.drug_tools import (
    check_drug_conflicts,
    search_drug_by_name,
    search_drugs_by_symptom,
)
from app.tools.retrieval_tools import retrieve_hybrid
from app.tools.user_tools import get_constitution_profile


@pytest.mark.unit
def test_all_tools_registered():
    """TOOL-06: ALL_TOOLS contains all 5 tool functions."""
    assert len(ALL_TOOLS) == 5


@pytest.mark.unit
def test_all_tools_contains_expected_tools():
    """TOOL-06: Registry contains each expected tool."""
    expected_tools = [
        search_drug_by_name,
        search_drugs_by_symptom,
        check_drug_conflicts,
        get_constitution_profile,
        retrieve_hybrid,
    ]

    for tool in expected_tools:
        assert tool in ALL_TOOLS


@pytest.mark.unit
def test_all_tools_are_callable():
    """All items in ALL_TOOLS are callable tool functions."""
    for tool in ALL_TOOLS:
        # LangChain tools have .invoke method
        assert hasattr(tool, "invoke") or callable(tool)


@pytest.mark.unit
def test_all_tools_have_names():
    """LangChain @tool decorated functions have .name attribute."""
    for tool in ALL_TOOLS:
        # LangChain StructuredTool has .name
        assert hasattr(tool, "name")


@pytest.mark.unit
def test_registry_import_succeeds():
    """Registry can be imported for Agent binding."""
    from app.tools import ALL_TOOLS as imported_tools

    assert imported_tools is not None
    assert len(imported_tools) == 5


@pytest.mark.unit
def test_tool_order_matches_requirement_sequence():
    """Tools are ordered TOOL-01 to TOOL-05."""
    expected_order = [
        search_drug_by_name,  # TOOL-01
        search_drugs_by_symptom,  # TOOL-02
        check_drug_conflicts,  # TOOL-03
        get_constitution_profile,  # TOOL-04
        retrieve_hybrid,  # TOOL-05
    ]

    assert ALL_TOOLS == expected_order
