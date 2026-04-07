import logging

from neo4j import AsyncGraphDatabase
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
        self.driver = AsyncGraphDatabase.driver(
            self.uri, auth=(self.user, self.password)
        )

    async def close(self) -> None:
        """关闭连接"""
        await self.driver.close()

    @_neo4j_retry
    async def find_drugs_by_symptom(
        self, symptom_name: str
    ) -> list[dict[str, str | int]]:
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
            async with self.driver.session() as session:
                result = await session.run(query, symptom=symptom_name)
                return [
                    {
                        "drug_name": record["drug_name"],
                        "neo4j_id": record["neo4j_id"],
                    }
                    async for record in result
                ]
        except (ServiceUnavailable, SessionExpired, ConnectionError, OSError):
            raise  # Let tenacity handle transient errors
        except Exception as e:
            logger.error(
                "图谱查询出错", extra={"error": str(e), "symptom": symptom_name}
            )
            return []

    @_neo4j_retry
    async def get_drug_details(self, drug_name: str) -> dict:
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
            async with self.driver.session() as session:
                result = await session.run(query, drug_name=drug_name)
                record = await result.single()
                if record and record["drug"]:
                    return {
                        "drug": record["drug"],
                        "neo4j_id": record["neo4j_id"],
                        "ingredients": record["ingredients"],
                        "symptoms": record["symptoms"],
                    }
                return None
        except (ServiceUnavailable, SessionExpired, ConnectionError, OSError):
            raise  # Let tenacity handle transient errors
        except Exception as e:
            logger.error("图谱查询出错", extra={"error": str(e), "drug": drug_name})
            return None

    @_neo4j_retry
    async def get_visual_graph(self, keyword: str) -> dict:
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
            async with self.driver.session() as session:
                result = await session.run(query, keyword=keyword)
                async for record in result:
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
    async def detect_conflicts_in_text(self, user_text: str) -> list:
        """
        风控雷达：直接用 Neo4j 扫描用户输入的纯文本，寻找冲突组合。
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
            async with self.driver.session() as session:
                result = await session.run(query, text=user_text)
                async for record in result:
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

    @_neo4j_retry
    async def get_reasoning_path(self, symptom: str) -> list[dict]:
        """Query 5-hop reasoning path: Symptom->SyndromeType->TreatmentMethod->Formula->Drug.

        Per D-09: Fixed 5-hop chain Cypher query for deterministic, performant traversal.
        """
        query = """
        MATCH (s:Symptom)-[:INDICATES]->(st:SyndromeType)
              -[:APPLIES]->(tm:TreatmentMethod)
              -[:PRESCRIBES]->(f:Formula)
              -[:COMPOSED_OF]->(d:Drug)
        WHERE s.name CONTAINS $symptom
        RETURN DISTINCT s.name AS symptom,
               st.name AS syndrome_type,
               tm.name AS treatment_method,
               f.name AS formula,
               collect(DISTINCT d.name) AS drugs
        LIMIT 10
        """
        try:
            async with self.driver.session() as session:
                result = await session.run(query, symptom=symptom)
                return [
                    {
                        "symptom": record["symptom"],
                        "syndrome_type": record["syndrome_type"],
                        "treatment_method": record["treatment_method"],
                        "formula": record["formula"],
                        "drugs": record["drugs"],
                    }
                    async for record in result
                ]
        except (ServiceUnavailable, SessionExpired, ConnectionError, OSError):
            raise
        except Exception as e:
            logger.error(
                "Reasoning path query failed",
                extra={"error": str(e), "symptom": symptom},
            )
            return []

    @_neo4j_retry
    async def find_formulas_by_symptoms(
        self,
        symptoms: list[str],
        constitution: str | None = None,
    ) -> list[dict]:
        """Find formulas matching symptoms, optionally filtering by constitution.

        Per D-10: Matches symptoms to syndromes to formulas.
        Per D-11: Filters out formulas containing drugs contraindicated for user constitution.
        """
        if not symptoms:
            return []

        # Build query with optional constitution filter (D-11)
        base_query = """
        MATCH (s:Symptom)-[:INDICATES]->(st:SyndromeType)
              -[:APPLIES]->(tm:TreatmentMethod)
              -[:PRESCRIBES]->(f:Formula)
        WHERE any(symptom IN $symptoms WHERE s.name CONTAINS symptom)
        WITH DISTINCT f, st
        OPTIONAL MATCH (f)-[:COMPOSED_OF]->(d:Drug)
        """

        if constitution:
            # D-11: Filter out formulas with contraindicated drugs
            base_query += """
            OPTIONAL MATCH (d)-[:CONTRAINDICATED_FOR]->(c:Constitution {name: $constitution})
            WITH f, st, collect(DISTINCT d.name) AS drugs,
                 collect(DISTINCT c.name) AS contra_constitutions
            WHERE size(contra_constitutions) = 0
            """
        else:
            base_query += """
            WITH f, st, collect(DISTINCT d.name) AS drugs
            """

        base_query += """
        RETURN f.name AS formula,
               f.description AS description,
               st.name AS syndrome_type,
               drugs
        LIMIT 10
        """

        try:
            params: dict = {"symptoms": symptoms}
            if constitution:
                params["constitution"] = constitution
            async with self.driver.session() as session:
                result = await session.run(base_query, **params)
                return [
                    {
                        "formula": record["formula"],
                        "description": record["description"],
                        "syndrome_type": record["syndrome_type"],
                        "drugs": record["drugs"],
                    }
                    async for record in result
                ]
        except (ServiceUnavailable, SessionExpired, ConnectionError, OSError):
            raise
        except Exception as e:
            logger.error(
                "Formula query failed",
                extra={"error": str(e), "symptoms": symptoms},
            )
            return []

    @_neo4j_retry
    async def get_contraindicated_drugs_for_constitution(
        self,
        constitution: str,
    ) -> set[str]:
        """Get drug names contraindicated for a given constitution type.

        Per D-11: Query CONTRAINDICATED_FOR relationships.
        """
        query = """
        MATCH (d:Drug)-[:CONTRAINDICATED_FOR]->(c:Constitution {name: $constitution})
        RETURN DISTINCT d.name AS drug_name
        """
        try:
            async with self.driver.session() as session:
                result = await session.run(query, constitution=constitution)
                return {record["drug_name"] async for record in result}
        except (
            ServiceUnavailable,
            SessionExpired,
            ConnectionError,
            OSError,
        ):
            raise
        except Exception as e:
            logger.error(
                "Constitution contraindication query failed",
                extra={
                    "error": str(e),
                    "constitution": constitution,
                },
            )
            return set()
