"""Hybrid retrieval service combining vector and graph search via RRF fusion."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from app.services.rrf import reciprocal_rank_fusion
from app.tools.responses import HybridSearchResponse, HybridSearchResult

if TYPE_CHECKING:
    from app.services.cache_service import CacheService
    from app.services.graph_service import TCMGraphService
    from app.services.reranker_service import RerankerService
    from app.services.vector_service import VectorService

logger = logging.getLogger(__name__)


class HybridRetrievalService:
    """Service for hybrid vector+graph retrieval."""

    def __init__(
        self,
        vector_service: VectorService,
        graph_service: TCMGraphService,
        cache_service: CacheService | None = None,
        reranker: RerankerService | None = None,
    ) -> None:
        # D-01: Constructor injection, no module-level singleton
        self.vector_service = vector_service
        self.graph_service = graph_service
        self.cache_service = cache_service
        self.reranker = reranker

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
        # Cache check (D-04: exact match only)
        if self.cache_service is not None:
            try:
                cached = await self.cache_service.get(query, collection_name)
                if cached is not None:
                    logger.info(
                        "Cache hit",
                        extra={"query": query, "collection": collection_name},
                    )
                    return HybridSearchResponse(**cached)
            except Exception as e:
                logger.warning(
                    "Cache read failed, proceeding without cache",
                    extra={"error": str(e)},
                )

        # D-13: Latency timing per retrieval step
        import time

        latency: dict[str, float] = {}

        # Step 1: Vector search (timed)
        t0 = time.perf_counter()
        vector_results = self.vector_service.search(
            collection_name=collection_name,
            query=query,
            limit=vector_limit,
        )
        latency["vector_ms"] = (time.perf_counter() - t0) * 1000
        logger.info(
            "Vector search completed",
            extra={"query": query, "count": len(vector_results)},
        )

        # Step 2: Graph search (timed)
        t0 = time.perf_counter()
        graph_results_raw = await self.graph_service.find_drugs_by_symptom(query)
        latency["graph_ms"] = (time.perf_counter() - t0) * 1000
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

        # Build text lookup for cross-encoder reranking (D-04)
        text_lookup: dict[int, str] = {}
        for hit in vector_results:
            payload = hit.get("payload", {})
            doc_id = payload.get("neo4j_id", hit.get("id", -1))
            if doc_id != -1:
                parts = [payload.get("name", "")]
                if payload.get("ingredients"):
                    parts.append("成分：" + "、".join(payload["ingredients"]))
                if payload.get("symptoms"):
                    parts.append("主治：" + "、".join(payload["symptoms"]))
                text_lookup[doc_id] = " ".join(parts)
        for item in graph_results_raw[:graph_limit]:
            doc_id = item["neo4j_id"]
            if doc_id not in text_lookup:
                text_lookup[doc_id] = item["drug_name"]

        # Step 3: RRF fusion (timed)
        t0 = time.perf_counter()
        merged = reciprocal_rank_fusion(vector_results, graph_results)
        latency["rrf_ms"] = (time.perf_counter() - t0) * 1000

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
                    text=text_lookup.get(data["neo4j_id"]),
                    source=data["source"],
                    vector_score=data["vector_score"],
                    graph_score=data["graph_score"],
                    rrf_score=data["rrf_score"],
                )
            )

        # Step 5: Cross-encoder reranking (D-03, D-05, timed)
        # This code only runs on cache miss — cache hits return on line 62.
        if self.reranker is not None:
            t0 = time.perf_counter()
            candidate_texts = [r.text for r in results[:20] if r.text]
            candidates = [r for r in results[:20] if r.text]
            if candidate_texts:
                reranked_indices = self.reranker.rerank(
                    query=query,
                    passages=candidate_texts,
                    top_k=5,
                )
                results = [candidates[idx] for idx, _score in reranked_indices]
            latency["rerank_ms"] = (time.perf_counter() - t0) * 1000

        latency["total_ms"] = sum(latency.values())

        logger.info(
            "Retrieval latency breakdown",
            extra={"latency_ms": latency, "query": query},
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

        response = HybridSearchResponse(
            query=query,
            results=results,
            vector_count=len(vector_results),
            graph_count=len(graph_results),
            merged_count=len(results),
        )

        # Cache write (D-05: cache retrieval results only)
        if self.cache_service is not None:
            try:
                await self.cache_service.set(
                    query, collection_name, response.model_dump()
                )
            except Exception as e:
                logger.warning(
                    "Cache write failed",
                    extra={"error": str(e)},
                )

        return response
