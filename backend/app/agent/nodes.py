import logging
from typing import List

from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field

from .state import AgentState, MetricsAccumulator, TokenUsage

logger = logging.getLogger(__name__)


# ------------------------------------------
# [新增] 节点 A：分诊大夫 (Triage) 所需的结构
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


# ------------------------------------------
# [原有] 节点 B：实体提取 (药师) 所需的结构
# ------------------------------------------
class TCMEntities(BaseModel):
    """定义实体提取输出的数据结构：提取到的中医实体列表"""

    entities: List[str] = Field(
        description="提取出的中医实体列表，包括：中药材、病症、穴位、方剂、中医理论名词等。如果没有找到，返回空列表。"
    )


# ==========================================
# 3. LangGraph 工作流节点 (Nodes) 业务逻辑定义
# ==========================================


# ------------------------------------------
# [新增节点] 1. 分诊大夫：负责评估问题质量
# ------------------------------------------
async def triage_node(state: AgentState) -> dict:
    """
    负责意图识别：将流量分发给 [闲聊] 或 [问药]。
    """
    from app.tools import get_service

    # 从状态中提取问题
    question = state.get("question", "")
    if not question and "messages" in state and state.get("messages"):
        from langchain_core.messages import HumanMessage

        for msg in reversed(state["messages"]):
            if isinstance(msg, HumanMessage):
                question = msg.content
                break

    if not question:
        # 无问题时默认为非闲聊
        return {"is_chat": False, "needs_clarification": False, "clarify_msg": ""}

    logger.info("分诊大夫识别意图", extra={"node": "triage", "question": question})

    # D-01: Lazy service access via registry
    llm = get_service("llm_service").get_llm()
    triage_llm = llm.with_structured_output(TriageDecision)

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
           - 只有在判定为医疗意图，且描述极度模糊（如只发一个词"疼"）时，才设置 needs_clarification=True。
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

    # LLM-04: 闲聊用轻量模型，医疗问答用重型模型
    model_tier = "light" if decision.is_chat else "heavy"

    return {
        "needs_clarification": decision.needs_clarification,
        "is_chat": decision.is_chat,
        "clarify_msg": decision.clarify_msg,
        "model_tier": model_tier,
    }


# ==========================================
# 4. ReAct Agent 节点 (AGNT-01, AGNT-04)
# ==========================================


async def agent_node(state: AgentState) -> dict:
    """
    ReAct Agent 节点：LLM 决定调用哪些工具（AGNT-01）。
    """
    from app.tools import ALL_TOOLS, get_service

    # D-01: Lazy service access via registry
    # LLM-04: Route to model tier set by triage_node
    tier = state.get("model_tier", "heavy")
    llm = get_service("llm_service").get_llm(tier=tier)
    llm_with_tools = llm.bind_tools(ALL_TOOLS)

    response = await llm_with_tools.ainvoke(state["messages"])

    # D-14: Record token usage from AIMessage.usage_metadata
    token_usage: TokenUsage = {"input_tokens": 0, "output_tokens": 0}
    if hasattr(response, "usage_metadata") and response.usage_metadata:
        token_usage = {
            "input_tokens": response.usage_metadata.get("input_tokens", 0),
            "output_tokens": response.usage_metadata.get("output_tokens", 0),
        }

    # D-16: Accumulate in state metrics
    current_metrics = state.get("metrics", {"token_usage": [], "latency_ms": {}})
    token_history = list(current_metrics.get("token_usage", []))
    token_history.append(token_usage)
    updated_metrics: MetricsAccumulator = {
        "token_usage": token_history,
        "latency_ms": dict(current_metrics.get("latency_ms", {})),
    }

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
            "token_usage": token_usage,
            "model_tier": tier,
        },
    )

    return {
        "messages": [response],
        "iterations": state.get("iterations", 0) + 1,
        "metrics": updated_metrics,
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
