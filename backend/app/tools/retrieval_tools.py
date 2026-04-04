"""检索相关 Agent 工具（混合检索）。"""

import logging

from langchain_core.tools import tool

from app.tools.registry import get_service
from app.tools.responses import HybridSearchResponse, SourceCitation

logger = logging.getLogger(__name__)


@tool
async def retrieve_hybrid(
    query: str,
    collection_name: str = "tcm_drugs",
) -> HybridSearchResponse:
    """执行混合检索，通过 RRF 融合算法结合 Qdrant 向量检索与 Neo4j 图谱检索。

    同时搜索 Qdrant 向量索引和 Neo4j 知识图谱，使用 RRF（Reciprocal Rank Fusion）
    合并结果，返回带有来源标注的排序结果。

    Args:
        query: 查询文本（如 "补气的药"、"健脾"）
        collection_name: 要检索的 Qdrant 集合（默认: "tcm_drugs"）

    Returns:
        HybridSearchResponse 包含 RRF 排序后的结果及每条结果的来源标注。
        遵循 D-03 规范，无匹配时返回空结果列表（不返回 None）。
    """
    hybrid_retrieval = get_service("hybrid_retrieval")
    response = await hybrid_retrieval.hybrid_retrieve(
        query=query,
        collection_name=collection_name,
    )

    # Build citations from hybrid search results (D-07/D-08/D-09)
    citations = [
        SourceCitation(
            source_type=result.source if result.source != "both" else "vector",
            source_name=(
                "向量库" if result.source in ("vector", "both") else "知识图谱"
            ),
            entry_name=result.name,
            neo4j_id=result.neo4j_id if result.neo4j_id != -1 else None,
            collection_name=(
                collection_name if result.source in ("vector", "both") else None
            ),
            relevance_score=result.rrf_score,
        )
        for result in response.results
    ]
    response.citations = citations

    logger.info(
        "混合检索完成",
        extra={
            "query": query,
            "merged_count": response.merged_count,
            "vector_count": response.vector_count,
            "graph_count": response.graph_count,
        },
    )

    return response
