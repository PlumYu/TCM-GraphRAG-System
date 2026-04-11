from typing import TypedDict, List, Optional

class GraphState(TypedDict):
    """
    表示 GraphRAG 工作流的状态 (新增分诊追问机制)
    """
    question: str                  # 用户的原始提问
    
    # --- 新增：分诊大夫的诊断意见 ---
    needs_clarification: Optional[bool]  # 是否需要进一步追问？(True/False)
    clarify_msg: Optional[str]           # 如果需要追问，追问的具体话术
    is_chat: Optional[bool]
    is_tongue: Optional[bool]           # 新增：是否为舌诊/体质判断意图
    # --- 原有的药师与图谱检索状态 ---
    entities: Optional[List[str]]  # 从问题中提取出的中医实体（比如：["人参", "气虚"]）
    graph_context: Optional[str]   # 从 Neo4j 图谱中检索到的上下文信息
    answer: Optional[str]          # 大模型最终生成的回答