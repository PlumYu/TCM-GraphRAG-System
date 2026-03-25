from langgraph.graph import StateGraph, END
from .state import GraphState
from .nodes import extract_entities, retrieve_from_neo4j

def build_tcm_graph():
    workflow = StateGraph(GraphState)

    workflow.add_node("extract_entities", extract_entities)
    workflow.add_node("retrieve_from_neo4j", retrieve_from_neo4j)

    workflow.set_entry_point("extract_entities")  
    workflow.add_edge("extract_entities", "retrieve_from_neo4j") 
    workflow.add_edge("retrieve_from_neo4j", END) # 检索完直接把数据抛出去，不在这里生成对话

    app = workflow.compile()
    return app