import logging

from neo4j import GraphDatabase
from neo4j.exceptions import ServiceUnavailable, SessionExpired
from tenacity import (
    before_sleep_log,
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.core.config import settings

logger = logging.getLogger(__name__)

_neo4j_retry = retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=0.5, min=0.5, max=2),
    retry=retry_if_exception_type(
        (ServiceUnavailable, SessionExpired, ConnectionError, OSError)
    ),
    before_sleep=before_sleep_log(logger, logging.WARNING),
    reraise=True,
)


class TCMGraphService:
    def __init__(self):
        # Neo4j 连接从 Settings 获取，不再硬编码
        self.uri = settings.NEO4J_URI
        self.user = settings.NEO4J_USER
        self.password = settings.NEO4J_PASSWORD
        self.driver = GraphDatabase.driver(self.uri, auth=(self.user, self.password))

    def close(self):
        """关闭连接"""
        self.driver.close()

    @_neo4j_retry
    def find_drugs_by_symptom(self, symptom_name: str) -> list[dict[str, str | int]]:
        """
        绝招一：对症下药
        顺着 [:TREATS] (主治) 的连线，找出能治这个病的所有药
        """
        query = """
        MATCH (d:Drug)-[:TREATS]->(s:Symptom)
        WHERE s.name CONTAINS $symptom
        RETURN DISTINCT d.name AS drug_name, id(d) AS neo4j_id
        LIMIT 10
        """
        try:
            with self.driver.session() as session:
                result = session.run(query, symptom=symptom_name)
                return [
                    {
                        "drug_name": record["drug_name"],
                        "neo4j_id": record["neo4j_id"],
                    }
                    for record in result
                ]
        except (ServiceUnavailable, SessionExpired, ConnectionError, OSError):
            raise  # Let tenacity handle transient errors
        except Exception as e:
            logger.error(
                "图谱查询出错", extra={"error": str(e), "symptom": symptom_name}
            )
            return []

    @_neo4j_retry
    def get_drug_details(self, drug_name: str) -> dict:
        """
        绝招二：刨根问底
        顺着 [:CONTAINS] (包含) 和 [:TREATS] (主治) 的连线，扒出这个药的祖宗十八代
        """
        query = """
        MATCH (d:Drug)
        WHERE d.name CONTAINS $drug_name
        OPTIONAL MATCH (d)-[:CONTAINS]->(i:Ingredient)
        OPTIONAL MATCH (d)-[:TREATS]->(s:Symptom)
        RETURN d.name AS drug,
               id(d) AS neo4j_id,
               collect(DISTINCT i.name) AS ingredients,
               collect(DISTINCT s.name) AS symptoms
        LIMIT 1
        """
        try:
            with self.driver.session() as session:
                result = session.run(query, drug_name=drug_name).single()
                if result and result["drug"]:
                    return {
                        "drug": result["drug"],
                        "neo4j_id": result["neo4j_id"],
                        "ingredients": result["ingredients"],
                        "symptoms": result["symptoms"],
                    }
                return None
        except (ServiceUnavailable, SessionExpired, ConnectionError, OSError):
            raise  # Let tenacity handle transient errors
        except Exception as e:
            logger.error("图谱查询出错", extra={"error": str(e), "drug": drug_name})
            return None

    @_neo4j_retry
    def get_visual_graph(self, keyword: str) -> dict:
        """
        绝招三：可视化图谱提取
        根据关键词，把周围相关的节点和连线全部打包成前端绘图需要的格式
        """
        # 查询包含该关键词的节点，以及它的一度关联节点（限制 50 条连线防卡死）
        query = """
            MATCH (n)-[r]-(m)
            WHERE n.name CONTAINS $keyword OR m.name CONTAINS $keyword
            RETURN n.name AS source, labels(n)[0] AS source_label, 
                type(r) AS rel_type, 
                m.name AS target, labels(m)[0] AS target_label
            LIMIT 50
            """
        nodes_dict = {}
        links = []
        try:
            with self.driver.session() as session:
                result = session.run(query, keyword=keyword)
                for record in result:
                    s_name = record["source"]
                    s_label = record["source_label"]
                    t_name = record["target"]
                    t_label = record["target_label"]
                    r_type = record["rel_type"]

                    # 收集去重后的节点
                    if s_name not in nodes_dict:
                        nodes_dict[s_name] = {
                            "id": s_name,
                            "name": s_name,
                            "category": s_label,
                        }
                    if t_name not in nodes_dict:
                        nodes_dict[t_name] = {
                            "id": t_name,
                            "name": t_name,
                            "category": t_label,
                        }

                    # 收集连线
                    links.append(
                        {
                            "source": s_name,
                            "target": t_name,
                            "value": r_type,
                            "label": {
                                "show": True,
                                "formatter": r_type,
                            },  # 让连线上显示字
                        }
                    )

            return {"nodes": list(nodes_dict.values()), "links": links}
        except (ServiceUnavailable, SessionExpired, ConnectionError, OSError):
            raise  # Let tenacity handle transient errors
        except Exception as e:
            logger.error(
                "可视化图谱查询出错", extra={"error": str(e), "keyword": keyword}
            )
            return {"nodes": [], "links": []}

    @_neo4j_retry
    def detect_conflicts_in_text(self, user_text: str) -> list:
        """
        🚀 风控雷达：直接用 Neo4j 扫描用户输入的纯文本，寻找冲突组合！
        """
        if not user_text:
            return []

        # Cypher 直接判断用户文本里是否同时包含有冲突关系的两个药名
        query = """
        MATCH (d1:Drug)-[r:CONFLICTS_WITH]->(d2:Drug)
        // 使用 CONTAINS 直接做子串匹配，省去了复杂的 NLP 实体识别步骤
        WHERE $text CONTAINS d1.name AND $text CONTAINS d2.name
        RETURN d1.name AS drug1, d2.name AS drug2, r.type AS type, r.reason AS reason
        """

        conflicts = []
        try:
            with self.driver.session() as session:
                result = session.run(query, text=user_text)
                for record in result:
                    # 使用 set 去重（防止 d1->d2 和 d2->d1 被算作两次）
                    conflict_pair = tuple(sorted([record["drug1"], record["drug2"]]))
                    conflict_info = {
                        "drugs": conflict_pair,
                        "type": record["type"],
                        "reason": record["reason"],
                    }
                    if conflict_info not in conflicts:
                        conflicts.append(conflict_info)

            return conflicts
        except (ServiceUnavailable, SessionExpired, ConnectionError, OSError):
            raise  # Let tenacity handle transient errors
        except Exception as e:
            logger.error("风控雷达异常", extra={"error": str(e)})
            return []
