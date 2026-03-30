from langgraph.graph import StateGraph, END
from .state import GraphState

# 引入我们刚才写好的三个节点
from .nodes import triage_node, extract_entities, retrieve_from_neo4j

# ==========================================
# 核心组件：路由决策大闸
# ==========================================
def route_triage(state: GraphState) -> str:
    """
    这是一个路由函数。它负责检查 'triage_node' 的输出状态，
    并决定下一步把数据流推向哪个节点。
    """
    # 检查状态字典里，分诊大夫是否判定需要追问
    if state.get("needs_clarification"):
        print("   [路由机制] -> 触发追问分支，提前结束 Agent 图谱流转。")
        # 返回 END，意味着终止图谱节点的向下流转，直接把当前数据返回给主程序
        return END
    else:
        print("   [路由机制] -> 问题清晰，流转至 [提取实体] 节点。")
        # 返回下一个节点的名称，让数据流向药师
        return "extract_entities"


def build_tcm_graph():
    # 1. 初始化状态机
    workflow = StateGraph(GraphState)

    # 2. 注册所有“打工人”（节点）
    workflow.add_node("triage_node", triage_node)
    workflow.add_node("extract_entities", extract_entities)
    workflow.add_node("retrieve_from_neo4j", retrieve_from_neo4j)

    # 3. 设置大门（起点）：所有人必须先过分诊大夫这一关
    workflow.set_entry_point("triage_node")

    # ==========================================
    # 4. 接通“条件网线”（核心流转逻辑）
    # ==========================================
    workflow.add_conditional_edges(
        "triage_node",         # 数据从哪个节点出来
        route_triage,          # 经过哪个路由函数进行判断
        {
            # 路由函数的返回值 : 实际指向的下一个节点
            END: END, 
            "extract_entities": "extract_entities" 
        }
    )

    # 5. 接通“普通网线”（单向无脑流转）
    # 如果走到了提取实体，那下一步必然是去查图谱，查完必然是结束。
    workflow.add_edge("extract_entities", "retrieve_from_neo4j")
    workflow.add_edge("retrieve_from_neo4j", END)

    # 6. 编译打包出厂
    app = workflow.compile()
    return app