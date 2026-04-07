"""
向 Neo4j 知识图谱注入中医证候(Syndrome)节点及关系
- Syndrome 节点：常见中医证候
- INDICATES 关系：Symptom -> Syndrome（症状指向证候）
- TREATS_SYNDROME 关系：Drug -> Syndrome（药品对证治疗，自动推导）
"""
import os
from neo4j import GraphDatabase

# Neo4j 配置（优先读取环境变量）
NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "tcm_password_123")

# 常见中医证候及其典型症状
SYNDROME_DATA = [
    {
        "name": "风寒证",
        "description": "外感风寒，卫阳被遏",
        "symptoms": ["恶寒", "发热", "头痛", "鼻塞", "流涕", "咳嗽", "身痛"]
    },
    {
        "name": "风热证",
        "description": "外感风热，肺卫失宣",
        "symptoms": ["发热", "咽痛", "口渴", "咳嗽", "头痛", "目赤"]
    },
    {
        "name": "气虚证",
        "description": "元气不足，脏腑功能减退",
        "symptoms": ["气短", "乏力", "自汗", "食少", "倦怠", "头晕"]
    },
    {
        "name": "血虚证",
        "description": "血液亏虚，脏腑失养",
        "symptoms": ["面色萎黄", "头晕", "心悸", "失眠", "月经量少"]
    },
    {
        "name": "阳虚证",
        "description": "阳气虚衰，温煦失职",
        "symptoms": ["畏寒", "肢冷", "腰膝酸软", "小便清长", "面色苍白"]
    },
    {
        "name": "阴虚证",
        "description": "阴液不足，虚热内生",
        "symptoms": ["口干", "盗汗", "五心烦热", "失眠", "潮热"]
    },
    {
        "name": "痰湿证",
        "description": "痰湿内蕴，气机阻滞",
        "symptoms": ["痰多", "胸闷", "肥胖", "困倦", "食欲不振", "腹胀"]
    },
    {
        "name": "湿热证",
        "description": "湿热蕴结，气机不畅",
        "symptoms": ["口苦", "小便黄", "身重", "腹胀", "口臭", "便秘"]
    },
    {
        "name": "血瘀证",
        "description": "血行不畅，瘀血阻滞",
        "symptoms": ["疼痛", "面色晦暗", "月经不调", "痛经"]
    },
    {
        "name": "气滞证",
        "description": "气机郁滞，运行不畅",
        "symptoms": ["胁痛", "胀满", "嗳气", "胸闷", "情绪抑郁"]
    },
    {
        "name": "肝郁气滞证",
        "description": "肝失疏泄，气机郁滞",
        "symptoms": ["胁痛", "情绪抑郁", "胸闷", "月经不调", "乳房胀痛"]
    },
    {
        "name": "脾胃虚弱证",
        "description": "脾胃运化失常",
        "symptoms": ["食欲不振", "腹胀", "腹泻", "乏力", "面色萎黄"]
    },
    {
        "name": "肾阳虚证",
        "description": "肾阳不足，温煦失职",
        "symptoms": ["腰膝酸软", "畏寒", "肢冷", "小便频数", "阳痿", "遗精"]
    },
    {
        "name": "肾阴虚证",
        "description": "肾阴亏损，虚火内生",
        "symptoms": ["腰膝酸软", "盗汗", "口干", "耳鸣", "潮热", "遗精"]
    },
    {
        "name": "心脾两虚证",
        "description": "心血不足，脾气虚弱",
        "symptoms": ["心悸", "失眠", "多梦", "食少", "乏力", "健忘"]
    },
    {
        "name": "肝肾阴虚证",
        "description": "肝肾阴液亏损",
        "symptoms": ["头晕", "目眩", "耳鸣", "腰膝酸软", "口干", "五心烦热"]
    },
    {
        "name": "风湿痹证",
        "description": "风寒湿邪侵袭经络关节",
        "symptoms": ["关节疼痛", "肢体麻木", "屈伸不利", "身重"]
    },
    {
        "name": "痰热壅肺证",
        "description": "痰热互结，壅阻于肺",
        "symptoms": ["咳嗽", "痰多", "痰黄", "胸闷", "发热", "气喘"]
    },
    {
        "name": "胃热证",
        "description": "胃中积热，腑气不通",
        "symptoms": ["口臭", "牙痛", "口渴", "便秘", "胃痛"]
    },
    {
        "name": "气血两虚证",
        "description": "气血俱虚，脏腑失养",
        "symptoms": ["面色苍白", "头晕", "心悸", "乏力", "气短", "月经量少"]
    },
]


def import_syndromes():
    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))

    with driver.session() as session:
        # 1. 创建 Syndrome 节点
        print("[Step 1] Creating Syndrome nodes...")
        for syn in SYNDROME_DATA:
            session.run(
                "MERGE (s:Syndrome {name: $name}) SET s.description = $desc",
                name=syn["name"], desc=syn["description"]
            )
        print("  Created %d syndrome nodes" % len(SYNDROME_DATA))

        # 2. 建立 Symptom -> Syndrome 的 INDICATES 关系
        print("[Step 2] Linking Symptoms -> Syndromes (INDICATES)...")
        link_count = 0
        for syn in SYNDROME_DATA:
            for symptom in syn["symptoms"]:
                result = session.run(
                    """
                    MATCH (s:Symptom) WHERE s.name CONTAINS $symptom
                    WITH s LIMIT 5
                    MATCH (syn:Syndrome {name: $syndrome})
                    MERGE (s)-[:INDICATES]->(syn)
                    RETURN count(*) AS cnt
                    """,
                    symptom=symptom, syndrome=syn["name"]
                )
                cnt = result.single()["cnt"]
                link_count += cnt
        print("  Created %d INDICATES relationships" % link_count)

        # 3. 自动推导 Drug -> Syndrome 的 TREATS_SYNDROME 关系
        print("[Step 3] Deriving Drug -> Syndrome (TREATS_SYNDROME)...")
        result = session.run(
            """
            MATCH (syn:Syndrome)<-[:INDICATES]-(s:Symptom)<-[:TREATS]-(d:Drug)
            WITH syn, d, count(DISTINCT s) AS overlap
            WHERE overlap >= 2
            MERGE (d)-[r:TREATS_SYNDROME]->(syn)
            SET r.strength = overlap
            RETURN count(*) AS cnt
            """
        )
        cnt = result.single()["cnt"]
        print("  Created %d TREATS_SYNDROME relationships" % cnt)

        # 4. 统计验证
        result = session.run("MATCH (s:Syndrome) RETURN count(s) AS cnt")
        syn_count = result.single()["cnt"]
        result = session.run("MATCH ()-[r:INDICATES]->() RETURN count(r) AS cnt")
        ind_count = result.single()["cnt"]
        result = session.run("MATCH ()-[r:TREATS_SYNDROME]->() RETURN count(r) AS cnt")
        ts_count = result.single()["cnt"]

        print("\n[DONE] Summary:")
        print("  Syndrome nodes:            %d" % syn_count)
        print("  INDICATES relationships:   %d" % ind_count)
        print("  TREATS_SYNDROME relations: %d" % ts_count)

    driver.close()


if __name__ == "__main__":
    import_syndromes()
