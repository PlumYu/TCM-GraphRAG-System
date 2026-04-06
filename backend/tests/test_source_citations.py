"""Tests for source citation model and SSE event (STAB-01)."""

from app.api.sse_events import SSEEventType, sse_event
from app.tools.responses import (
    ConflictCheckResponse,
    DrugDetailResponse,
    HybridSearchResponse,
    HybridSearchResult,
    SourceCitation,
)


def test_source_citation_model_valid():
    """Create a SourceCitation with all fields, verify serialization."""
    citation = SourceCitation(
        source_type="graph",
        source_name="知识图谱",
        entry_name="人参",
        neo4j_id=42,
        collection_name=None,
        relevance_score=0.95,
    )
    data = citation.model_dump()
    assert data["source_type"] == "graph"
    assert data["source_name"] == "知识图谱"
    assert data["entry_name"] == "人参"
    assert data["neo4j_id"] == 42
    assert data["collection_name"] is None
    assert data["relevance_score"] == 0.95


def test_citation_model_optional_fields():
    """SourceCitation with only required fields has None optionals."""
    citation = SourceCitation(
        source_type="vector",
        source_name="向量库(tcm_drugs)",
        entry_name="黄芪",
    )
    assert citation.neo4j_id is None
    assert citation.collection_name is None
    assert citation.relevance_score is None


def test_drug_detail_response_includes_citations():
    """Build DrugDetailResponse with citations, verify field present."""
    citation = SourceCitation(
        source_type="graph",
        source_name="知识图谱",
        entry_name="人参",
        neo4j_id=10,
    )
    response = DrugDetailResponse(
        neo4j_id=10,
        name="人参",
        ingredients=["人参皂苷"],
        symptoms=["气虚"],
        citations=[citation],
    )
    assert len(response.citations) == 1
    assert response.citations[0].entry_name == "人参"
    assert response.citations[0].source_type == "graph"

    # Verify serialization includes citations
    data = response.model_dump()
    assert "citations" in data
    assert len(data["citations"]) == 1


def test_hybrid_search_response_includes_citations():
    """Build HybridSearchResponse with citations, verify."""
    result = HybridSearchResult(
        neo4j_id=5,
        name="黄芪",
        source="vector",
        vector_score=0.88,
        rrf_score=0.65,
    )
    citation = SourceCitation(
        source_type="vector",
        source_name="向量库",
        entry_name="黄芪",
        collection_name="tcm_drugs",
        relevance_score=0.65,
    )
    response = HybridSearchResponse(
        query="补气的药",
        results=[result],
        vector_count=1,
        graph_count=0,
        merged_count=1,
        citations=[citation],
    )
    assert len(response.citations) == 1
    assert response.citations[0].collection_name == "tcm_drugs"

    data = response.model_dump()
    assert "citations" in data
    assert data["citations"][0]["relevance_score"] == 0.65


def test_conflict_check_response_includes_citations():
    """Build ConflictCheckResponse with citations, verify."""
    citation = SourceCitation(
        source_type="graph",
        source_name="知识图谱",
        entry_name="人参 - 藜芦",
    )
    response = ConflictCheckResponse(
        has_conflicts=True,
        conflicts=[],
        checked_drugs=["人参", "藜芦"],
        citations=[citation],
    )
    assert len(response.citations) == 1
    assert response.citations[0].entry_name == "人参 - 藜芦"


def test_sse_sources_event_format():
    """Call sse_event(SSEEventType.SOURCES, {...}), verify output format."""
    citations_data = [
        {
            "source_type": "graph",
            "source_name": "知识图谱",
            "entry_name": "人参",
            "neo4j_id": 42,
        },
        {
            "source_type": "vector",
            "source_name": "向量库",
            "entry_name": "黄芪",
            "relevance_score": 0.85,
        },
    ]
    result = sse_event(SSEEventType.SOURCES, {"citations": citations_data})

    # Must start with "data: " and end with double newline
    assert result.startswith("data: ")
    assert result.endswith("\n\n")

    # Parse the JSON payload
    import json

    payload = json.loads(result.replace("data: ", "", 1).strip())
    assert payload["type"] == "sources"
    assert "citations" in payload["data"]
    assert len(payload["data"]["citations"]) == 2


def test_drug_detail_response_default_empty_citations():
    """DrugDetailResponse with no citations should default to empty list."""
    response = DrugDetailResponse(
        neo4j_id=-1,
        name="未知药",
    )
    assert response.citations == []
