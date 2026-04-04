"""Hybrid retrieval service combining vector and graph search via RRF fusion."""

import logging
from typing import TYPE_CHECKING

from app.services.rrf import reciprocal_rank_fusion
from app.tools.responses import HybridSearchResponse, HybridSearchResult

if TYPE_CHECKING:
    from app.services.graph_service import TCMGraphService
    from app.services.vector_service import VectorService

logger = logging.getLogger(__name__)


class HybridRetrievalService:
    """Service for hybrid vector+graph retrieval."""

    def __init__(
        self,
        vector_service: "VectorService",
        graph_service: "TCMGraphService",
    ) -> None:
        # D-01: Constructor injection, no module-level singleton
        self.vector_service = vector_service
        self.graph_service = graph_service

    async def hybrid_retrieve(
        self,
        query: str,
        collection_name: str = "tcm_drugs",
        vector_limit: int = 10,
        graph_limit: int = 10,
    ) -> HybridSearchResponse:
        """Perform hybrid retrieval combining vector and graph search.

        Args:
            query: Query text (e.g., "补气的药")
            collection_name: Qdrant collection to search
            vector_limit: Max results from vector search
            graph_limit: Max results from graph search

        Returns:
            HybridSearchResponse with RRF-ranked merged results.
        """
        # Step 1: Vector search
        vector_results = self.vector_service.search(
            collection_name=collection_name,
            query=query,
            limit=vector_limit,
        )
        logger.info(
            "Vector search completed",
            extra={"query": query, "count": len(vector_results)},
        )

        # Step 2: Graph search (symptom-based drug lookup)
        # Note: Graph search is text-based, not semantic
        graph_results_raw = self.graph_service.find_drugs_by_symptom(query)
        # Convert to result format with real neo4j_id from Cypher query
        graph_results = [
            {
                "neo4j_id": item["neo4j_id"],
                "name": item["drug_name"],
                "graph_score": 0.5,
            }
            for item in graph_results_raw[:graph_limit]
        ]
        logger.info(
            "Graph search completed",
            extra={"query": query, "count": len(graph_results)},
        )

        # Step 3: RRF fusion
        merged = reciprocal_rank_fusion(vector_results, graph_results)

        # Step 4: Sort by RRF score and build results
        sorted_ids = sorted(
            merged.keys(), key=lambda x: merged[x]["rrf_score"], reverse=True
        )

        results = []
        for doc_id in sorted_ids:
            data = merged[doc_id]
            results.append(
                HybridSearchResult(
                    neo4j_id=data["neo4j_id"],
                    name=data["name"],
                    source=data["source"],
                    vector_score=data["vector_score"],
                    graph_score=data["graph_score"],
                    rrf_score=data["rrf_score"],
                )
            )

        logger.info(
            "Hybrid retrieval completed",
            extra={
                "query": query,
                "vector_count": len(vector_results),
                "graph_count": len(graph_results),
                "merged_count": len(results),
            },
        )

        return HybridSearchResponse(
            query=query,
            results=results,
            vector_count=len(vector_results),
            graph_count=len(graph_results),
            merged_count=len(results),
        )
