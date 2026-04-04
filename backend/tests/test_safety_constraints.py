"""安全约束测试 (SAFE-02, SAFE-03)。"""

import pytest

from app.agent.prompts import (
    DIAGNOSIS_KEYWORDS,
    MEDICAL_DISCLAIMER,
    PRESCRIPTION_KEYWORDS,
    build_system_prompt,
    format_memory_context,
    format_memory_notification,
    validate_safety,
)

# ==========================================
# SAFE-02: Medical disclaimer tests
# ==========================================


@pytest.mark.unit
def test_disclaimer_in_system_prompt():
    """SAFE-02: 医疗免责声明包含在系统提示中。"""
    prompt = build_system_prompt(memories=None, include_disclaimer=True)

    assert "医疗免责声明" in prompt
    assert "不构成医疗诊断或处方建议" in prompt


@pytest.mark.unit
def test_disclaimer_can_be_disabled():
    """免责声明可被禁用。"""
    prompt = build_system_prompt(memories=None, include_disclaimer=False)

    assert "医疗免责声明" not in prompt


@pytest.mark.unit
def test_disclaimer_content():
    """免责声明包含必要元素。"""
    assert "医疗诊断" in MEDICAL_DISCLAIMER
    assert "处方建议" in MEDICAL_DISCLAIMER
    assert "咨询专业中医师" in MEDICAL_DISCLAIMER


# ==========================================
# SAFE-03: Safety validation tests
# ==========================================


@pytest.mark.unit
def test_safety_validation_detects_diagnosis():
    """SAFE-03: 检测诊断关键词。"""
    for kw in DIAGNOSIS_KEYWORDS[:3]:  # Test first few
        response = f"Based on your description, {kw} cold."
        is_safe, violation = validate_safety(response)
        assert is_safe is False
        assert violation == "diagnosis"


@pytest.mark.unit
def test_safety_validation_detects_prescription():
    """SAFE-03: 检测处方关键词。"""
    for kw in PRESCRIPTION_KEYWORDS[:3]:
        response = f"I suggest you {kw} 3 grams."
        is_safe, violation = validate_safety(response)
        assert is_safe is False
        assert violation == "prescription"


@pytest.mark.unit
def test_safety_validation_passes_normal_response():
    """正常回复通过安全验证。"""
    response = (
        "Ren shen has qi-tonifying properties, suitable for qi deficiency constitution."
    )
    is_safe, violation = validate_safety(response)

    assert is_safe is True
    assert violation is None


@pytest.mark.unit
def test_diagnosis_keywords_not_empty():
    """诊断关键词列表非空。"""
    assert len(DIAGNOSIS_KEYWORDS) > 0


@pytest.mark.unit
def test_prescription_keywords_not_empty():
    """处方关键词列表非空。"""
    assert len(PRESCRIPTION_KEYWORDS) > 0


# ==========================================
# MEMO-02: Memory context injection tests
# ==========================================


@pytest.mark.unit
def test_memory_context_in_system_prompt():
    """MEMO-02: 记忆上下文注入到系统提示中。"""
    memories = {
        "constitution": "Qi deficiency constitution",
        "allergies": ["Pollen"],
        "preferences": ["Ren shen"],
        "history": [],
    }

    prompt = build_system_prompt(memories=memories, include_disclaimer=True)

    assert "Qi deficiency constitution" in prompt
    assert "Pollen" in prompt
    assert "Ren shen" in prompt


@pytest.mark.unit
def test_memory_context_format():
    """记忆上下文格式正确。"""
    memories = {
        "constitution": "Yang deficiency",
        "allergies": ["Seafood"],
        "preferences": [],
        "history": [],
    }

    context = format_memory_context(memories)

    assert "用户体质：Yang deficiency" in context
    assert "过敏史：Seafood" in context


@pytest.mark.unit
def test_memory_context_empty():
    """空记忆返回空字符串。"""
    context = format_memory_context(None)
    assert context == ""

    context = format_memory_context({})
    assert context == ""


# ==========================================
# MEMO-04: Memory transparency notification tests
# ==========================================


@pytest.mark.unit
def test_memory_transparency_notification():
    """MEMO-04: 记忆透明通知格式正确。"""
    memories = {
        "constitution": "Qi deficiency",
        "allergies": ["Pollen"],
        "preferences": [],
        "history": [],
    }

    notification = format_memory_notification(memories)

    assert notification is not None
    assert "小元记住了" in notification
    assert "Qi deficiency" in notification


@pytest.mark.unit
def test_memory_transparency_none_when_empty():
    """无记忆时不发送通知。"""
    memories = {
        "constitution": None,
        "allergies": [],
        "preferences": [],
        "history": [],
    }

    notification = format_memory_notification(memories)

    assert notification is None


@pytest.mark.unit
def test_memory_transparency_limits_to_three():
    """通知最多显示 3 项。"""
    memories = {
        "constitution": "Type A",
        "allergies": ["Allergy 1", "Allergy 2", "Allergy 3", "Allergy 4"],
        "preferences": [],
        "history": [],
    }

    notification = format_memory_notification(memories)

    assert notification is not None
    # Should contain "、" separator (Chinese enumeration comma)
    assert "、" in notification


# ==========================================
# Edge case tests
# ==========================================


@pytest.mark.unit
def test_build_system_prompt_with_all_components():
    """系统提示包含所有组件。"""
    memories = {
        "constitution": "Qi deficiency",
        "allergies": [],
        "preferences": [],
        "history": [],
    }

    prompt = build_system_prompt(memories=memories, include_disclaimer=True)

    # Check all key sections
    assert "小元" in prompt
    assert "核心规则" in prompt
    assert "用户体质：Qi deficiency" in prompt
    assert "医疗免责声明" in prompt


@pytest.mark.unit
def test_validate_safety_partial_keyword():
    """部分关键词匹配可被检测。"""
    # Should detect "你得了" in the middle of a sentence
    response = "看起来你得了感冒"
    is_safe, violation = validate_safety(response)

    assert is_safe is False
    assert violation == "diagnosis"


@pytest.mark.unit
def test_validate_safety_exact_keyword():
    """精确关键词匹配可被检测。"""
    response = "确诊：感冒"
    is_safe, violation = validate_safety(response)

    assert is_safe is False
    assert violation == "diagnosis"
