"""Standalone data pipeline: Neo4j nodes -> embedding -> Qdrant upsert.

Reads Drug, Ingredient, and Symptom nodes from Neo4j, generates embeddings
via bge-large-zh-v1.5, and upserts to Qdrant with stable hash-based IDs.

Usage:
    cd backend
    python -m scripts.embed_to_qdrant

Per D-07: independent script, does not modify init_db_data.py.
Per D-08: data flow Neo4j -> embedding -> Qdrant.
Per D-09: idempotent via stable_point_id hash upsert.
          NOTE: D-09 says "via neo4j_id", but hash-based IDs are correct
          per Pitfall 1 (Neo4j id() unstable). neo4j_id stored in payload.
"""

import logging
import sys
from pathlib import Path

# Add backend to path for app imports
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
    """Fetch all Drug nodes with neo4j_id, ingredients, and symptoms from Neo4j.

    Per D-05: payload must include name, neo4j_id, properties.
    """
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
                continue  # skip empty names (Pitfall 4)
            nodes.append(
                {
                    "name": name,
                    "neo4j_id": record[
                        "neo4j_id"
                    ],  # Per D-05: include for traceability
                    "ingredients": [i for i in record["ingredients"] if i],
                    "symptoms": [s for s in record["symptoms"] if s],
                }
            )
        return nodes


def fetch_ingredient_nodes(driver) -> list[dict]:
    """Fetch all Ingredient nodes with neo4j_id from Neo4j.

    Per D-05: payload must include name, neo4j_id, properties.
    """
    query = """
    MATCH (i:Ingredient)
    RETURN i.name AS name, id(i) AS neo4j_id
    """
    with driver.session() as session:
        results = session.run(query)
        return [
            {
                "name": record["name"],
                "neo4j_id": record["neo4j_id"],  # Per D-05
            }
            for record in results
            if record["name"] and record["name"].strip()
        ]


def fetch_symptom_nodes(driver) -> list[dict]:
    """Fetch all Symptom nodes with neo4j_id from Neo4j.

    Per D-05: payload must include name, neo4j_id, properties.
    """
    query = """
    MATCH (s:Symptom)
    RETURN s.name AS name, id(s) AS neo4j_id
    """
    with driver.session() as session:
        results = session.run(query)
        return [
            {
                "name": record["name"],
                "neo4j_id": record["neo4j_id"],  # Per D-05
            }
            for record in results
            if record["name"] and record["name"].strip()
        ]


def build_drug_text(node: dict) -> str:
    """Build embedding text for a drug node.

    Combines drug name with ingredients and symptoms for richer semantic representation.
    """
    parts = [node["name"]]
    if node.get("ingredients"):
        parts.append("成分：" + "、".join(node["ingredients"]))
    if node.get("symptoms"):
        parts.append("主治：" + "、".join(node["symptoms"]))
    return " ".join(parts)


def build_simple_text(node: dict) -> str:
    """Build embedding text for ingredient or symptom nodes (name only)."""
    return node["name"]


def embed_and_upsert(
    vector_service: VectorService,
    collection_name: str,
    label: str,
    nodes: list[dict],
    text_builder,
) -> int:
    """Embed nodes and upsert to Qdrant in batches. Returns total count.

    Payload includes: name, neo4j_id, type per D-05.
    """
    total = 0
    for i in range(0, len(nodes), UPSERT_BATCH_SIZE):
        batch = nodes[i : i + UPSERT_BATCH_SIZE]
        texts = [text_builder(node) for node in batch]
        ids = [stable_point_id(label, node["name"]) for node in batch]
        payloads: list[dict] = [
            {
                "name": node["name"],
                "neo4j_id": node["neo4j_id"],  # Per D-05: traceability to source
                "type": label,
            }
            for node in batch
        ]
        # Add drug-specific payload fields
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
    """Main pipeline: fetch from Neo4j, embed, upsert to Qdrant."""
    logger.info("Starting embedding pipeline")

    # Connect to Neo4j using centralized config
    driver = GraphDatabase.driver(
        settings.NEO4J_URI,
        auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD),
    )

    # Initialize VectorService (loads model, connects to Qdrant)
    vector_service = VectorService()

    try:
        # Ensure collections exist (idempotent)
        vector_service.ensure_collections()

        # Fetch nodes from Neo4j
        logger.info("Fetching nodes from Neo4j...")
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

        # Embed and upsert each node type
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

        # Report final counts
        logger.info(
            "Pipeline complete",
            extra={
                "drugs_indexed": drug_count,
                "ingredients_indexed": ingredient_count,
                "symptoms_indexed": symptom_count,
                "total": drug_count + ingredient_count + symptom_count,
            },
        )

        # Verify collection counts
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
