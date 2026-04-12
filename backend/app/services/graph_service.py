from neo4j import GraphDatabase
from app.core.config import settings

class TCMGraphService:
    def __init__(self):
        self.uri = settings.NEO4J_URI
        self.user = settings.NEO4J_USER
        self.password = settings.NEO4J_PASSWORD
        self.driver = GraphDatabase.driver(self.uri, auth=(self.user, self.password))

    def close(self):
        """关闭连接"""
        self.driver.close()

    def find_drugs_by_symptom(self, symptom_name: str) -> list:
        """
        绝招一：对症下药
        顺着 [:TREATS] (主治) 的连线，找出能治这个病的所有药
        """
        query = """
        MATCH (d:Drug)-[:TREATS]->(s:Symptom)
        WHERE s.name CONTAINS $symptom
        RETURN DISTINCT d.name AS drug_name
        LIMIT 10
        """
        try:
            with self.driver.session() as session:
                result = session.run(query, symptom=symptom_name)
                # 把查到的药名组装成一个列表
                return [record["drug_name"] for record in result]
        except Exception as e:
            print(f"❌ 图谱查询出错: {e}")
            return []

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
                        "ingredients": result["ingredients"],
                        "symptoms": result["symptoms"]
                    }
                return None
        except Exception as e:
            print(f"❌ 图谱查询出错: {e}")
            return None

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
                            nodes_dict[s_name] = {"id": s_name, "name": s_name, "category": s_label}
                        if t_name not in nodes_dict:
                            nodes_dict[t_name] = {"id": t_name, "name": t_name, "category": t_label}
                            
                        # 收集连线
                        links.append({
                            "source": s_name, 
                            "target": t_name, 
                            "value": r_type,
                            "label": {"show": True, "formatter": r_type} # 让连线上显示字
                        })
                        
                return {"nodes": list(nodes_dict.values()), "links": links}
            except Exception as e:
                print(f"❌ 可视化图谱查询出错: {e}")
                return {"nodes": [], "links": []}
            
    def get_visual_graph_for_entities(self, entities: list) -> dict:
        """
        根据实体列表查询一度关联，返回前端 ECharts 图谱数据
        """
        if not entities:
            return {"nodes": [], "links": []}
        query = """
        UNWIND $entities AS entity
        MATCH (n)
        WHERE n.name CONTAINS entity
        MATCH (n)-[r]-(m)
        RETURN n.name AS source, labels(n)[0] AS source_label,
               type(r) AS rel_type,
               m.name AS target, labels(m)[0] AS target_label
        LIMIT 30
        """
        nodes_dict = {}
        links = []
        try:
            with self.driver.session() as session:
                result = session.run(query, entities=entities)
                for record in result:
                    s_name = record["source"]
                    s_label = record["source_label"]
                    t_name = record["target"]
                    t_label = record["target_label"]
                    r_type = record["rel_type"]
                    if s_name not in nodes_dict:
                        nodes_dict[s_name] = {"id": s_name, "name": s_name, "category": s_label}
                    if t_name not in nodes_dict:
                        nodes_dict[t_name] = {"id": t_name, "name": t_name, "category": t_label}
                    links.append({
                        "source": s_name,
                        "target": t_name,
                        "value": r_type
                    })
            return {"nodes": list(nodes_dict.values()), "links": links}
        except Exception as e:
            print(f"❌ 实体图谱查询出错: {e}")
            return {"nodes": [], "links": []}

    def get_visual_graphs_per_entity(self, entities: list) -> list:
        """
        逐药查询一度关联，返回列表：[{drug: "药名", graphData: {nodes, links}}, ...]
        每个药独立一份图谱数据，前端可分开渲染
        """
        if not entities:
            return []
        results = []
        query = """
        MATCH (n)
        WHERE n.name CONTAINS $entity
        MATCH (n)-[r]-(m)
        RETURN n.name AS source, labels(n)[0] AS source_label,
               type(r) AS rel_type,
               m.name AS target, labels(m)[0] AS target_label
        LIMIT 20
        """
        try:
            with self.driver.session() as session:
                for entity in entities:
                    nodes_dict = {}
                    links = []
                    result = session.run(query, entity=entity)
                    for record in result:
                        s_name = record["source"]
                        s_label = record["source_label"]
                        t_name = record["target"]
                        t_label = record["target_label"]
                        r_type = record["rel_type"]
                        if s_name not in nodes_dict:
                            nodes_dict[s_name] = {"id": s_name, "name": s_name, "category": s_label}
                        if t_name not in nodes_dict:
                            nodes_dict[t_name] = {"id": t_name, "name": t_name, "category": t_label}
                        links.append({
                            "source": s_name,
                            "target": t_name,
                            "value": r_type
                        })
                    if nodes_dict:
                        results.append({
                            "drug": entity,
                            "graphData": {"nodes": list(nodes_dict.values()), "links": links}
                        })
        except Exception as e:
            print(f"❌ 逐药图谱查询出错: {e}")
        return results

    def find_similar_drugs(self, drug_name: str, top_n: int = 3) -> list:
        """
        基于共享成分计算 Jaccard 相似度，推荐平替药品
        """
        query = """
        MATCH (d1:Drug)-[:CONTAINS]->(i:Ingredient)<-[:CONTAINS]-(d2:Drug)
        WHERE d1.name CONTAINS $name AND d1 <> d2
        WITH d1, d2, count(i) AS shared
        MATCH (d1)-[:CONTAINS]->(i1:Ingredient)
        WITH d1, d2, shared, count(DISTINCT i1) AS total1
        MATCH (d2)-[:CONTAINS]->(i2:Ingredient)
        WITH d2, shared, total1, count(DISTINCT i2) AS total2
        WITH d2.name AS name, shared,
             toFloat(shared) / (total1 + total2 - shared) AS jaccard
        ORDER BY jaccard DESC
        LIMIT $top_n
        """
        try:
            with self.driver.session() as session:
                result = session.run(query, name=drug_name, top_n=top_n)
                return [
                    {"name": r["name"], "similarity": round(r["jaccard"] * 100, 1), "shared": r["shared"]}
                    for r in result
                ]
        except Exception as e:
            print(f"平替药查询出错: {e}")
            return []

    def detect_conflicts_by_ingredients(self, drug_names: list) -> list:
        """
        成分级配伍禁忌检测：先把中成药展开为成分，再查成分间的冲突关系。
        解决 "补肾斑龙片(含人参) vs 五灵脂" 这类药名无法直接匹配的问题。
        """
        if not drug_names or len(drug_names) < 2:
            return []
        query = """
        UNWIND $names AS drug_name
        MATCH (d:Drug)
        WHERE d.name CONTAINS drug_name
        OPTIONAL MATCH (d)-[:CONTAINS]->(i:Ingredient)
        WITH drug_name, d.name AS matched_drug,
             collect(DISTINCT i.name) AS ingredients
        RETURN drug_name, matched_drug, ingredients
        """
        # 构建 药名 -> 成分列表 的映射
        drug_ingredient_map = {}  # {输入药名: {matched_drug, ingredients[]}}
        try:
            with self.driver.session() as session:
                result = session.run(query, names=drug_names)
                for record in result:
                    input_name = record["drug_name"]
                    matched = record["matched_drug"]
                    ings = record["ingredients"]
                    if input_name not in drug_ingredient_map:
                        drug_ingredient_map[input_name] = {
                            "matched_drug": matched,
                            "ingredients": list(ings)
                        }
                    else:
                        drug_ingredient_map[input_name]["ingredients"].extend(ings)

                # 收集所有成分名 + 药名本身，做冲突检测
                all_items = set()
                for name in drug_names:
                    all_items.add(name)
                    if name in drug_ingredient_map:
                        all_items.update(drug_ingredient_map[name]["ingredients"])

                combined_text = " ".join(all_items)
                return self.detect_conflicts_in_text(combined_text)
        except Exception as e:
            print(f"❌ 成分级禁忌检测出错: {e}")
            return []

    def detect_conflicts_in_text(self, user_text: str) -> list:
        """
        🚀 风控雷达：直接用 Neo4j 扫描用户输入的纯文本，寻找冲突组合！
        """
        if not user_text:
            return []
            
        # 这个 Cypher 查询极其巧妙：直接判断用户的文本里是否同时包含有冲突关系的两个药名！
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
                        "reason": record["reason"]
                    }
                    if conflict_info not in conflicts:
                        conflicts.append(conflict_info)
                        
            return conflicts
        except Exception as e:
            print(f"❌ 风控雷达异常: {str(e)}")
            return []

# 实例化一个单例，方便后面在 FastAPI 里直接调用
tcm_graph = TCMGraphService()