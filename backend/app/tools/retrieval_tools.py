"""Retrieval tools for TCM agent (TOOL-05)."""

import logging

from langchain_core.tools import tool

from app.services.hybrid_retrieval import hybrid_retrieval
from app.tools.responses import HybridSearchResponse

logger = logging.getLogger(__name__)


@tool
async def retrieve_hybrid(
    query: str,
    collection_name: str = "tcm_drugs",
) -> HybridSearchResponse:
    """Perform hybrid retrieval combining vector and graph search via RRF fusion.

    Searches both Qdrant vector index and Neo4j knowledge graph, merges results
    using Reciprocal Rank Fusion (RRF), and returns ranked results with source
    annotation.

    Args:
        query: Query text (e.g., "补气的药", "健脾")
        collection_name: Qdrant collection to search (default: "tcm_drugs")

    Returns:
        HybridSearchResponse with RRF-ranked results, source annotation per result.
        Per D-03, returns empty results list (not None) if no matches.
    """
    response = await hybrid_retrieval.hybrid_retrieve(
        query=query,
        collection_name=collection_name,
    )

    logger.info(
        "Hybrid retrieval tool completed",
        extra={
            "query": query,
            "merged_count": response.merged_count,
            "vector_count": response.vector_count,
            "graph_count": response.graph_count,
        },
    )

    return response
