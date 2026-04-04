from typing import Annotated, List, Optional, TypedDict

from langgraph.graph.message import add_messages


class GraphState(TypedDict):
    """
    表示 GraphRAG 工作流的状态 (新增分诊追问机制)
    """

    question: str  # 用户的原始提问

    # --- 新增：分诊大夫的诊断意见 ---
    needs_clarification: Optional[bool]  # 是否需要进一步追问？(True/False)
    clarify_msg: Optional[str]  # 如果需要追问，追问的具体话术
    is_chat: Optional[bool]
    # --- 原有的药师与图谱检索状态 ---
    entities: Optional[List[str]]  # 从问题中提取出的中医实体（比如：["人参", "气虚"]）
    graph_context: Optional[str]  # 从 Neo4j 图谱中检索到的上下文信息
    answer: Optional[str]  # 大模型最终生成的回答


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
