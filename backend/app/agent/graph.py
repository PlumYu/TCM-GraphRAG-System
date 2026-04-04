"""TCM Agent 图定义：ReAct Agent 图。"""

import logging

from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import ToolNode

from app.tools import ALL_TOOLS

from .nodes import (
    agent_node,
    conflict_guard_node,
    should_continue,
    triage_node,
    update_state_after_tools,
)
from .state import AgentState

logger = logging.getLogger(__name__)


# ==========================================
# ReAct Agent Graph (AGNT-01, AGNT-04)
# ==========================================


def route_triage_react(state: AgentState) -> str:
    """Triage 路由：所有意图都进入 agent，闲聊由 agent 直接回复 (D-02)."""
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

    # Triage 分流 (D-02) - 所有意图都进入 agent
    builder.add_edge("triage", "agent")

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
