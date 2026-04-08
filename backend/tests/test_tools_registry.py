"""工具注册表测试 (TOOL-06)。"""

import pytest

from app.tools import ALL_TOOLS
from app.tools.drug_tools import (
    check_drug_conflicts,
    search_drug_by_name,
    search_drugs_by_symptom,
)
from app.tools.image_tools import analyze_tongue_image, identify_herb_image
from app.tools.retrieval_tools import find_formulas, get_reasoning_path, retrieve_hybrid
from app.tools.user_tools import get_constitution_profile


@pytest.mark.unit
def test_all_tools_registered():
    """TOOL-06: ALL_TOOLS 包含全部 9 个工具函数。"""
    assert len(ALL_TOOLS) == 9


@pytest.mark.unit
def test_all_tools_contains_expected_tools():
    """TOOL-06: 注册表包含每个预期的工具。"""
    expected_tools = [
        search_drug_by_name,
        search_drugs_by_symptom,
        check_drug_conflicts,
        get_constitution_profile,
        retrieve_hybrid,
        get_reasoning_path,
        find_formulas,
        identify_herb_image,
        analyze_tongue_image,
    ]

    for tool in expected_tools:
        assert tool in ALL_TOOLS


@pytest.mark.unit
def test_all_tools_are_callable():
    """ALL_TOOLS 中的所有项均为可调用的工具函数。"""
    for tool in ALL_TOOLS:
        # LangChain tools have .invoke method
        assert hasattr(tool, "invoke") or callable(tool)


@pytest.mark.unit
def test_all_tools_have_names():
    """LangChain @tool 装饰的函数具有 .name 属性。"""
    for tool in ALL_TOOLS:
        # LangChain StructuredTool has .name
        assert hasattr(tool, "name")


@pytest.mark.unit
def test_registry_import_succeeds():
    """注册表可被导入用于 Agent 绑定。"""
    from app.tools import ALL_TOOLS as imported_tools

    assert imported_tools is not None
    assert len(imported_tools) == 9


@pytest.mark.unit
def test_tool_order_matches_requirement_sequence():
    """工具按 TOOL-01 到 TOOL-05 + GRPH-01/02 + MULT-01/03 排序。"""
    expected_order = [
        search_drug_by_name,  # TOOL-01
        search_drugs_by_symptom,  # TOOL-02
        check_drug_conflicts,  # TOOL-03
        get_constitution_profile,  # TOOL-04
        retrieve_hybrid,  # TOOL-05
        get_reasoning_path,  # GRPH-01
        find_formulas,  # GRPH-02
        identify_herb_image,  # MULT-01
        analyze_tongue_image,  # MULT-03
    ]

    assert ALL_TOOLS == expected_order
