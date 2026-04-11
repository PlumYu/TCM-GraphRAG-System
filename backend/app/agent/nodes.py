import os
from typing import List
from pydantic import BaseModel, Field
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from neo4j import GraphDatabase
from .state import GraphState
from app.core.config import settings

# ==========================================
# 1. 数据库配置与初始化
# ==========================================
# 创建 Neo4j 的驱动实例，这个 driver 会在整个应用的生命周期中复用，负责和图数据库通信
driver = GraphDatabase.driver(settings.NEO4J_URI, auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD))

# ==========================================
# 2. 大模型配置 (Qwen)
# ==========================================
# 初始化通义千问大模型
llm = ChatOpenAI(
    api_key=os.getenv("DASHSCOPE_API_KEY"),
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
    model="qwen-plus",
    temperature=0  # 设置为0，保证输出的稳定性，避免大模型"随机发挥"，这对信息抽取至关重要
)

# ------------------------------------------
# [新增] 节点 A：分诊大夫 (Triage) 所需的结构与绑定
# ------------------------------------------
class TriageDecision(BaseModel):
    """定义分诊大夫输出的数据结构"""
    needs_clarification: bool = Field(description="用户的问题或症状是否过于模糊，必须进一步追问细节？")
    is_chat: bool = Field(description="用户是否在进行日常闲聊、非医疗目的的对话？")
    is_tongue: bool = Field(description="用户是否在请求看舌头、舌诊、判断体质？包括发送舌头照片或描述舌象特征。")
    clarify_msg: str = Field(description="如果需要追问，请给出专业的反问话术；否则留空。")

# 让 LLM 强制按照 TriageDecision 的格式输出 JSON
triage_llm = llm.with_structured_output(TriageDecision)

# ------------------------------------------
# [原有] 节点 B：实体提取 (药师) 所需的结构与绑定
# ------------------------------------------
class TCMEntities(BaseModel):
    """定义实体提取输出的数据结构：提取到的中医实体列表"""
    entities: List[str] = Field(description="提取出的中医实体列表，包括：中药材、病症、穴位、方剂、中医理论名词等。如果没有找到，返回空列表。")

# 让 LLM 强制按照 TCMEntities 的格式输出 JSON
structured_llm = llm.with_structured_output(TCMEntities)


# ==========================================
# 3. LangGraph 工作流节点 (Nodes) 业务逻辑定义
# ==========================================

