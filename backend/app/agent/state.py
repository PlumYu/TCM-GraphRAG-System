from typing import Annotated, TypedDict

from langgraph.graph.message import add_messages


class AgentState(TypedDict):
    """
    ReAct Agent 状态 (AGNT-01, AGNT-04).

    用于 ReAct 循环的状态管理，支持多轮工具调用和状态追踪。
    """

    messages: Annotated[list, add_messages]  # 对话消息历史
    question: str  # 原始问题
    iterations: int  # 当前迭代次数
    max_iterations: int  # 最大迭代次数 (AGNT-04)
    tool_call_history: list[dict]  # 已调用工具历史 (D-05)
    conflicts_checked: bool  # 冲突检测完成标志 (D-03, AGNT-02)
    is_chat: bool  # 闲聊标志
    entities: list[str]  # 提取的实体
    user_id: int  # 当前用户 ID（供工具获取体质等信息）
