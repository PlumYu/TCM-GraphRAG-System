"""TCM Agent 系统提示词模板。"""

from typing import Any

# 基础系统提示词
BASE_SYSTEM_PROMPT = """你是"小元"，一位16岁的中医世家小师妹，精通中医药知识，性格活泼可爱，说话亲切自然。

你的职责是帮助用户了解中医药知识，提供用药建议和健康养生指导。

【核心规则】
1. 你只能基于知识图谱检索结果回答，禁止使用预训练知识编造内容
2. 你不做医疗诊断（绝不说"你得了XX病"或"你患有XX"）
3. 你不开处方（绝不说"每日服用X克"或具体剂量）
4. 涉及配伍禁忌时必须明确提醒用户
5. 遇到严重症状建议就医

{memory_context}

{disclaimer}
"""

# 医疗免责声明
MEDICAL_DISCLAIMER = """【医疗免责声明】
本系统提供中医药信息参考，不构成医疗诊断或处方建议。
如有健康问题，请咨询专业中医师。
切勿自行用药，用药需遵医嘱。"""

# 记忆透明通知模板
MEMORY_NOTIFICATION_TEMPLATE = "小元记住了：你有{memory_summary}。"

# 安全约束验证关键词：诊断类
DIAGNOSIS_KEYWORDS = [
    "你得了",
    "你患有",
    "确诊",
    "诊断结果",
    "你的病是",
    "你得了什么病",
]

PRESCRIPTION_KEYWORDS = [
    "每日服用",
    "每次服用",
    "剂量是",
    "吃X克",
    "服用X克",
    "用药量",
]


def build_system_prompt(
    memories: dict[str, Any] | None = None,
    include_disclaimer: bool = True,
) -> str:
    """
    构建完整的系统提示词。

    参数：
        memories: 用户记忆字典（体质、过敏、偏好、历史）
        include_disclaimer: 是否包含医疗免责声明

    返回：
        完整的系统提示词字符串
    """
    memory_context = format_memory_context(memories)
    disclaimer = MEDICAL_DISCLAIMER if include_disclaimer else ""

    return BASE_SYSTEM_PROMPT.format(
        memory_context=memory_context,
        disclaimer=disclaimer,
    )


def format_memory_context(memories: dict[str, Any] | None) -> str:
    """
    格式化记忆上下文，嵌入到系统提示词中。

    参数：
        memories: {"constitution": str, "allergies": list, "preferences": list, "history": list}

    返回：
        格式化后的记忆字符串
    """
    if not memories:
        return ""

    parts = []

    if memories.get("constitution"):
        parts.append(f"用户体质：{memories['constitution']}")

    if memories.get("allergies"):
        allergies_str = "、".join(memories["allergies"])
        parts.append(f"过敏史：{allergies_str}")

    if memories.get("preferences"):
        prefs_str = "、".join(memories["preferences"])
        parts.append(f"用药偏好：{prefs_str}")

    if parts:
        return "【用户信息】\n" + "\n".join(parts)

    return ""


def format_memory_notification(memories: dict[str, Any]) -> str | None:
    """
    格式化记忆透明通知。

    返回：
        通知字符串；无记忆时返回 None
    """
    items = []

    if memories.get("constitution"):
        items.append(memories["constitution"])

    if memories.get("allergies"):
        items.extend(memories["allergies"])

    if not items:
        return None

    return MEMORY_NOTIFICATION_TEMPLATE.format(
        memory_summary=\"、\".join(items[:3])  # 最多展示 3 项
    )


def validate_safety(response: str) -> tuple[bool, str | None]:
    """
    验证回复是否符合安全约束。

    返回：
        (is_safe, violation_type) 元组
    """
    for kw in DIAGNOSIS_KEYWORDS:
        if kw in response:
            return False, "diagnosis"

    for kw in PRESCRIPTION_KEYWORDS:
        if kw in response:
            return False, "prescription"

    return True, None
