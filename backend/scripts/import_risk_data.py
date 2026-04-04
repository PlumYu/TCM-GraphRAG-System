"""导入中药配伍禁忌数据（十八反/十九畏）到 Neo4j。

用法：
    cd backend
    python scripts/import_risk_data.py
"""

import sys
from pathlib import Path

from neo4j import GraphDatabase

# 将 backend 目录加入 sys.path 以支持 app 模块导入
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.config import settings


class TCMKnowledgeInjector:
    def __init__(self, uri: str, user: str, password: str) -> None:
        self.driver = GraphDatabase.driver(uri, auth=(user, password))

    def close(self) -> None:
        self.driver.close()

    def inject_conflicts(self) -> None:
        eighteen_incompatibilities = [
            ("甘草", ["甘遂", "大戟", "海藻", "芫花"], "十八反：藻戟遂芫俱战草"),
            (
                "乌头",
                ["贝母", "瓜蒌", "半夏", "白蔹", "白及"],
                "十八反：半蒌贝蔹及攻乌",
            ),
            (
                "藜芦",
                ["人参", "沙参", "丹参", "玄参", "细辛", "芍药"],
                "十八反：诸参辛芍叛藜芦",
            ),
        ]

        nineteen_antagonisms = [
            ("硫黄", ["朴硝"], "十九畏：硫黄原是火中精，朴硝一见便相争"),
            ("水银", ["砒霜"], "十九畏：水银莫与砒霜见，狼毒最怕密陀僧"),
            ("狼毒", ["密陀僧"], "十九畏：水银莫与砒霜见，狼毒最怕密陀僧"),
            ("巴豆", ["牵牛"], "十九畏：巴豆性烈最为上，偏与牵牛不顺情"),
            ("丁香", ["郁金"], "十九畏：丁香莫与郁金见，牙硝难合京三棱"),
            ("牙硝", ["京三棱"], "十九畏：丁香莫与郁金见，牙硝难合京三棱"),
            ("川乌", ["犀角"], "十九畏：川乌草乌不顺犀，人参最怕五灵脂"),
            ("草乌", ["犀角"], "十九畏：川乌草乌不顺犀，人参最怕五灵脂"),
            ("人参", ["五灵脂"], "十九畏：川乌草乌不顺犀，人参最怕五灵脂"),
            ("官桂", ["石脂"], "十九畏：官桂善能调冷气，若逢石脂便相欺"),
        ]

        query = """
        MERGE (d1:Drug {name: $drug1})
        ON CREATE SET d1.category = 'Drug'
        MERGE (d2:Drug {name: $drug2})
        ON CREATE SET d2.category = 'Drug'

        MERGE (d1)-[r1:CONFLICTS_WITH]->(d2)
        SET r1.type = $type, r1.reason = $reason

        MERGE (d2)-[r2:CONFLICTS_WITH]->(d1)
        SET r2.type = $type, r2.reason = $reason
        """

        with self.driver.session() as session:
            print("正在导入十八反配伍禁忌数据...")
            for main_drug, conflict_drugs, reason in eighteen_incompatibilities:
                for target_drug in conflict_drugs:
                    session.run(
                        query,
                        drug1=main_drug,
                        drug2=target_drug,
                        type="十八反",
                        reason=reason,
                    )
                    print(f"  {main_drug} <-> {target_drug}")

            print("\n正在导入十九畏配伍禁忌数据...")
            for main_drug, conflict_drugs, reason in nineteen_antagonisms:
                for target_drug in conflict_drugs:
                    session.run(
                        query,
                        drug1=main_drug,
                        drug2=target_drug,
                        type="十九畏",
                        reason=reason,
                    )
                    print(f"  {main_drug} <-> {target_drug}")

        print("\n配伍禁忌数据导入完成。")


if __name__ == "__main__":
    injector = TCMKnowledgeInjector(
        settings.NEO4J_URI,
        settings.NEO4J_USER,
        settings.NEO4J_PASSWORD,
    )
    injector.inject_conflicts()
    injector.close()
