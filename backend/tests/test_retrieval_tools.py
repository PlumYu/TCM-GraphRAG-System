"""Tests for retrieval tools (TOOL-05)."""

from unittest.mock import AsyncMock, patch

import pytest

from app.tools.responses import HybridSearchResponse, HybridSearchResult
from app.tools.retrieval_tools import retrieve_hybrid


@pytest.fixture
def mock_hybrid_service():
    """Mock HybridRetrievalService for isolated testing."""
    with patch("app.tools.retrieval_tools.hybrid_retrieval") as mock:
        yield mock


@pytest.mark.unit
@pytest.mark.asyncio
async def test_retrieve_hybrid_returns_hybrid_search_response(mock_hybrid_service):
    """TOOL-05: Returns HybridSearchResponse with merged results."""
    mock_hybrid_service.hybrid_retrieve = AsyncMock(
        return_value=HybridSearchResponse(
            query="补气",
            results=[
                HybridSearchResult(
                    neo4j_id=100, name="人参", source="both", rrf_score=0.033
                ),
            ],
            vector_count=1,
            graph_count=1,
            merged_count=1,
        )
    )

    result = await retrieve_hybrid.ainvoke({"query": "补气"})

    assert isinstance(result, HybridSearchResponse)
    assert result.query == "补气"
    assert len(result.results) == 1


@pytest.mark.unit
@pytest.mark.asyncio
async def test_retrieve_hybrid_results_have_rrf_score(mock_hybrid_service):
    """RETR-03: Results have rrf_score field from RRF algorithm."""
    mock_hybrid_service.hybrid_retrieve = AsyncMock(
        return_value=HybridSearchResponse(
            query="补气",
            results=[
                HybridSearchResult(
                    neo4j_id=100, name="人参", source="vector", rrf_score=0.016
                ),
                HybridSearchResult(
                    neo4j_id=101, name="黄芪", source="graph", rrf_score=0.015
                ),
            ],
            vector_count=1,
            graph_count=1,
            merged_count=2,
        )
    )

    result = await retrieve_hybrid.ainvoke({"query": "补气"})

    assert len(result.results) == 2
    for r in result.results:
        assert hasattr(r, "rrf_score")
        assert r.rrf_score > 0


@pytest.mark.unit
@pytest.mark.asyncio
async def test_retrieve_hybrid_source_annotation(mock_hybrid_service):
    """D-04: Results have source annotation (vector/graph/both)."""
    mock_hybrid_service.hybrid_retrieve = AsyncMock(
        return_value=HybridSearchResponse(
            query="补气",
            results=[
                HybridSearchResult(
                    neo4j_id=100, name="人参", source="both", rrf_score=0.033
                ),
                HybridSearchResult(
                    neo4j_id=101, name="黄芪", source="vector", rrf_score=0.016
                ),
            ],
            vector_count=1,
            graph_count=1,
            merged_count=2,
        )
    )

    result = await retrieve_hybrid.ainvoke({"query": "补气"})

    sources = [r.source for r in result.results]
    assert "both" in sources
    assert "vector" in sources


@pytest.mark.unit
@pytest.mark.asyncio
async def test_retrieve_hybrid_returns_empty_on_no_matches(mock_hybrid_service):
    """D-03: Returns empty results list (not None) for no matches."""
    mock_hybrid_service.hybrid_retrieve = AsyncMock(
        return_value=HybridSearchResponse(
            query="unknown_query",
            results=[],
            vector_count=0,
            graph_count=0,
            merged_count=0,
        )
    )

    result = await retrieve_hybrid.ainvoke({"query": "unknown_query"})

    assert result is not None
    assert isinstance(result, HybridSearchResponse)
    assert result.results == []
    assert result.merged_count == 0
