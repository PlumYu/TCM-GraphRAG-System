"""扩展知识图谱：导入证型、治法、方剂、体质节点及关系到 Neo4j。

新增节点类型: SyndromeType, TreatmentMethod, Formula, Constitution
新增关系类型: INDICATES, APPLIES, PRESCRIBES, COMPOSED_OF, CONTRAINDICATED_FOR

用法：
    cd backend
    python scripts/import_graph_expansion.py
"""

import json
import logging
import sys
from pathlib import Path

from neo4j import GraphDatabase

# Add backend directory to sys.path for app module imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.config import settings

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

DATA_DIR = Path(__file__).resolve().parent / "data"


def _load_json(filename: str) -> dict:
    """Load a JSON data file from the scripts/data directory."""
    filepath = DATA_DIR / filename
    with open(filepath, encoding="utf-8") as f:
        return json.load(f)


def _import_syndrome_types(session: object, data: dict) -> int:
    """Import SyndromeType nodes and Symptom-[:INDICATES]->SyndromeType relationships."""
    query = """
    MERGE (s:Symptom {name: $symptom_name})
    MERGE (st:SyndromeType {name: $syndrome_name})
    ON CREATE SET st.description = $description
    MERGE (s)-[:INDICATES]->(st)
    """
    count = 0
    for syndrome in data["syndrome_types"]:
        for symptom in syndrome["symptoms"]:
            session.run(
                query,
                symptom_name=symptom,
                syndrome_name=syndrome["name"],
                description=syndrome["description"],
            )
            count += 1
    return count


def _import_treatment_methods(session: object, data: dict) -> int:
    """Import TreatmentMethod nodes and SyndromeType-[:APPLIES]->TreatmentMethod relationships."""
    query = """
    MERGE (st:SyndromeType {name: $syndrome_name})
    MERGE (tm:TreatmentMethod {name: $method_name})
    ON CREATE SET tm.description = $description
    MERGE (st)-[:APPLIES]->(tm)
    """
    count = 0
    for method in data["treatment_methods"]:
        for syndrome_name in method["syndrome_types"]:
            session.run(
                query,
                syndrome_name=syndrome_name,
                method_name=method["name"],
                description=method["description"],
            )
            count += 1
    return count


def _import_formulas(session: object, data: dict) -> int:
    """Import Formula nodes, TreatmentMethod-[:PRESCRIBES]->Formula, and Formula-[:COMPOSED_OF]->Drug relationships."""
    formula_query = """
    MERGE (f:Formula {name: $formula_name})
    ON CREATE SET f.description = $description
    """
    prescribes_query = """
    MERGE (tm:TreatmentMethod {name: $method_name})
    MERGE (f:Formula {name: $formula_name})
    MERGE (tm)-[:PRESCRIBES]->(f)
    """
    composed_of_query = """
    MERGE (f:Formula {name: $formula_name})
    MERGE (d:Drug {name: $drug_name})
    MERGE (f)-[:COMPOSED_OF]->(d)
    """
    count = 0
    for formula in data["formulas"]:
        # Create Formula node
        session.run(
            formula_query,
            formula_name=formula["name"],
            description=formula["description"],
        )
        count += 1

        # Link treatment methods -> formula
        for method_name in formula["treatment_methods"]:
            session.run(
                prescribes_query,
                method_name=method_name,
                formula_name=formula["name"],
            )

        # Link formula -> drugs
        for drug_name in formula["drugs"]:
            session.run(
                composed_of_query,
                formula_name=formula["name"],
                drug_name=drug_name,
            )
    return count


def _import_constitutions(session: object, data: dict) -> int:
    """Import Constitution nodes and Drug-[:CONTRAINDICATED_FOR]->Constitution relationships."""
    constitution_query = """
    MERGE (c:Constitution {name: $constitution_name})
    ON CREATE SET c.description = $description
    """
    contraindicated_query = """
    MERGE (d:Drug {name: $drug_name})
    MERGE (c:Constitution {name: $constitution_name})
    MERGE (d)-[:CONTRAINDICATED_FOR]->(c)
    """
    count = 0
    for constitution in data["constitutions"]:
        session.run(
            constitution_query,
            constitution_name=constitution["name"],
            description=constitution["description"],
        )
        count += 1

        for drug_name in constitution["contraindicated_drugs"]:
            session.run(
                contraindicated_query,
                drug_name=drug_name,
                constitution_name=constitution["name"],
            )
    return count


def main() -> None:
    """Load all seed data files and import into Neo4j."""
    logger.info("Loading seed data files from %s", DATA_DIR)

    syndrome_data = _load_json("syndrome_types.json")
    treatment_data = _load_json("treatment_methods.json")
    formula_data = _load_json("formulas.json")
    constitution_data = _load_json("constitutions.json")

    logger.info(
        "Loaded: %d syndromes, %d treatments, %d formulas, %d constitutions",
        len(syndrome_data["syndrome_types"]),
        len(treatment_data["treatment_methods"]),
        len(formula_data["formulas"]),
        len(constitution_data["constitutions"]),
    )

    driver = GraphDatabase.driver(
        settings.NEO4J_URI,
        auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD),
    )

    try:
        with driver.session() as session:
            syndrome_count = _import_syndrome_types(session, syndrome_data)
            logger.info(
                "Imported SyndromeType nodes with %d INDICATES relationships",
                syndrome_count,
            )

            treatment_count = _import_treatment_methods(session, treatment_data)
            logger.info(
                "Imported TreatmentMethod nodes with %d APPLIES relationships",
                treatment_count,
            )

            formula_count = _import_formulas(session, formula_data)
            logger.info(
                "Imported %d Formula nodes with PRESCRIBES and COMPOSED_OF relationships",
                formula_count,
            )

            constitution_count = _import_constitutions(session, constitution_data)
            logger.info(
                "Imported %d Constitution nodes with CONTRAINDICATED_FOR relationships",
                constitution_count,
            )

        logger.info("Graph expansion import complete.")
        logger.info(
            "Summary: %d syndrome INDICATES links, %d treatment APPLIES links, "
            "%d formulas, %d constitutions",
            syndrome_count,
            treatment_count,
            formula_count,
            constitution_count,
        )
    finally:
        driver.close()


if __name__ == "__main__":
    main()
