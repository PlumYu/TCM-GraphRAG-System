import pymysql
from neo4j import GraphDatabase
import re

# ================= 1. 配置区 =================
import os
# Neo4j 配置（优先读取环境变量）
NEO4J_URI = os.getenv("NEO4J_URI", "neo4j://localhost:7687")
NEO4J_AUTH = (os.getenv("NEO4J_USER", "neo4j"), os.getenv("NEO4J_PASSWORD", "tcm_password_123"))

# MySQL 配置（优先读取环境变量）
MYSQL_HOST = os.getenv("DB_HOST", "localhost")
MYSQL_USER = os.getenv("DB_USER", "root")
MYSQL_PASSWORD = os.getenv("DB_PASSWORD", "root")
MYSQL_DB = os.getenv("DB_NAME", "tcm_rag")
# =============================================

def clean_text(text):
    """数据清洗：把一大段文本拆分成干净的词条列表"""
    if not text: 
        return []
    # 把常见的顿号、空格、分号统一替换为逗号，然后分割
    text = re.sub(r'[、；\s]+', ',', text)
    # 去除空字符串并去重
    items = [item.strip() for item in text.split(',') if item.strip()]
    return list(set(items))

def import_data():
    print("🔌 正在连接数据库...")
    try:
        mysql_conn = pymysql.connect(host=MYSQL_HOST, user=MYSQL_USER, password=MYSQL_PASSWORD, database=MYSQL_DB)
        cursor = mysql_conn.cursor(pymysql.cursors.DictCursor)
        neo4j_driver = GraphDatabase.driver(NEO4J_URI, auth=NEO4J_AUTH)
    except Exception as e:
        print(f"❌ 数据库连接失败，请检查账号密码：{e}")
        return

    try:
        print("📖 正在从 MySQL 读取中药数据...")
        # 假设你的表名是 drugs，字段是 name, ingredients, functions
        cursor.execute("SELECT name, ingredients, functions FROM drugs")
        drugs = cursor.fetchall()
        print(f"✅ 共读取到 {len(drugs)} 条数据，准备进行图谱编织！")

        with neo4j_driver.session() as session:
            for idx, drug in enumerate(drugs):
                drug_name = drug['name']
                # 清洗提取成分和主治功效
                ingredients = clean_text(drug['ingredients'])
                symptoms = clean_text(drug['functions']) 

                print(f"[{idx+1}/{len(drugs)}] 正在导入: {drug_name} ...")

                # 1. 创建 [药品] 节点
                session.run("MERGE (d:Drug {name: $name})", name=drug_name)

                # 2. 创建 [成分] 节点，并建立包含关系 (:CONTAINS)
                for ing in ingredients:
                    session.run("""
                        MERGE (i:Ingredient {name: $ing})
                        WITH i
                        MATCH (d:Drug {name: $drug})
                        MERGE (d)-[:CONTAINS]->(i)
                    """, ing=ing, drug=drug_name)

                # 3. 创建 [主治/症状] 节点，并建立治疗关系 (:TREATS)
                for sym in symptoms:
                    session.run("""
                        MERGE (s:Symptom {name: $sym})
                        WITH s
                        MATCH (d:Drug {name: $drug})
                        MERGE (d)-[:TREATS]->(s)
                    """, sym=sym, drug=drug_name)

        print("🎉 全量图谱数据导入完成！快去 Neo4j 里看看这壮观的场面吧！")

    finally:
        cursor.close()
        mysql_conn.close()
        neo4j_driver.close()

if __name__ == "__main__":
    import_data()