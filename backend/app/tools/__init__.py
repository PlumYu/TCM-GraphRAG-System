"""中医 Agent 工具注册表（TOOL-06）。

ALL_TOOLS 收集所有 @tool 装饰的函数，用于 Agent 绑定。
用法（Phase 4）：
    from langgraph.prebuilt import create_react_agent
    from app.tools import ALL_TOOLS
    agent = create_react_agent(llm, ALL_TOOLS)

Service Registry（D-01 DI）：
    lifespan 启动时通过 register_services() 注入服务实例，
    工具函数通过 get_service() 获取，避免模块级单例导入。
"""

from app.tools.drug_tools import (
    check_drug_conflicts,
    search_drug_by_name,
    search_drugs_by_symptom,
)
from app.tools.image_tools import analyze_tongue_image, identify_herb_image
from app.tools.registry import (  # noqa: F401
    _service_registry,
    get_service,
    register_services,
)
from app.tools.retrieval_tools import find_formulas, get_reasoning_path, retrieve_hybrid
from app.tools.user_tools import get_constitution_profile

__all__ = [
    "ALL_TOOLS",
    "register_services",
    "get_service",
    "search_drug_by_name",
    "search_drugs_by_symptom",
    "check_drug_conflicts",
    "get_constitution_profile",
    "retrieve_hybrid",
    "get_reasoning_path",
    "find_formulas",
    "identify_herb_image",
    "analyze_tongue_image",
]

# create_react_agent() 的工具注册表
ALL_TOOLS = [
    search_drug_by_name,
    search_drugs_by_symptom,
    check_drug_conflicts,
    get_constitution_profile,
    retrieve_hybrid,
    get_reasoning_path,  # GRPH-01
    find_formulas,  # GRPH-02
    identify_herb_image,  # MULT-01
    analyze_tongue_image,  # MULT-03
]
