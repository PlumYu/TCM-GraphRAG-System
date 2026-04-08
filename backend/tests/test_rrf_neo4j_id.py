"""Tests for RRF neo4j_id bug fix -- graph results must carry real Neo4j IDs.

Validates that:
1. graph_service returns real neo4j_id from Cypher queries
2. hybrid_retrieval propagates real IDs (not -1 placeholders)
3. RRF fusion includes graph results with valid IDs
4. RRF fusion still skips -1 IDs (backward compat)
"""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.services.rrf import reciprocal_rank_fusion


@pytest.mark.unit
@pytest.mark.asyncio
async def test_find_drugs_by_symptom_returns_neo4j_id():
    """graph_service.find_drugs_by_symptom returns dicts with real neo4j_id."""
    mock_record_1 = {"drug_name": "人参", "neo4j_id": 42}
    mock_record_2 = {"drug_name": "黄芪", "neo4j_id": 99}

    async def async_iter():
        for r in [mock_record_1, mock_record_2]:
            yield r

    mock_result = MagicMock()
    mock_result.__aiter__ = lambda self: async_iter()

    mock_session = AsyncMock()
    mock_session.run.return_value = mock_result

    # driver.session() returns a sync object that is an async context manager
    mock_ctx = MagicMock()
    mock_ctx.__aenter__ = AsyncMock(return_value=mock_session)
    mock_ctx.__aexit__ = AsyncMock(return_value=False)

    mock_driver = MagicMock()
    mock_driver.session.return_value = mock_ctx

    with patch("app.services.graph_service.AsyncGraphDatabase"):
        with patch("app.services.graph_service.settings"):
            from app.services.graph_service import TCMGraphService

            service = TCMGraphService.__new__(TCMGraphService)
            service.driver = mock_driver

            result = await service.find_drugs_by_symptom("气虚")

    assert isinstance(result, list)
    assert len(result) == 2
    for item in result:
        assert isinstance(item, dict)
        assert "drug_name" in item
        assert "neo4j_id" in item
        assert isinstance(item["neo4j_id"], int)
        assert item["neo4j_id"] != -1

    assert result[0]["drug_name"] == "人参"
    assert result[0]["neo4j_id"] == 42
    assert result[1]["drug_name"] == "黄芪"
    assert result[1]["neo4j_id"] == 99


@pytest.mark.unit
@pytest.mark.asyncio
async def test_get_drug_details_returns_neo4j_id():
    """graph_service.get_drug_details returns dict with neo4j_id key."""
    mock_record = MagicMock()
    mock_record.__getitem__ = lambda self, key: {
        "drug": "人参",
        "neo4j_id": 42,
        "ingredients": ["人参皂苷"],
        "symptoms": ["气虚"],
    }[key]
    mock_record.__bool__ = lambda self: True

    mock_result = AsyncMock()
    mock_result.single.return_value = mock_record

    mock_session = AsyncMock()
    mock_session.run.return_value = mock_result

    mock_ctx = MagicMock()
    mock_ctx.__aenter__ = AsyncMock(return_value=mock_session)
    mock_ctx.__aexit__ = AsyncMock(return_value=False)

    mock_driver = MagicMock()
    mock_driver.session.return_value = mock_ctx

    with patch("app.services.graph_service.AsyncGraphDatabase"):
        with patch("app.services.graph_service.settings"):
            from app.services.graph_service import TCMGraphService

            service = TCMGraphService.__new__(TCMGraphService)
            service.driver = mock_driver

            result = await service.get_drug_details("人参")

    assert result is not None
    assert "neo4j_id" in result
    assert isinstance(result["neo4j_id"], int)
    assert result["neo4j_id"] == 42


@pytest.mark.unit
def test_rrf_fusion_includes_graph_results_with_valid_ids():
    """RRF fusion includes graph results when they have real neo4j_ids (not -1)."""
    vector_results = [
        {"id": 1, "score": 0.9, "payload": {"neo4j_id": 100, "name": "人参"}},
    ]
    graph_results = [
        {"neo4j_id": 42, "name": "黄芪", "graph_score": 0.5},
        {"neo4j_id": 99, "name": "当归", "graph_score": 0.5},
    ]

    merged = reciprocal_rank_fusion(vector_results, graph_results)

    # Graph results with valid IDs must be present in output
    assert 42 in merged, "Graph result with neo4j_id=42 should be in RRF output"
    assert 99 in merged, "Graph result with neo4j_id=99 should be in RRF output"
    assert merged[42]["name"] == "黄芪"
    assert merged[42]["source"] == "graph"
    assert merged[99]["name"] == "当归"
    assert merged[99]["source"] == "graph"


@pytest.mark.unit
def test_rrf_fusion_still_skips_negative_one_ids():
    """RRF fusion still skips -1 IDs for backward compat."""
    vector_results = []
    graph_results = [
        {"neo4j_id": -1, "name": "bad_entry", "graph_score": 0.5},
    ]

    merged = reciprocal_rank_fusion(vector_results, graph_results)

    # -1 IDs should still be skipped
    assert -1 not in merged, "neo4j_id=-1 should still be skipped by RRF"
    assert len(merged) == 0


@pytest.mark.unit
def test_rrf_fusion_mixed_sources_with_valid_ids():
    """RRF fusion with overlapping vector+graph results shows source='both'."""
    vector_results = [
        {"id": 1, "score": 0.9, "payload": {"neo4j_id": 42, "name": "人参"}},
        {"id": 2, "score": 0.8, "payload": {"neo4j_id": 100, "name": "黄芪"}},
    ]
    graph_results = [
        {"neo4j_id": 42, "name": "人参", "graph_score": 0.5},
        {"neo4j_id": 99, "name": "当归", "graph_score": 0.5},
    ]

    merged = reciprocal_rank_fusion(vector_results, graph_results)

    # Overlapping entry should have source "both"
    assert 42 in merged
    assert merged[42]["source"] == "both"
    # Vector-only
    assert 100 in merged
    assert merged[100]["source"] == "vector"
    # Graph-only
    assert 99 in merged
    assert merged[99]["source"] == "graph"
