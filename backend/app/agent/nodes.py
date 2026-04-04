import logging
from typing import List

from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field

from app.services.graph_service import tcm_graph
from app.services.llm import llm_service

from .state import AgentState, GraphState

logger = logging.getLogger(__name__)

# ==========================================
# 1. 数据库配置与初始化
# ==========================================
# Neo4j 连接复用 graph_service 单例的 driver，避免重复创建
driver = tcm_graph.driver

# ==========================================
# 2. 大模型配置 — 统一走 LLMService
# ==========================================
llm = llm_service.get_llm()


# ------------------------------------------
# [新增] 节点 A：分诊大夫 (Triage) 所需的结构与绑定
# ------------------------------------------
class TriageDecision(BaseModel):
    """定义分诊大夫输出的数据结构：是否需要追问，以及是否属于闲聊"""

    needs_clarification: bool = Field(
        description="用户的问题或症状是否过于模糊，必须进一步追问细节？"
    )
    is_chat: bool = Field(
        description="用户是否在进行日常打招呼、闲聊、吐槽或情感交流，而非具体的医疗咨询？"
    )
    clarify_msg: str = Field(
        description="如果需要追问，请给出专业的反问话术；如果是闲聊，可留空。"
    )


# 让 LLM 强制按照 TriageDecision 的格式输出 JSON
triage_llm = llm.with_structured_output(TriageDecision)


# ------------------------------------------
# [原有] 节点 B：实体提取 (药师) 所需的结构与绑定
# ------------------------------------------
class TCMEntities(BaseModel):
    """定义实体提取输出的数据结构：提取到的中医实体列表"""

    entities: List[str] = Field(
        description="提取出的中医实体列表，包括：中药材、病症、穴位、方剂、中医理论名词等。如果没有找到，返回空列表。"
    )


# 让 LLM 强制按照 TCMEntities 的格式输出 JSON
structured_llm = llm.with_structured_output(TCMEntities)


# ==========================================
# 3. LangGraph 工作流节点 (Nodes) 业务逻辑定义
# ==========================================


# ------------------------------------------
# [新增节点] 1. 分诊大夫：负责评估问题质量
# ------------------------------------------
async def triage_node(state: GraphState | AgentState) -> dict:
    """
    负责意图识别：将流量分发给 [闲聊] 或 [问药]。
    支持 GraphState 和 AgentState 两种状态类型。
    """
    # 从两种状态类型中提取问题
    if "messages" in state and state.get("messages"):
        # AgentState: 从最后一条用户消息或 state 中获取问题
        question = state.get("question", "")
        if not question:
            # 尝试从消息列表中提取
            from langchain_core.messages import HumanMessage

            for msg in reversed(state["messages"]):
                if isinstance(msg, HumanMessage):
                    question = msg.content
                    break
    else:
        # GraphState: question 是直接字段
        question = state.get("question", "")

    if not question:
        # 无问题时默认为非闲聊
        return {"is_chat": False, "needs_clarification": False, "clarify_msg": ""}

    logger.info("分诊大夫识别意图", extra={"node": "triage", "question": question})

    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                """你是一个中医诊室的分诊助手。你需要判断用户的意图：
        
        1. 【闲聊意图 (is_chat=True)】：
           - 用户在打招呼（你好、在吗）。
           - 用户在分享心情、吐槽工作、聊天气。
           - 用户在开玩笑或进行非医疗目的的对话。
        
        2. 【医疗意图 (is_chat=False)】：
           - 用户描述症状（头晕、胃痛）。
           - 用户询问某种中成药或药材。
           - 用户咨询体质调理。
           
        3. 【拦截规则】：
           - 只有在判定为医疗意图，且描述极度模糊（如只发一个词“疼”）时，才设置 needs_clarification=True。
           - 闲聊意图下，needs_clarification 永远为 False。
        """,
            ),
            ("user", "{question}"),
        ]
    )

    chain = prompt | triage_llm
    decision = await chain.ainvoke({"question": question})

    logger.info(
        "意图判定完成",
        extra={"node": "triage", "is_chat": decision.is_chat},
    )

    return {
        "needs_clarification": decision.needs_clarification,
        "is_chat": decision.is_chat,
        "clarify_msg": decision.clarify_msg,
    }


