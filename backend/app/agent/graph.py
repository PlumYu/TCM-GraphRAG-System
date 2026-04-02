"""TCM Agent Graph definitions (AGNT-01, AGNT-04)."""

from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import ToolNode

from app.tools import ALL_TOOLS

from .nodes import (
    agent_node,
    conflict_guard_node,
    extract_entities,
    retrieve_from_neo4j,
    should_continue,
    triage_node,
    update_state_after_tools,
)
from .state import AgentState, GraphState

# ==========================================
# Legacy Graph (backward compatible)
# ==========================================


def route_triage(state: GraphState) -> str:
    """
    负责检查 'triage_node' 的输出，决定流向。
    """
    # 1. 新增分支：如果判定为闲聊意图
    if state.get("is_chat"):
        print("   [路由机制] -> 判定为日常闲聊，准备由 chat.py 开启陪聊模式。")
        return END  # 👈 这里直接 END，不跳节点了

    # 2. 原有逻辑：检查分诊大夫是否判定需要追问
    if state.get("needs_clarification"):
        print("   [路由机制] -> 触发追问分支，提前结束 Agent 图谱流转。")
        return END

    # 3. 原有逻辑：问题清晰，进入专业问药流程
    else:
        print("   [路由机制] -> 问题清晰，流转至 [提取实体] 节点。")
        return "extract_entities"


def build_tcm_graph():
    """Legacy graph builder (backward compatible)."""
    # 1. 初始化状态机
    workflow = StateGraph(GraphState)

    # 2. 注册所有"打工人"（节点）
    workflow.add_node("triage_node", triage_node)
    workflow.add_node("extract_entities", extract_entities)
    workflow.add_node("retrieve_from_neo4j", retrieve_from_neo4j)
    # 3. 设置大门（起点）：所有人必须先过分诊大夫这一关
    workflow.set_entry_point("triage_node")

    # ==========================================
    # 4. 接通"条件网线"（核心流转逻辑）
    # ==========================================
    workflow.add_conditional_edges(
        "triage_node",  # 数据从哪个节点出来
        route_triage,  # 经过哪个路由函数进行判断
        {
            # 路由函数的返回值 : 实际指向的下一个节点
            "extract_entities": "extract_entities",
            END: END,
        },
    )

    # 5. 接通"普通网线"（单向无脑流转）

    # 💊 专业路径：提取 -> 查图谱 -> 结束
    workflow.add_edge("extract_entities", "retrieve_from_neo4j")
    workflow.add_edge("retrieve_from_neo4j", END)

    # 6. 编译打包出厂
    app = workflow.compile()
    return app


# ==========================================
# ReAct Agent Graph (AGNT-01, AGNT-04)
# ==========================================


def route_triage_react(state: AgentState) -> str:
    """Triage 路由：闲聊直接结束，医疗进入 ReAct (D-02)."""
    if state.get("is_chat", False):
        return END
    return "agent"


def build_react_agent_graph():
    """构建 ReAct Agent StateGraph (AGNT-01, AGNT-02)."""
    builder = StateGraph(AgentState)

    # 注册节点
    builder.add_node("triage", triage_node)
    builder.add_node("agent", agent_node)
    builder.add_node("tools", ToolNode(ALL_TOOLS))
    builder.add_node("conflict_guard", conflict_guard_node)
    builder.add_node("update_state", update_state_after_tools)

    # 入口
    builder.add_edge(START, "triage")

    # Triage 分流 (D-02)
    builder.add_conditional_edges(
        "triage",
        route_triage_react,
        {END: END, "agent": "agent"},
    )

    # ReAct 循环
    builder.add_conditional_edges(
        "agent",
        should_continue,
        {"tools": "tools", "conflict_guard": "conflict_guard", "end": END},
    )

    # conflict_guard -> tools (execute check)
    builder.add_edge("conflict_guard", "tools")

    # tools -> update_state -> agent (loop back)
    builder.add_edge("tools", "update_state")
    builder.add_edge("update_state", "agent")

    return builder.compile()


# 向后兼容：默认导出 legacy graph
tcm_agent = build_tcm_graph()
