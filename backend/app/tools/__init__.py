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

from typing import Any

from app.tools.drug_tools import (
    check_drug_conflicts,
    search_drug_by_name,
    search_drugs_by_symptom,
)
from app.tools.retrieval_tools import retrieve_hybrid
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
]

# D-01: Service registry for agent tools (Pitfall 2 workaround)
_service_registry: dict[str, Any] = {}


def register_services(services: dict[str, Any]) -> None:
    """Populate service registry during lifespan. Called from main.py."""
    _service_registry.update(services)


def get_service(name: str) -> Any:
    """Get a service from the registry. Used by tool functions."""
    if name not in _service_registry:
        raise RuntimeError(
            f"Service '{name}' not registered. Is the app lifespan running?"
        )
    return _service_registry[name]


# create_react_agent() 的工具注册表
ALL_TOOLS = [
    search_drug_by_name,
    search_drugs_by_symptom,
    check_drug_conflicts,
    get_constitution_profile,
    retrieve_hybrid,
]
