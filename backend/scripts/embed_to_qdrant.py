"""向量化数据管道：从 Neo4j 读取节点 -> BGE 嵌入 -> 写入 Qdrant。

读取 Neo4j 中的 Drug/Ingredient/Symptom 节点，通过 bge-large-zh-v1.5
生成嵌入向量，使用基于哈希的稳定 ID 进行幂等 upsert。

用法：
    cd backend
    python scripts/embed_to_qdrant.py
"""

import logging
import sys
from pathlib import Path

# 将 backend 目录加入 sys.path 以支持 app 模块导入
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from neo4j import GraphDatabase

from app.core.config import settings
from app.services.vector_service import VectorService, stable_point_id

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

UPSERT_BATCH_SIZE = 100


def fetch_drug_nodes(driver) -> list[dict]:
    """从 Neo4j 获取所有 Drug 节点（含 neo4j_id、成分、症状）。"""
    query = """
    MATCH (d:Drug)
    OPTIONAL MATCH (d)-[:CONTAINS]->(i:Ingredient)
    OPTIONAL MATCH (d)-[:TREATS]->(s:Symptom)
    RETURN d.name AS name,
           id(d) AS neo4j_id,
           collect(DISTINCT i.name) AS ingredients,
           collect(DISTINCT s.name) AS symptoms
    """
    with driver.session() as session:
        results = session.run(query)
        nodes = []
        for record in results:
            name = record["name"]
            if not name or not name.strip():
                continue  # 跳过空名称
            nodes.append(
                {
                    "name": name,
                    "neo4j_id": record["neo4j_id"],  # 保留 neo4j_id 用于溯源
                    "ingredients": [i for i in record["ingredients"] if i],
                    "symptoms": [s for s in record["symptoms"] if s],
                }
            )
        return nodes


def fetch_ingredient_nodes(driver) -> list[dict]:
    """从 Neo4j 获取所有 Ingredient 节点。"""
    query = """
    MATCH (i:Ingredient)
    RETURN i.name AS name, id(i) AS neo4j_id
    """
    with driver.session() as session:
        results = session.run(query)
        return [
            {
                "name": record["name"],
                "neo4j_id": record["neo4j_id"],
            }
            for record in results
            if record["name"] and record["name"].strip()
        ]


def fetch_symptom_nodes(driver) -> list[dict]:
    """从 Neo4j 获取所有 Symptom 节点。"""
    query = """
    MATCH (s:Symptom)
    RETURN s.name AS name, id(s) AS neo4j_id
    """
    with driver.session() as session:
        results = session.run(query)
        return [
            {
                "name": record["name"],
                "neo4j_id": record["neo4j_id"],
            }
            for record in results
            if record["name"] and record["name"].strip()
        ]


def build_drug_text(node: dict) -> str:
    """构建药物节点的嵌入文本，组合药名、成分和主治信息。"""
    parts = [node["name"]]
    if node.get("ingredients"):
        parts.append("成分：" + "、".join(node["ingredients"]))
    if node.get("symptoms"):
        parts.append("主治：" + "、".join(node["symptoms"]))
    return " ".join(parts)


def build_simple_text(node: dict) -> str:
    """构建成分或症状节点的嵌入文本（仅名称）。"""
    return node["name"]


def embed_and_upsert(
    vector_service: VectorService,
    collection_name: str,
    label: str,
    nodes: list[dict],
    text_builder,
) -> int:
    """批量嵌入节点并写入 Qdrant，返回总数。"""
    total = 0
    for i in range(0, len(nodes), UPSERT_BATCH_SIZE):
        batch = nodes[i : i + UPSERT_BATCH_SIZE]
        texts = [text_builder(node) for node in batch]
        ids = [stable_point_id(label, node["name"]) for node in batch]
        payloads: list[dict] = [
            {
                "name": node["name"],
                "neo4j_id": node["neo4j_id"],  # 溯源到 Neo4j
                "type": label,
            }
            for node in batch
        ]
        # 添加 Drug 类型的特有字段
        if label == "Drug":
            for j, node in enumerate(batch):
                payloads[j]["ingredients"] = node.get("ingredients", [])
                payloads[j]["symptoms"] = node.get("symptoms", [])

        vectors = vector_service.embed_texts(texts)
        vector_service.upsert_points(collection_name, ids, vectors, payloads)
        total += len(batch)
        logger.info(
            "Upserted batch",
            extra={
                "collection": collection_name,
                "batch_count": len(batch),
                "total_so_far": total,
            },
        )
    return total


def main() -> None:
    """主流程：从 Neo4j 读取 -> 嵌入 -> 写入 Qdrant。"""
    logger.info("启动向量化数据管道")

    # 使用集中配置连接 Neo4j
    driver = GraphDatabase.driver(
        settings.NEO4J_URI,
        auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD),
    )

    # 初始化 VectorService（加载模型 + 连接 Qdrant）
    vector_service = VectorService()

    try:
        # 确保集合存在（幂等）
        vector_service.ensure_collections()

        # 从 Neo4j 获取节点
        logger.info("正在从 Neo4j 获取节点...")
        drug_nodes = fetch_drug_nodes(driver)
        ingredient_nodes = fetch_ingredient_nodes(driver)
        symptom_nodes = fetch_symptom_nodes(driver)
        logger.info(
            "Fetched node counts",
            extra={
                "drugs": len(drug_nodes),
                "ingredients": len(ingredient_nodes),
                "symptoms": len(symptom_nodes),
            },
        )

        # 嵌入并写入各节点类型
        drug_count = embed_and_upsert(
            vector_service,
            "tcm_drugs",
            "Drug",
            drug_nodes,
            build_drug_text,
        )
        ingredient_count = embed_and_upsert(
            vector_service,
            "tcm_ingredients",
            "Ingredient",
            ingredient_nodes,
            build_simple_text,
        )
        symptom_count = embed_and_upsert(
            vector_service,
            "tcm_symptoms",
            "Symptom",
            symptom_nodes,
            build_simple_text,
        )

        # 输出最终统计
        logger.info(
            "Pipeline complete",
            extra={
                "drugs_indexed": drug_count,
                "ingredients_indexed": ingredient_count,
                "symptoms_indexed": symptom_count,
                "total": drug_count + ingredient_count + symptom_count,
            },
        )

        # 验证集合数量
        for coll_name in ["tcm_drugs", "tcm_ingredients", "tcm_symptoms"]:
            count = vector_service.get_collection_count(coll_name)
            logger.info(
                "Collection point count",
                extra={"collection": coll_name, "points": count},
            )

    finally:
        vector_service.close()
        driver.close()


if __name__ == "__main__":
    main()
