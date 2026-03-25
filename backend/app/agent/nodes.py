import os
from typing import List
from pydantic import BaseModel, Field
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from dotenv import load_dotenv
from neo4j import GraphDatabase
from .state import GraphState

load_dotenv()

NEO4J_URI = os.getenv("NEO4J_URI", "neo4j://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "tcm_password_123")

driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))

class TCMEntities(BaseModel):
    entities: List[str] = Field(description="提取出的中医实体列表，包括：中药材、病症、穴位、方剂、中医理论名词等。如果没有找到，返回空列表。")

llm = ChatOpenAI(
    api_key=os.getenv("DASHSCOPE_API_KEY"),
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
    model="qwen-plus",
    temperature=0  
)
structured_llm = llm.with_structured_output(TCMEntities)

def extract_entities(state: GraphState) -> dict:
    question = state["question"]
    print(f"--- [Agent Node] 提取实体 --- 正在分析: {question}")
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", "你是一个专业的中医知识图谱信息抽取专家。你的任务是从用户的提问中，精准提取出所有的核心中医实体，以便后续去图数据库中检索。只提取名词实体，不要提取动词或无关词汇。"),
        ("user", "{question}")
    ])
    
    chain = prompt | structured_llm
    result = chain.invoke({"question": question})
    return {"entities": result.entities}

def retrieve_from_neo4j(state: GraphState) -> dict:
    entities = state.get("entities", [])
    print(f"--- [Agent Node] 图谱检索 --- 匹配实体: {entities}")
    
    if not entities:
        return {"graph_context": "未提取到有效实体，无法检索图谱。"}

    query = """
    MATCH (n) WHERE n.name IN $entities
    MATCH (n)-[r]-(m)
    RETURN labels(n)[0] AS n_label, n.name AS n_name,
           type(r) AS rel_type,
           labels(m)[0] AS m_label, m.name AS m_name
    LIMIT 50
    """
    
    context_list = []
    with driver.session() as session:
        results = session.run(query, entities=entities)
        for record in results:
            label_map = {"Drug": "药品", "Ingredient": "成分", "Symptom": "主治/症状"}
            rel_map = {"CONTAINS": "包含成分", "TREATS": "可以治疗", "CONFLICTS_WITH": "配伍禁忌"}
            
            n_cn = label_map.get(record["n_label"], record["n_label"])
            m_cn = label_map.get(record["m_label"], record["m_label"])
            rel_cn = rel_map.get(record["rel_type"], record["rel_type"])
            
            fact = f"{n_cn}【{record['n_name']}】 {rel_cn} {m_cn}【{record['m_name']}】"
            context_list.append(fact)
            
    unique_context = list(set(context_list))
    if unique_context:
        graph_context = "；\n".join(unique_context)
    else:
        graph_context = "图谱中未检索到相关关联信息。"
        
    return {"graph_context": graph_context}