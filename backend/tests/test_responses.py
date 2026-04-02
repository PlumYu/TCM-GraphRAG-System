"""Tests for tool response models (RETR-04 validation)."""

import pytest

from app.tools.responses import (
    ConflictCheckResponse,
    ConflictInfo,
    DrugDetailResponse,
    DrugsListResponse,
    DrugSummary,
    HybridSearchResult,
)


@pytest.mark.unit
def test_all_responses_have_neo4j_id():
    """RETR-04: Every response model includes neo4j_id field."""
    # DrugDetailResponse
    drug = DrugDetailResponse(name="人参")
    assert hasattr(drug, "neo4j_id")
    assert isinstance(drug.neo4j_id, int)

    # DrugSummary
    summary = DrugSummary(name="人参")
    assert hasattr(summary, "neo4j_id")

    # HybridSearchResult
    result = HybridSearchResult(name="人参", source="vector", rrf_score=0.5)
    assert hasattr(result, "neo4j_id")


@pytest.mark.unit
def test_drug_detail_response_fields():
    """D-01: DrugDetailResponse has required fields."""
    drug = DrugDetailResponse(
        neo4j_id=123,
        name="人参",
        ingredients=["人参皂苷"],
        symptoms=["气虚", "脾虚"],
    )
    assert drug.name == "人参"
    assert drug.ingredients == ["人参皂苷"]
    assert drug.symptoms == ["气虚", "脾虚"]
    assert drug.source == "graph"


@pytest.mark.unit
def test_conflict_check_response_fields():
    """D-01: ConflictCheckResponse has has_conflicts and conflicts."""
    response = ConflictCheckResponse(
        has_conflicts=True,
        conflicts=[
            ConflictInfo(drugs=("人参", "藜芦"), severity="CRITICAL", reason="十八反")
        ],
        checked_drugs=["人参", "藜芦"],
    )
    assert response.has_conflicts is True
    assert len(response.conflicts) == 1
    assert response.conflicts[0].severity == "CRITICAL"


@pytest.mark.unit
def test_hybrid_search_result_source_annotation():
    """D-04: HybridSearchResult has source field (vector/graph/both)."""
    result_vector = HybridSearchResult(name="人参", source="vector", rrf_score=0.5)
    assert result_vector.source == "vector"

    result_graph = HybridSearchResult(name="人参", source="graph", rrf_score=0.5)
    assert result_graph.source == "graph"

    result_both = HybridSearchResult(name="人参", source="both", rrf_score=0.5)
    assert result_both.source == "both"


@pytest.mark.unit
def test_empty_response_not_none():
    """D-03: Empty responses return model instances, not None."""
    # Empty drug detail
    empty_drug = DrugDetailResponse(neo4j_id=-1, name="unknown")
    assert empty_drug is not None
    assert empty_drug.ingredients == []
    assert empty_drug.symptoms == []

    # Empty conflict check
    empty_conflict = ConflictCheckResponse(has_conflicts=False, checked_drugs=["safe"])
    assert empty_conflict is not None
    assert empty_conflict.conflicts == []

    # Empty drugs list
    empty_list = DrugsListResponse(symptom="unknown")
    assert empty_list is not None
    assert empty_list.drugs == []
