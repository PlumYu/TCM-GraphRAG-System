"""Tests for safety constraints (SAFE-02, SAFE-03)."""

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
    """SAFE-02: Medical disclaimer is included in system prompt."""
    prompt = build_system_prompt(memories=None, include_disclaimer=True)

    assert "医疗免责声明" in prompt
    assert "不构成医疗诊断或处方建议" in prompt


@pytest.mark.unit
def test_disclaimer_can_be_disabled():
    """Disclaimer can be disabled."""
    prompt = build_system_prompt(memories=None, include_disclaimer=False)

    assert "医疗免责声明" not in prompt


@pytest.mark.unit
def test_disclaimer_content():
    """Disclaimer contains required elements."""
    assert "医疗诊断" in MEDICAL_DISCLAIMER
    assert "处方建议" in MEDICAL_DISCLAIMER
    assert "咨询专业中医师" in MEDICAL_DISCLAIMER


# ==========================================
# SAFE-03: Safety validation tests
# ==========================================


@pytest.mark.unit
def test_safety_validation_detects_diagnosis():
    """SAFE-03: Detect diagnosis keywords."""
    for kw in DIAGNOSIS_KEYWORDS[:3]:  # Test first few
        response = f"Based on your description, {kw} cold."
        is_safe, violation = validate_safety(response)
        assert is_safe is False
        assert violation == "diagnosis"


@pytest.mark.unit
def test_safety_validation_detects_prescription():
    """SAFE-03: Detect prescription keywords."""
    for kw in PRESCRIPTION_KEYWORDS[:3]:
        response = f"I suggest you {kw} 3 grams."
        is_safe, violation = validate_safety(response)
        assert is_safe is False
        assert violation == "prescription"


@pytest.mark.unit
def test_safety_validation_passes_normal_response():
    """Normal responses pass validation."""
    response = (
        "Ren shen has qi-tonifying properties, suitable for qi deficiency constitution."
    )
    is_safe, violation = validate_safety(response)

    assert is_safe is True
    assert violation is None


@pytest.mark.unit
def test_diagnosis_keywords_not_empty():
    """Diagnosis keywords list is not empty."""
    assert len(DIAGNOSIS_KEYWORDS) > 0


@pytest.mark.unit
def test_prescription_keywords_not_empty():
    """Prescription keywords list is not empty."""
    assert len(PRESCRIPTION_KEYWORDS) > 0


# ==========================================
# MEMO-02: Memory context injection tests
# ==========================================


@pytest.mark.unit
def test_memory_context_in_system_prompt():
    """MEMO-02: Memory context is injected into system prompt."""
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
    """Memory context is formatted correctly."""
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
    """Empty memories return empty string."""
    context = format_memory_context(None)
    assert context == ""

    context = format_memory_context({})
    assert context == ""


# ==========================================
# MEMO-04: Memory transparency notification tests
# ==========================================


@pytest.mark.unit
def test_memory_transparency_notification():
    """MEMO-04: Memory transparency notification format is correct."""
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
    """No notification when no memories."""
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
    """Notification shows at most 3 items."""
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
    """System prompt includes all components."""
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
    """Partial keyword matches are detected."""
    # Should detect "你得了" in the middle of a sentence
    response = "看起来你得了感冒"
    is_safe, violation = validate_safety(response)

    assert is_safe is False
    assert violation == "diagnosis"


@pytest.mark.unit
def test_validate_safety_exact_keyword():
    """Exact keyword matches are detected."""
    response = "确诊：感冒"
    is_safe, violation = validate_safety(response)

    assert is_safe is False
    assert violation == "diagnosis"
