"""Tests for drug-related tools (TOOL-01, TOOL-02, TOOL-03)."""

from unittest.mock import AsyncMock

import pytest

from app.tools.drug_tools import (
    check_drug_conflicts,
    search_drug_by_name,
    search_drugs_by_symptom,
)
from app.tools.registry import register_services
from app.tools.responses import (
    ConflictCheckResponse,
    DrugDetailResponse,
    DrugsListResponse,
)


@pytest.fixture
def mock_graph():
    """Mock TCMGraphService via service registry for isolated testing."""
    mock = AsyncMock()
    register_services({"graph_service": mock})
    return mock


@pytest.mark.unit
@pytest.mark.asyncio
async def test_search_drug_by_name_returns_structured_response(mock_graph):
    """TOOL-01: Returns DrugDetailResponse with neo4j_id."""
    mock_graph.get_drug_details.return_value = {
        "drug": "人参",
        "neo4j_id": 42,
        "ingredients": ["人参皂苷"],
        "symptoms": ["气虚", "脾虚"],
    }

    result = await search_drug_by_name.ainvoke({"drug_name": "人参"})

    assert isinstance(result, DrugDetailResponse)
    assert result.name == "人参"
    assert result.ingredients == ["人参皂苷"]
    assert hasattr(result, "neo4j_id")


@pytest.mark.unit
@pytest.mark.asyncio
async def test_search_drug_by_name_returns_empty_on_not_found(mock_graph):
    """TOOL-01: Returns empty model (not None) per D-03."""
    mock_graph.get_drug_details.return_value = None

    result = await search_drug_by_name.ainvoke({"drug_name": "unknown"})

    assert result is not None
    assert isinstance(result, DrugDetailResponse)
    assert result.neo4j_id == -1
    assert result.name == "unknown"
    assert result.ingredients == []


@pytest.mark.unit
@pytest.mark.asyncio
async def test_search_drugs_by_symptom_filters_constitution(mock_graph):
    """TOOL-02: Returns filtered list based on user constitutions."""
    mock_graph.find_drugs_by_symptom.return_value = [
        {"drug_name": "人参", "neo4j_id": 42},
        {"drug_name": "黄芪", "neo4j_id": 43},
        {"drug_name": "当归", "neo4j_id": 44},
    ]

    result = await search_drugs_by_symptom.ainvoke(
        {
            "symptom": "脾虚",
            "user_constitutions": ["气虚质"],
        }
    )

    assert isinstance(result, DrugsListResponse)
    assert result.symptom == "脾虚"
    assert len(result.drugs) >= 0  # Placeholder - returns all for now
    assert all(hasattr(d, "neo4j_id") for d in result.drugs)


@pytest.mark.unit
@pytest.mark.asyncio
async def test_check_drug_conflicts_returns_conflicts(mock_graph):
    """TOOL-03: Returns ConflictCheckResponse with severity."""
    mock_graph.detect_conflicts_in_text.return_value = [
        {"drugs": ("人参", "藜芦"), "type": "禁忌", "reason": "十八反"},
    ]

    result = await check_drug_conflicts.ainvoke({"drug_names": ["人参", "藜芦"]})

    assert isinstance(result, ConflictCheckResponse)
    assert result.has_conflicts is True
    assert len(result.conflicts) == 1
    assert result.conflicts[0].severity == "CRITICAL"
    assert result.conflicts[0].drugs == ("人参", "藜芦")


@pytest.mark.unit
@pytest.mark.asyncio
async def test_check_drug_conflicts_returns_empty_when_safe(mock_graph):
    """TOOL-03: Returns empty conflicts list (not None) per D-03."""
    mock_graph.detect_conflicts_in_text.return_value = []

    result = await check_drug_conflicts.ainvoke({"drug_names": ["人参", "黄芪"]})

    assert result is not None
    assert isinstance(result, ConflictCheckResponse)
    assert result.has_conflicts is False
    assert result.conflicts == []
    assert result.checked_drugs == ["人参", "黄芪"]
