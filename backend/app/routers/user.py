"""User management router for constitution tests and profile."""

from typing import Dict

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.deps import get_current_user
from app.models.user import User

router = APIRouter()


# --- 1. Define unified request data structure ---
class ConstitutionTestPayload(BaseModel):
    """Payload for constitution test submission."""

    mode: str  # 'simple' or 'pro'
    answers: Dict[str, int]  # Format: {"1": 5, "101": 3}


# --- 2. Core: Dual-mode constitution test endpoint ---
@router.post("/user/constitution-test")
async def update_user_constitution(
    payload: ConstitutionTestPayload,
    current_user: User = Depends(get_current_user),
):
    """
    Unified handler for 9-question simple and 60-question professional tests.
    """
    mode = payload.mode
    answers = payload.answers
    result_constitutions = []

    if not answers:
        raise HTTPException(status_code=400, detail="未收到有效的答题数据")

    # Case A: Professional mode (60 questions with conversion score formula)
    if mode == "pro":
        type_ids = {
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

        scores = {}
        for t_name, ids in type_ids.items():
            # Raw score sum, unanswered questions default to 1
            raw_sum = sum([answers.get(str(i), 1) for i in ids])
            n = len(ids)
            # Conversion score formula: [(raw - n) / (n * 4)] * 100
            scores[t_name] = (raw_sum - n) / (n * 4) * 100

        # Determine 8 biased constitutions
        for t_name in list(type_ids.keys())[:-1]:
            if scores[t_name] >= 40:
                result_constitutions.append(t_name)
            elif scores[t_name] >= 30:
                result_constitutions.append(f"倾向{t_name}")

        # Determine balanced constitution: score >= 60 and others < 30
        is_biased = any(scores[t] >= 30 for t in list(type_ids.keys())[:-1])
        if scores["平和质"] >= 60 and not is_biased:
            result_constitutions.append("平和质")
        elif not result_constitutions:
            result_constitutions.append("基本平和")

    # Case B: Simple mode (9 questions with simple threshold)
    else:
        # Map to SimpleQuestions IDs: 101-109
        simple_map = {
            "101": "气虚质",
            "102": "阳虚质",
            "103": "阴虚质",
            "104": "痰湿质",
            "105": "湿热质",
            "106": "血瘀质",
            "107": "气郁质",
            "108": "特禀质",
        }
        for q_id, name in simple_map.items():
            # Score >= 3 (sometimes) indicates constitution tendency
            if answers.get(q_id, 1) >= 3:
                result_constitutions.append(name)

        # Determine balanced constitution (ID 109)
        if not result_constitutions:
            if answers.get("109", 1) >= 4:
                result_constitutions = ["平和质"]
            else:
                result_constitutions = ["体质特征不明显"]

    # --- 3. Save to database using Tortoise ORM ---
    try:
        current_user.constitutions = result_constitutions
        await current_user.save()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"数据库更新失败: {str(e)}")

    return {
        "code": 200,
        "msg": "体质档案同步成功",
        "data": result_constitutions,
    }


# --- 3. Get profile endpoint ---
@router.get("/user/profile")
async def get_user_profile(current_user: User = Depends(get_current_user)):
    """Return current user's sanitized info and constitution labels."""
    return {
        "code": 200,
        "msg": "获取档案成功",
        "data": {
            "id": current_user.id,
            "username": current_user.username,
            "email": current_user.email,
            "gender": current_user.gender,
            "constitutions": current_user.constitutions or [],
        },
    }
