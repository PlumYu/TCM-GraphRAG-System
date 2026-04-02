"""Tool registry for TCM agent (TOOL-06).

ALL_TOOLS collects all @tool decorated functions for Agent binding.
Usage in Phase 4:
    from langgraph.prebuilt import create_react_agent
    from app.tools import ALL_TOOLS
    agent = create_react_agent(llm, ALL_TOOLS)
"""

from app.tools.drug_tools import (
    check_drug_conflicts,
    search_drug_by_name,
    search_drugs_by_symptom,
)
from app.tools.retrieval_tools import retrieve_hybrid
from app.tools.user_tools import get_constitution_profile

__all__ = [
    "ALL_TOOLS",
    "search_drug_by_name",
    "search_drugs_by_symptom",
    "check_drug_conflicts",
    "get_constitution_profile",
    "retrieve_hybrid",
]

# Tool registry for create_react_agent()
ALL_TOOLS = [
    search_drug_by_name,
    search_drugs_by_symptom,
    check_drug_conflicts,
    get_constitution_profile,
    retrieve_hybrid,
]