# ------------------------------------------
# [新增节点] 1. 分诊大夫：负责评估问题质量
# ------------------------------------------
def triage_node(state: GraphState) -> dict:
    """
    负责意图识别：将流量分发给 [闲聊] 或 [问药]。
    """
    question = state["question"]
    print(f"--- [Agent Node] 分诊大夫 --- 正在识别意图: {question}")
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", """你是一个中医诊室的分诊助手。你需要判断用户的意图，分为三类：

        1. 【舌诊/体质意图 (is_tongue=True)】（优先判断）：
           - 用户发送了舌头照片，或提到"看舌头""舌诊""舌苔""舌象"。
           - 用户在询问自己是什么体质、想测体质。
           - 用户在描述舌头特征（舌红、苔白、裂纹等）并询问含义。
           - 对话上下文正在进行舌诊体质分析的多轮追问。
           注意：is_tongue=True 时，is_chat 必须为 False。

        2. 【闲聊意图 (is_chat=True)】：
           - 用户在打招呼、分享心情、聊日常话题。
           - 用户在聊学校、考研、就业等非医疗话题。
           - 用户在讨论非医疗图片、询问你的功能。
           - 如果无法确定，优先判定为闲聊。

        3. 【问药/医疗意图 (is_chat=False, is_tongue=False)】：
           - 用户明确描述身体症状（头晕、胃痛、失眠等）。
           - 用户明确询问某种中成药或药材的功效、用法、禁忌。
           - 用户明确咨询用药方案。

        【拦截规则】：
           - 只有在医疗意图且描述极度模糊时，才设置 needs_clarification=True。
           - 闲聊和舌诊意图下，needs_clarification 永远为 False。
        """),
        ("user", "{question}")
    ])

    chain = prompt | triage_llm
    decision = chain.invoke({"question": question})

    intent = '[舌诊]' if decision.is_tongue else ('[闲聊]' if decision.is_chat else '[医疗]')
    print(f"   -> 意图判定: {intent}")

    return {
        "needs_clarification": decision.needs_clarification,
        "is_chat": decision.is_chat,
        "is_tongue": decision.is_tongue,
        "clarify_msg": decision.clarify_msg
    }

# ------------------------------------------
# [原有节点] 2. 实体提取：负责从问题中抠出关键词
# ------------------------------------------
def extract_entities(state: GraphState) -> dict:
    """
    拿着用户清晰的提问，去提取出里面的专有名词（药名、病名），准备去查数据库。
    """
    question = state["question"]
    print(f"--- [Agent Node] 提取实体 --- 正在分析: {question}")
    
    # 构建实体提取专家的提示词
    prompt = ChatPromptTemplate.from_messages([
        ("system", "你是一个专业的中医知识图谱信息抽取专家。你的任务是从用户的提问中，精准提取出所有的核心中医实体，以便后续去图数据库中检索。只提取名词实体，不要提取动词或无关词汇。"),
        ("user", "{question}")
    ])
    
    # 将 prompt 和 结构化输出的 LLM 串联
    chain = prompt | structured_llm
    # 执行推理，返回提取到的实体列表
    result = chain.invoke({"question": question})
    
    # 更新状态：把实体列表塞进 state 的 'entities' 字段
    return {"entities": result.entities}

# ------------------------------------------
# [原有节点] 3. 图谱检索：拿着实体去 Neo4j 捞数据
# ------------------------------------------
def retrieve_from_neo4j(state: GraphState) -> dict:
    """
    拿着提取出的中医实体，生成 Cypher 语句去 Neo4j 数据库里查询它们的关联节点和关系。
    """
    # 从上一个节点的状态中获取实体列表，如果没有则默认空列表
    entities = state.get("entities", [])
    print(f"--- [Agent Node] 图谱检索 --- 匹配实体: {entities}")
    
    # 防御机制：如果啥也没提取出来，直接返回提示，不再去查库
    if not entities:
        return {"graph_context": "未提取到有效实体，无法检索图谱。"}

    # Cypher 查询语句：
    # 1. MATCH (n) WHERE n.name IN $entities：找到名字在我们实体列表中的节点 n
    # 2. MATCH (n)-[r]-(m)：找到所有和节点 n 有直接关系 r 的节点 m
    # 3. RETURN ...：返回两端的节点标签、节点名称，以及它们的关系类型。限制最多返回50条防止大模型上下文爆栈。
    query = """
    UNWIND $entities AS entity
    MATCH (n) 
    WHERE n.name CONTAINS entity  // 👈 核心改动：逐个提取实体进行模糊包含匹配
    MATCH (n)-[r]-(m)
    RETURN labels(n)[0] AS n_label, n.name AS n_name,
           type(r) AS rel_type,
           labels(m)[0] AS m_label, m.name AS m_name
    LIMIT 50
    """
    
    context_list = []
    # 标签映射字典 (如果图谱里新加了其他 Label，可以直接往这里补充)
    label_map = {"Drug": "药品", "Ingredient": "成分", "Symptom": "主治/症状", "Syndrome": "证候"}
    # 关系映射字典
    rel_map = {"CONTAINS": "包含成分", "TREATS": "可以治疗", "CONFLICTS_WITH": "配伍禁忌", "INDICATES": "指向证候", "TREATS_SYNDROME": "对证治疗"}

    # 开启一个数据库会话 (session)
    with driver.session() as session:
        # 真正执行查询，传入实体列表作为参数
        results = session.run(query, entities=entities)

        # 遍历查询结果，把 Neo4j 里的英文标签翻译成人类能读懂的中文
        for record in results:
            # 获取翻译后的中文词，如果没有匹配到就用原英文
            n_cn = label_map.get(record["n_label"], record["n_label"])
            m_cn = label_map.get(record["m_label"], record["m_label"])
            rel_cn = rel_map.get(record["rel_type"], record["rel_type"])

            # 拼接成一句清晰的中医事实描述，例如：药品【人参】 可以治疗 主治/症状【气虚】
            fact = f"{n_cn}【{record['n_name']}】 {rel_cn} {m_cn}【{record['m_name']}】"
            context_list.append(fact)

        # --- 证候维度检索：为每个实体查询关联的证候信息 ---
        syndrome_query = """
        UNWIND $entities AS entity
        MATCH (syn:Syndrome)
        WHERE syn.name CONTAINS entity
        OPTIONAL MATCH (syn)<-[:INDICATES]-(s:Symptom)
        OPTIONAL MATCH (syn)<-[:TREATS_SYNDROME]-(d:Drug)
        RETURN syn.name AS syndrome_name,
               collect(DISTINCT s.name) AS symptoms,
               collect(DISTINCT d.name) AS drugs
        """
        syn_results = session.run(syndrome_query, entities=entities)
        for record in syn_results:
            syn_name = record["syndrome_name"]
            symptoms = [s for s in record["symptoms"] if s]
            drugs = [d for d in record["drugs"] if d]
            if symptoms or drugs:
                fact = f"证候【{syn_name}】"
                if symptoms:
                    fact += f"的常见症状包括：{'、'.join(symptoms[:8])}"
                if drugs:
                    fact += f"，推荐用药：{'、'.join(drugs[:5])}"
                context_list.append(fact)

    # 利用 set 进行去重，防止图谱中双向关系导致查出重复内容
    unique_context = list(set(context_list))
    
    # 如果查到了有效数据，就把它们用分号和换行符拼起来，形成一段结构化文本
    if unique_context:
        graph_context = "；\n".join(unique_context)
    else:
        graph_context = "图谱中未检索到相关关联信息。"
        
    # 更新状态：把组装好的图谱文本塞进 state 的 'graph_context' 字段，供主控台调用
    return {"graph_context": graph_context}