# ------------------------------------------
# [原有节点] 2. 实体提取：负责从问题中抠出关键词
# ------------------------------------------
async def extract_entities(state: GraphState) -> dict:
    """
    拿着用户清晰的提问，去提取出里面的专有名词（药名、病名），准备去查数据库。
    """
    question = state["question"]
    logger.info("提取实体", extra={"node": "extract", "question": question})

    # 构建实体提取专家的提示词
    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "你是一个专业的中医知识图谱信息抽取专家。你的任务是从用户的提问中，精准提取出所有的核心中医实体，以便后续去图数据库中检索。只提取名词实体，不要提取动词或无关词汇。",
            ),
            ("user", "{question}"),
        ]
    )

    # 将 prompt 和 结构化输出的 LLM 串联
    chain = prompt | structured_llm
    # 执行推理，返回提取到的实体列表
    result = await chain.ainvoke({"question": question})

    # 更新状态：把实体列表塞进 state 的 'entities' 字段
    return {"entities": result.entities}


# ------------------------------------------
# [原有节点] 3. 图谱检索：拿着实体去 Neo4j 捞数据
# ------------------------------------------
async def retrieve_from_neo4j(state: GraphState) -> dict:
    """
    拿着提取出的中医实体，生成 Cypher 语句去 Neo4j 数据库里查询它们的关联节点和关系。
    """
    import asyncio

    # 从上一个节点的状态中获取实体列表，如果没有则默认空列表
    entities = state.get("entities", [])
    logger.info("图谱检索", extra={"node": "retrieve", "entities": entities})

    # 防御机制：如果啥也没提取出来，直接返回提示，不再去查库
    if not entities:
        return {"graph_context": "未提取到有效实体，无法检索图谱。"}

    query = """
    UNWIND $entities AS entity
    MATCH (n)
    WHERE n.name CONTAINS entity
    MATCH (n)-[r]-(m)
    RETURN labels(n)[0] AS n_label, n.name AS n_name,
           type(r) AS rel_type,
           labels(m)[0] AS m_label, m.name AS m_name
    LIMIT 50
    """

    def _run_query() -> list[str]:
        context_list: list[str] = []
        with driver.session() as session:
            results = session.run(query, entities=entities)
            for record in results:
                label_map = {
                    "Drug": "药品",
                    "Ingredient": "成分",
                    "Symptom": "主治/症状",
                }
                rel_map = {
                    "CONTAINS": "包含成分",
                    "TREATS": "可以治疗",
                    "CONFLICTS_WITH": "配伍禁忌",
                }
                n_cn = label_map.get(record["n_label"], record["n_label"])
                m_cn = label_map.get(record["m_label"], record["m_label"])
                rel_cn = rel_map.get(record["rel_type"], record["rel_type"])
                fact = f"{n_cn}【{record['n_name']}】 {rel_cn} {m_cn}【{record['m_name']}】"
                context_list.append(fact)
        return context_list

    context_list = await asyncio.to_thread(_run_query)
    unique_context = list(set(context_list))

    if unique_context:
        graph_context = "；\n".join(unique_context)
    else:
        graph_context = "图谱中未检索到相关关联信息。"

    return {"graph_context": graph_context}


# ==========================================
# 4. ReAct Agent 节点 (AGNT-01, AGNT-04)
# ==========================================


async def agent_node(state: AgentState) -> dict:
    """
    ReAct Agent 节点：LLM 决定调用哪些工具（AGNT-01）。
    """
    from app.services.llm import llm_service
    from app.tools import ALL_TOOLS

    llm = llm_service.get_llm()
    llm_with_tools = llm.bind_tools(ALL_TOOLS)

    response = await llm_with_tools.ainvoke(state["messages"])

    # 更新迭代计数和工具调用历史
    new_history = []
    if hasattr(response, "tool_calls") and response.tool_calls:
        for tc in response.tool_calls:
            new_history.append({"name": tc["name"], "args": str(tc.get("args", {}))})

    logger.info(
        "Agent 节点执行完毕",
        extra={
            "iterations": state.get("iterations", 0) + 1,
            "tool_calls": len(new_history),
        },
    )

    return {
        "messages": [response],
        "iterations": state.get("iterations", 0) + 1,
    }


