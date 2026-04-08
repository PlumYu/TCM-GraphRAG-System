"""Tests for reasoning path and formula recommendation tools (GRPH-01, GRPH-02)."""

from unittest.mock import AsyncMock  # noqa: F401

import pytest

from app.tools.registry import register_services
from app.tools.responses import (
    FormulaRecommendationResponse,
    ReasoningPathResponse,
)
from app.tools.retrieval_tools import find_formulas, get_reasoning_path


@pytest.fixture
def mock_graph():
    """Mock TCMGraphService via service registry for isolated testing."""
    mock = AsyncMock()
    register_services({"graph_service": mock})
    return mock


@pytest.mark.unit
@pytest.mark.asyncio
async def test_get_reasoning_path_returns_response_with_entries(mock_graph):
    """GRPH-01: get_reasoning_path returns ReasoningPathResponse with path entries."""
    mock_graph.get_reasoning_path.return_value = [
        {
            "symptom": "气短",
            "syndrome_type": "气虚证",
            "treatment_method": "补气法",
            "formula": "四君子汤",
            "drugs": ["人参", "白术", "茯苓", "甘草"],
        },
    ]

    result = await get_reasoning_path.ainvoke({"symptom": "气虚"})

    assert isinstance(result, ReasoningPathResponse)
    assert result.symptom_query == "气虚"
    assert len(result.paths) == 1
    assert result.paths[0].symptom == "气短"
    assert result.paths[0].syndrome_type == "气虚证"
    assert result.paths[0].treatment_method == "补气法"
    assert result.paths[0].formula == "四君子汤"
    assert result.paths[0].drugs == ["人参", "白术", "茯苓", "甘草"]
    assert result.source == "graph"
    assert len(result.citations) == 1


@pytest.mark.unit
@pytest.mark.asyncio
async def test_get_reasoning_path_empty_returns_empty_paths(mock_graph):
    """GRPH-01: get_reasoning_path with no results returns empty paths list."""
    mock_graph.get_reasoning_path.return_value = []

    result = await get_reasoning_path.ainvoke({"symptom": "nonexistent"})

    assert isinstance(result, ReasoningPathResponse)
    assert result.symptom_query == "nonexistent"
    assert result.paths == []
    assert result.citations == []


@pytest.mark.unit
@pytest.mark.asyncio
async def test_find_formulas_returns_response_with_entries(mock_graph):
    """GRPH-02: find_formulas returns FormulaRecommendationResponse with formula entries."""
    mock_graph.find_formulas_by_symptoms.return_value = [
        {
            "formula": "四君子汤",
            "description": "补气健脾的基础方",
            "syndrome_type": "气虚证",
            "drugs": ["人参", "白术", "茯苓", "甘草"],
        },
    ]

    result = await find_formulas.ainvoke({"symptoms": ["气虚", "乏力"]})

    assert isinstance(result, FormulaRecommendationResponse)
    assert result.symptoms == ["气虚", "乏力"]
    assert result.constitution is None
    assert len(result.formulas) == 1
    assert result.formulas[0].name == "四君子汤"
    assert result.formulas[0].description == "补气健脾的基础方"
    assert result.formulas[0].syndrome_type == "气虚证"
    assert result.formulas[0].drugs == ["人参", "白术", "茯苓", "甘草"]
    assert result.source == "graph"
    assert len(result.citations) == 1


@pytest.mark.unit
@pytest.mark.asyncio
async def test_find_formulas_passes_constitution_to_service(mock_graph):
    """GRPH-02: find_formulas with constitution parameter passes it to graph_service."""
    mock_graph.find_formulas_by_symptoms.return_value = []

    result = await find_formulas.ainvoke(
        {"symptoms": ["气虚"], "constitution": "阳虚质"}
    )

    assert isinstance(result, FormulaRecommendationResponse)
    assert result.constitution == "阳虚质"
    mock_graph.find_formulas_by_symptoms.assert_called_once_with(["气虚"], "阳虚质")


@pytest.mark.unit
@pytest.mark.asyncio
async def test_find_formulas_empty_symptoms_returns_empty(mock_graph):
    """GRPH-02: find_formulas with empty symptoms returns empty formulas list."""
    mock_graph.find_formulas_by_symptoms.return_value = []

    result = await find_formulas.ainvoke({"symptoms": []})

    assert isinstance(result, FormulaRecommendationResponse)
    assert result.symptoms == []
    assert result.formulas == []
    assert result.citations == []
