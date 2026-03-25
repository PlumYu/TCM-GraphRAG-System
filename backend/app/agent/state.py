from typing import TypedDict, List, Optional

class GraphState(TypedDict):
    """
    表示 GraphRAG 工作流的状态
    """
    question: str                  # 用户的原始提问
    entities: Optional[List[str]]  # 从问题中提取出的中医实体（比如：["人参", "气虚"]）
    graph_context: Optional[str]   # 从 Neo4j 图谱中检索到的上下文信息
    answer: Optional[str]          # 大模型最终生成的回答