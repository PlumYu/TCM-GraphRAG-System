from langgraph.graph import StateGraph, END
from .state import GraphState

# 引入我们刚才写好的三个节点
from .nodes import triage_node, extract_entities, retrieve_from_neo4j

# ==========================================
# 核心组件：路由决策大闸
# ==========================================
def route_triage(state: GraphState) -> str:
    """
    负责检查 'triage_node' 的输出，决定流向。
    """
    # 1. 舌诊/体质分支
    if state.get("is_tongue"):
        print("   [路由机制] -> 判定为舌诊/体质分析，由 chat.py 开启体质辨识模式。")
        return END

    # 2. 闲聊分支
    if state.get("is_chat"):
        print("   [路由机制] -> 判定为日常闲聊，准备由 chat.py 开启陪聊模式。")
        return END

    # 3. 追问分支
    if state.get("needs_clarification"):
        print("   [路由机制] -> 触发追问分支，提前结束 Agent 图谱流转。")
        return END

    # 4. 专业问药流程
    else:
        print("   [路由机制] -> 问题清晰，流转至 [提取实体] 节点。")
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
            "extract_entities": "extract_entities",
            END: END
        }
    )

    # 5. 接通“普通网线”（单向无脑流转）

    # 💊 专业路径：提取 -> 查图谱 -> 结束
    workflow.add_edge("extract_entities", "retrieve_from_neo4j")
    workflow.add_edge("retrieve_from_neo4j", END)

    # 6. 编译打包出厂
    app = workflow.compile()
    return app