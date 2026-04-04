"""RRF（Reciprocal Rank Fusion）倒数排名融合算法，用于混合检索。

纯函数实现，无外部服务依赖。
"""

# RRF 常数（经验验证值，参考 RESEARCH.md）
RRF_K = 60


def reciprocal_rank_fusion(
    vector_results: list[dict],
    graph_results: list[dict],
    k: int = RRF_K,
) -> dict[int, dict]:
    """通过 RRF 倒数排名融合算法合并向量检索与图谱检索结果。

    RRF 公式: score(d) = sum(1 / (k + rank_i(d)))，对每个排序列表 i 求和

    Args:
        vector_results: [{"id": int, "score": float, "payload": {"name": str, "neo4j_id": int}}]
        graph_results: [{"neo4j_id": int, "name": str, ...}]
        k: RRF 常数（默认 60，经验验证值）

    Returns:
        字典，键为 neo4j_id，值为合并结果（含 rrf_score 和来源标注）。
    """
    rrf_scores: dict[int, float] = {}
    result_data: dict[int, dict] = {}

    # 处理向量检索结果（按相似度分数排序）
    for rank, hit in enumerate(vector_results, start=1):
        payload = hit.get("payload", {})
        doc_id = payload.get("neo4j_id", hit.get("id", -1))
        if doc_id == -1:
            continue  # 跳过无效 ID

        rrf_scores[doc_id] = rrf_scores.get(doc_id, 0) + 1 / (k + rank)
        result_data[doc_id] = {
            "neo4j_id": doc_id,
            "name": payload.get("name", ""),
            "vector_score": hit.get("score"),
            "graph_score": None,
        }

    # 处理图谱检索结果（按查询顺序排序）
    for rank, hit in enumerate(graph_results, start=1):
        doc_id = hit.get("neo4j_id", -1)
        if doc_id == -1:
            continue

        rrf_scores[doc_id] = rrf_scores.get(doc_id, 0) + 1 / (k + rank)

        if doc_id in result_data:
            # 文档同时出现在两个来源中
            result_data[doc_id]["graph_score"] = hit.get("graph_score", 1 / (k + rank))
        else:
            # 文档仅出现在图谱中
            result_data[doc_id] = {
                "neo4j_id": doc_id,
                "name": hit.get("name", ""),
                "vector_score": None,
                "graph_score": hit.get("graph_score", 1 / (k + rank)),
            }

    # 确定来源标注（D-04）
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
