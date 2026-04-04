"""将 MySQL 中药数据同步到 Neo4j 知识图谱。

从 MySQL 读取药品数据，在 Neo4j 中创建 Drug/Ingredient/Symptom 节点
及 CONTAINS/TREATS 关系。

用法：
    cd backend
    python sync_mysql_to_neo4j.py
"""

import re
import sys
from pathlib import Path

import pymysql
from neo4j import GraphDatabase

sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.core.config import settings


def clean_text(text: str) -> list[str]:
    """将文本拆分为去重的干净词项列表。"""
    if not text:
        return []
    text = re.sub(r"[、；\s]+", ",", text)
    items = [item.strip() for item in text.split(",") if item.strip()]
    return list(set(items))


def import_data() -> None:
    print("正在连接数据库...")
    mysql_conn = pymysql.connect(
        host=settings.DB_HOST,
        port=settings.DB_PORT,
        user=settings.DB_USER,
        password=settings.DB_PASSWORD,
        database=settings.DB_NAME,
    )
    cursor = mysql_conn.cursor(pymysql.cursors.DictCursor)
    neo4j_driver = GraphDatabase.driver(
        settings.NEO4J_URI,
        auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD),
    )

    try:
        print("正在从 MySQL 读取中药数据...")
        cursor.execute("SELECT name, ingredients, functions FROM drugs")
        drugs = cursor.fetchall()
        print(f"读取 {len(drugs)} 条记录，正在同步到 Neo4j...")

        with neo4j_driver.session() as session:
            for idx, drug in enumerate(drugs):
                drug_name = drug["name"]
                ingredients = clean_text(drug["ingredients"])
                symptoms = clean_text(drug["functions"])

                print(f"[{idx + 1}/{len(drugs)}] {drug_name}")

                session.run("MERGE (d:Drug {name: $name})", name=drug_name)

                for ing in ingredients:
                    session.run(
                        """
                        MERGE (i:Ingredient {name: $ing})
                        WITH i
                        MATCH (d:Drug {name: $drug})
                        MERGE (d)-[:CONTAINS]->(i)
                        """,
                        ing=ing,
                        drug=drug_name,
                    )

                for sym in symptoms:
                    session.run(
                        """
                        MERGE (s:Symptom {name: $sym})
                        WITH s
                        MATCH (d:Drug {name: $drug})
                        MERGE (d)-[:TREATS]->(s)
                        """,
                        sym=sym,
                        drug=drug_name,
                    )

        print("同步完成。")

    finally:
        cursor.close()
        mysql_conn.close()
        neo4j_driver.close()


if __name__ == "__main__":
    import_data()
