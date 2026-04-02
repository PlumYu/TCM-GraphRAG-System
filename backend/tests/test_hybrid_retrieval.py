"""Tests for hybrid retrieval and RRF algorithm (RETR-03)."""

import pytest

from app.services.rrf import RRF_K, reciprocal_rank_fusion


@pytest.mark.unit
def test_rrf_merges_vector_and_graph():
    """RETR-03: RRF correctly merges two ranking lists."""
    vector_results = [
        {"id": 1, "score": 0.9, "payload": {"neo4j_id": 100, "name": "人参"}},
        {"id": 2, "score": 0.8, "payload": {"neo4j_id": 101, "name": "黄芪"}},
    ]
    graph_results = [
        {"neo4j_id": 100, "name": "人参"},
        {"neo4j_id": 102, "name": "当归"},
    ]

    merged = reciprocal_rank_fusion(vector_results, graph_results, k=60)

    # Verify all documents present
    assert 100 in merged  # In both
    assert 101 in merged  # Only vector
    assert 102 in merged  # Only graph

    # Verify source annotation
    assert merged[100]["source"] == "both"
    assert merged[101]["source"] == "vector"
    assert merged[102]["source"] == "graph"

    # Verify RRF scores
    # Doc 100: rank 1 in vector + rank 1 in graph
    expected_score_100 = 1 / (RRF_K + 1) + 1 / (RRF_K + 1)
    assert abs(merged[100]["rrf_score"] - expected_score_100) < 0.001

    # Doc 101: rank 2 in vector only
    expected_score_101 = 1 / (RRF_K + 2)
    assert abs(merged[101]["rrf_score"] - expected_score_101) < 0.001


@pytest.mark.unit
def test_rrf_score_for_document_in_both_sources():
    """Document appearing in both sources gets higher combined score."""
    vector_results = [
        {"id": 1, "score": 0.9, "payload": {"neo4j_id": 100, "name": "人参"}},
    ]
    graph_results = [
        {"neo4j_id": 100, "name": "人参"},
    ]
    only_vector_results = [
        {"id": 2, "score": 0.8, "payload": {"neo4j_id": 101, "name": "黄芪"}},
    ]

    merged_both = reciprocal_rank_fusion(vector_results, graph_results)
    merged_single = reciprocal_rank_fusion(only_vector_results, [])

    # Document in both sources should have higher score than single source
    score_both = merged_both[100]["rrf_score"]
    score_single = merged_single[101]["rrf_score"]

    assert score_both > score_single


@pytest.mark.unit
def test_rrf_sorted_by_score_descending():
    """Results are sorted by RRF score (highest first)."""
    vector_results = [
        {"id": 1, "score": 0.9, "payload": {"neo4j_id": 100, "name": "人参"}},
        {"id": 2, "score": 0.8, "payload": {"neo4j_id": 101, "name": "黄芪"}},
        {"id": 3, "score": 0.7, "payload": {"neo4j_id": 102, "name": "当归"}},
    ]
    graph_results = [
        {"neo4j_id": 100, "name": "人参"},  # Also in vector, rank 1
        {"neo4j_id": 103, "name": "白术"},  # Only in graph
    ]

    merged = reciprocal_rank_fusion(vector_results, graph_results)

    # Sort by RRF score
    sorted_ids = sorted(
        merged.keys(), key=lambda x: merged[x]["rrf_score"], reverse=True
    )

    # Doc 100 (in both) should be first
    assert sorted_ids[0] == 100

    # Verify descending order
    scores = [merged[id]["rrf_score"] for id in sorted_ids]
    assert scores == sorted(scores, reverse=True)


@pytest.mark.unit
def test_rrf_source_annotation():
    """D-04: Source annotation correctly identifies vector/graph/both."""
    vector_results = [
        {"id": 1, "score": 0.9, "payload": {"neo4j_id": 100, "name": "人参"}},
        {"id": 2, "score": 0.8, "payload": {"neo4j_id": 101, "name": "黄芪"}},
    ]
    graph_results = [
        {"neo4j_id": 100, "name": "人参"},
        {"neo4j_id": 102, "name": "当归"},
    ]

    merged = reciprocal_rank_fusion(vector_results, graph_results)

    assert merged[100]["source"] == "both"
    assert merged[101]["source"] == "vector"
    assert merged[102]["source"] == "graph"


@pytest.mark.unit
def test_rrf_empty_inputs():
    """Empty inputs produce empty output."""
    merged = reciprocal_rank_fusion([], [])
    assert merged == {}

    merged_vector_only = reciprocal_rank_fusion(
        [{"id": 1, "score": 0.9, "payload": {"neo4j_id": 100, "name": "人参"}}],
        [],
    )
    assert len(merged_vector_only) == 1
    assert merged_vector_only[100]["source"] == "vector"

    merged_graph_only = reciprocal_rank_fusion(
        [],
        [{"neo4j_id": 100, "name": "人参"}],
    )
    assert len(merged_graph_only) == 1
    assert merged_graph_only[100]["source"] == "graph"


@pytest.mark.unit
def test_rrf_k_parameter():
    """RRF uses configurable k parameter."""
    vector_results = [
        {"id": 1, "score": 0.9, "payload": {"neo4j_id": 100, "name": "人参"}},
    ]

    # Test with different k values
    merged_k60 = reciprocal_rank_fusion(vector_results, [], k=60)
    merged_k10 = reciprocal_rank_fusion(vector_results, [], k=10)

    # Lower k should produce higher scores (stronger rank influence)
    assert merged_k10[100]["rrf_score"] > merged_k60[100]["rrf_score"]
