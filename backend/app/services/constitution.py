"""Pure constitution scoring logic extracted from router (TEST-02, D-06)."""

from dataclasses import dataclass

# Pro mode: 9 constitution types -> question ID ranges
TYPE_IDS: dict[str, list[int]] = {
    "气虚质": [1, 2, 3, 4, 5, 6, 7, 8],
    "阳虚质": [9, 10, 11, 12, 13, 14, 15],
    "阴虚质": [16, 17, 18, 19, 20, 21, 22, 23],
    "痰湿质": [24, 25, 26, 27, 28, 29, 30, 31],
    "湿热质": [32, 33, 34, 35, 36, 37],
    "血瘀质": [38, 39, 40, 41, 42, 43, 44],
    "气郁质": [45, 46, 47, 48, 49, 50, 51],
    "特禀质": [52, 53, 54, 55, 56, 57],
    "平和质": [58, 59, 60],
}

# Simple mode: question ID -> constitution name (101-108 biased, 109 pinghe)
SIMPLE_MAP: dict[str, str] = {
    "101": "气虚质",
    "102": "阳虚质",
    "103": "阴虚质",
    "104": "痰湿质",
    "105": "湿热质",
    "106": "血瘀质",
    "107": "气郁质",
    "108": "特禀质",
}

# Biased type names (8 types, excluding pinghe)
_BIASED_TYPES: list[str] = list(TYPE_IDS.keys())[:-1]


@dataclass(frozen=True)
class ConstitutionResult:
    """Constitution scoring result."""

    constitutions: list[str]
    scores: dict[str, float] | None  # Only for pro mode, None for simple


def calculate_constitution(
    mode: str,
    answers: dict[str, int],
) -> ConstitutionResult:
    """Calculate constitution types from questionnaire answers.

    Args:
        mode: 'pro' for 60-question professional mode,
              anything else for 9-question simple mode.
        answers: Question ID (str) -> score (int) mapping.

    Returns:
        ConstitutionResult with constitution names and optional scores.

    Raises:
        ValueError: If answers is empty (D-06).
    """
    if not answers:
        raise ValueError("未收到有效的答题数据")

    if mode == "pro":
        return _calculate_pro(answers)
    return _calculate_simple(answers)


def _calculate_pro(answers: dict[str, int]) -> ConstitutionResult:
    """Professional mode: 60 questions with conversion score formula."""
    scores: dict[str, float] = {}
    for t_name, ids in TYPE_IDS.items():
        raw_sum = sum(answers.get(str(i), 1) for i in ids)
        n = len(ids)
        # Conversion formula: [(raw - n) / (n * 4)] * 100
        scores[t_name] = (raw_sum - n) / (n * 4) * 100

    result_constitutions: list[str] = []

    # Determine 8 biased constitutions
    for t_name in _BIASED_TYPES:
        if scores[t_name] >= 40:
            result_constitutions.append(t_name)
        elif scores[t_name] >= 30:
            result_constitutions.append(f"倾向{t_name}")

    # Pinghe: score >= 60 AND no biased type >= 30
    is_biased = any(scores[t] >= 30 for t in _BIASED_TYPES)
    if scores["平和质"] >= 60 and not is_biased:
        result_constitutions.append("平和质")
    elif not result_constitutions:
        result_constitutions.append("基本平和")

    return ConstitutionResult(constitutions=result_constitutions, scores=scores)


def _calculate_simple(answers: dict[str, int]) -> ConstitutionResult:
    """Simple mode: 9 questions with threshold check."""
    result_constitutions: list[str] = []

    for q_id, name in SIMPLE_MAP.items():
        # Score >= 3 indicates constitution tendency
        if answers.get(q_id, 1) >= 3:
            result_constitutions.append(name)

    # Pinghe check only when no biased types found
    if not result_constitutions:
        if answers.get("109", 1) >= 4:
            result_constitutions = ["平和质"]
        else:
            result_constitutions = ["体质特征不明显"]

    return ConstitutionResult(constitutions=result_constitutions, scores=None)
