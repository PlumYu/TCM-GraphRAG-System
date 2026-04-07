"""检索相关 Agent 工具（混合检索 + 推理路径 + 方剂推荐）。"""

import logging

from langchain_core.tools import tool

from app.tools.registry import get_service
from app.tools.responses import (
    FormulaEntry,
    FormulaRecommendationResponse,
    HybridSearchResponse,
    ReasoningPathEntry,
    ReasoningPathResponse,
    SourceCitation,
)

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


@tool
async def get_reasoning_path(symptom: str) -> ReasoningPathResponse:
    """查询从症状到药物的完整推理路径（症状->证型->治法->方剂->药物）。

    通过知识图谱的 5 跳链式查询，展示从症状到推荐药物的完整辨证论治路径，
    帮助理解推荐依据。

    Args:
        symptom: 症状关键词（如 "气虚"、"头晕"）

    Returns:
        ReasoningPathResponse 包含所有匹配的推理路径。
    """
    graph_service = get_service("graph_service")
    raw_paths = await graph_service.get_reasoning_path(symptom)

    paths = [
        ReasoningPathEntry(
            symptom=p["symptom"],
            syndrome_type=p["syndrome_type"],
            treatment_method=p["treatment_method"],
            formula=p["formula"],
            drugs=p["drugs"],
        )
        for p in raw_paths
    ]

    citations = [
        SourceCitation(
            source_type="graph",
            source_name="知识图谱",
            entry_name=f"{p.syndrome_type} -> {p.formula}",
        )
        for p in paths
    ]

    logger.info(
        "推理路径查询完成",
        extra={"symptom": symptom, "path_count": len(paths)},
    )

    return ReasoningPathResponse(
        symptom_query=symptom,
        paths=paths,
        citations=citations,
    )


@tool
async def find_formulas(
    symptoms: list[str],
    constitution: str | None = None,
) -> FormulaRecommendationResponse:
    """根据症状组合推荐经典方剂，可按体质过滤禁忌。

    基于知识图谱匹配症状对应的证型和治法，推荐适用的经典方剂。
    如果提供用户体质，会排除含有该体质禁忌药物的方剂。

    Args:
        symptoms: 症状列表（如 ["气虚", "乏力"]）
        constitution: 用户体质类型（可选，如 "阳虚质"），用于过滤禁忌方剂

    Returns:
        FormulaRecommendationResponse 包含推荐方剂及其组成。
    """
    graph_service = get_service("graph_service")
    raw_formulas = await graph_service.find_formulas_by_symptoms(symptoms, constitution)

    formulas = [
        FormulaEntry(
            name=f["formula"],
            description=f.get("description", ""),
            syndrome_type=f["syndrome_type"],
            drugs=f["drugs"],
        )
        for f in raw_formulas
    ]

    citations = [
        SourceCitation(
            source_type="graph",
            source_name="知识图谱",
            entry_name=f.name,
        )
        for f in formulas
    ]

    logger.info(
        "方剂推荐查询完成",
        extra={
            "symptoms": symptoms,
            "constitution": constitution,
            "formula_count": len(formulas),
        },
    )

    return FormulaRecommendationResponse(
        symptoms=symptoms,
        constitution=constitution,
        formulas=formulas,
        citations=citations,
    )
