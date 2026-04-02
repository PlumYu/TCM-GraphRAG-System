"""Reciprocal Rank Fusion algorithm for hybrid retrieval.

Pure functions with no external service dependencies.
"""

# RRF constant (empirically validated per RESEARCH.md)
RRF_K = 60


def reciprocal_rank_fusion(
    vector_results: list[dict],
    graph_results: list[dict],
    k: int = RRF_K,
) -> dict[int, dict]:
    """Merge vector and graph results via Reciprocal Rank Fusion.

    RRF formula: score(d) = sum(1 / (k + rank_i(d))) for each ranking list i

    Args:
        vector_results: [{"id": int, "score": float, "payload": {"name": str, "neo4j_id": int}}]
        graph_results: [{"neo4j_id": int, "name": str, ...}]
        k: RRF constant (default 60, empirically validated)

    Returns:
        Dict mapping neo4j_id to merged result with rrf_score and source annotation.
    """
    rrf_scores: dict[int, float] = {}
    result_data: dict[int, dict] = {}

    # Process vector results (rank by similarity score order)
    for rank, hit in enumerate(vector_results, start=1):
        payload = hit.get("payload", {})
        doc_id = payload.get("neo4j_id", hit.get("id", -1))
        if doc_id == -1:
            continue  # Skip invalid IDs

        rrf_scores[doc_id] = rrf_scores.get(doc_id, 0) + 1 / (k + rank)
        result_data[doc_id] = {
            "neo4j_id": doc_id,
            "name": payload.get("name", ""),
            "vector_score": hit.get("score"),
            "graph_score": None,
        }

    # Process graph results (rank by query order)
    for rank, hit in enumerate(graph_results, start=1):
        doc_id = hit.get("neo4j_id", -1)
        if doc_id == -1:
            continue

        rrf_scores[doc_id] = rrf_scores.get(doc_id, 0) + 1 / (k + rank)

        if doc_id in result_data:
            # Document exists in both sources
            result_data[doc_id]["graph_score"] = hit.get("graph_score", 1 / (k + rank))
        else:
            # Document only in graph
            result_data[doc_id] = {
                "neo4j_id": doc_id,
                "name": hit.get("name", ""),
                "vector_score": None,
                "graph_score": hit.get("graph_score", 1 / (k + rank)),
            }

    # Determine source annotation (D-04)
    vector_ids = {
        payload.get("neo4j_id", hit.get("id", -1))
        for hit in vector_results
        for payload in [hit.get("payload", {})]
    }
    graph_ids = {hit.get("neo4j_id", -1) for hit in graph_results}

    for doc_id, data in result_data.items():
        in_vector = doc_id in vector_ids
        in_graph = doc_id in graph_ids

        if in_vector and in_graph:
            data["source"] = "both"
        elif in_vector:
            data["source"] = "vector"
        else:
            data["source"] = "graph"

        data["rrf_score"] = rrf_scores[doc_id]

    return result_data