def should_continue(state: AgentState) -> str:
    """
    条件路由：决定下一步是工具调用、冲突守卫还是结束（AGNT-02, AGNT-04）。
    """
    last_message = state["messages"][-1]

    # 无工具调用 -> 检查是否需要冲突守卫
    if not hasattr(last_message, "tool_calls") or not last_message.tool_calls:
        # D-03: 检查是否包含药物名称且未检查冲突
        if _contains_drug_names(state) and not state.get("conflicts_checked", False):
            return "conflict_guard"
        return "end"

    # D-04: max_steps 检查
    if state.get("iterations", 0) >= state.get("max_iterations", 5):
        return "end"  # 优雅降级

    # D-05: 重复工具调用检测
    for tc in last_message.tool_calls:
        call_sig = {"name": tc["name"], "args": str(tc.get("args", {}))}
        if call_sig not in state.get("tool_call_history", []):
            return "tools"  # 有新工具调用

    return "end"  # 所有调用都是重复的


def _contains_drug_names(state: AgentState) -> bool:
    """检查最后一条消息是否包含药物名称"""
    last_message = state["messages"][-1]
    if not hasattr(last_message, "content"):
        return False

    content = last_message.content or ""
    return any(kw in content for kw in DRUG_LIST)


# ==========================================
# 5. 状态守卫：配伍禁忌检测（AGNT-02）
# ==========================================

# 配伍禁忌检测用药物列表
DRUG_LIST = [
    "人参",
    "黄芪",
    "当归",
    "附子",
    "白术",
    "茯苓",
    "甘草",
    "川芎",
    "白芍",
    "熟地",
    "桂枝",
    "麻黄",
    "细辛",
    "干姜",
    "藜芦",
    "大戟",
    "甘遂",
    "芫花",
    "乌头",
    "半夏",
    "瓜蒌",
    "贝母",
    "白蔹",
    "白及",
    "硫黄",
    "朴硝",
    "水银",
    "砒霜",
]


def conflict_guard_node(state: AgentState) -> dict:
    """
    状态守卫：在含药物名称的回复前强制执行配伍禁忌检测（AGNT-02）。

    当回复中包含药物名称但 conflicts_checked 为 False 时，
    强制插入 check_drug_conflicts 工具调用。
    """
    last_message = state["messages"][-1]

    # 已检查过冲突，放行
    if state.get("conflicts_checked", False):
        return {}

    # 从消息中提取药物名称
    drug_names = _extract_drug_names_from_message(last_message)

    if not drug_names:
        return {}  # 无药物名称，放行

    # 强制插入 check_drug_conflicts 工具调用
    tool_call = {
        "name": "check_drug_conflicts",
        "args": {"drug_names": drug_names},
        "id": f"guard_{len(state.get('tool_call_history', []))}",
    }

    # 创建包含工具调用的 AI 消息
    from langchain_core.messages import AIMessage

    ai_message = AIMessage(content="", tool_calls=[tool_call])

    logger.info(
        "配伍禁忌守卫触发",
        extra={"drug_names": drug_names, "tool_call_id": tool_call["id"]},
    )

    return {"messages": [ai_message]}


def _extract_drug_names_from_message(message) -> list[str]:
    """从消息中提取药物名称。"""
    if not hasattr(message, "content") or not message.content:
        return []

    content = message.content
    return [drug for drug in DRUG_LIST if drug in content]


def update_state_after_tools(state: AgentState) -> dict:
    """工具执行后更新状态。"""
    updates: dict = {}

    # 将已执行的工具调用记录到历史中，用于 D-05 重复检测
    # 从消息中倒序查找触发这些工具调用的 AIMessage
    from langchain_core.messages import AIMessage

    new_history = list(state.get("tool_call_history", []))
    for msg in reversed(state["messages"]):
        if isinstance(msg, AIMessage) and hasattr(msg, "tool_calls") and msg.tool_calls:
            for tc in msg.tool_calls:
                sig = {"name": tc["name"], "args": str(tc.get("args", {}))}
                if sig not in new_history:
                    new_history.append(sig)
            break
    updates["tool_call_history"] = new_history

    # 如果 check_drug_conflicts 已返回结果，标记 conflicts_checked
    last_message = state["messages"][-1]
    if hasattr(last_message, "name") and last_message.name == "check_drug_conflicts":
        updates["conflicts_checked"] = True

    return updates
