from neo4j import GraphDatabase

class TCMGraphService:
    def __init__(self):
        # 初始化连接（和之前一样）
        self.uri = "neo4j://localhost:7687"
        self.user = "neo4j"
        self.password = "tcm_password_123"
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

# 实例化一个单例，方便后面在 FastAPI 里直接调用
tcm_graph = TCMGraphService()