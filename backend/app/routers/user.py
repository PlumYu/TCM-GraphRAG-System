"""用户管理路由：体质测试与个人档案。"""

from typing import Dict

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.deps import get_current_user
from app.models.user import User
from app.services.constitution import calculate_constitution

router = APIRouter()


# --- 1. Define unified request data structure ---
class ConstitutionTestPayload(BaseModel):
    """体质测试提交请求体。"""

    mode: str  # 'simple' or 'pro'
    answers: Dict[str, int]  # Format: {"1": 5, "101": 3}


# --- 2. Core: Dual-mode constitution test endpoint ---
@router.post("/user/constitution-test")
async def update_user_constitution(
    payload: ConstitutionTestPayload,
    current_user: User = Depends(get_current_user),
):
    """
    统一处理 9 题简易版和 60 题专业版体质测试。
    """
    mode = payload.mode
    answers = payload.answers

    if not answers:
        raise HTTPException(status_code=400, detail="未收到有效的答题数据")

    # Delegate scoring to pure function (TEST-02, D-05)
    result = calculate_constitution(mode, answers)
    result_constitutions = result.constitutions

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
    """返回当前用户的脱敏信息与体质标签。"""
    return {
        "code": 200,
        "msg": "获取档案成功",
        "data": {
            "id": current_user.id,
            "username": current_user.username,
            "email": current_user.email,
            "gender": current_user.gender,
            "constitutions": current_user.constitutions or [],
            "is_superuser": current_user.is_superuser,
            "role": current_user.role.value
            if hasattr(current_user.role, "value")
            else current_user.role,
        },
    }
