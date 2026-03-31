from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import update
from typing import List, Dict

# 🚨 请根据你的项目结构确认以下引入路径
from app.db.session import get_db 
from app.deps import get_current_user
from app.models.user import User

router = APIRouter()

# --- 1. 定义统一的请求数据结构 ---
class ConstitutionTestPayload(BaseModel):
    mode: str  # 前端传过来的 'simple' 或 'pro'
    answers: Dict[str, int] # 格式如 {"1": 5, "101": 3}

# --- 2. 核心：双模合一测评接口 ---
@router.post("/user/constitution-test")
async def update_user_constitution(
    payload: ConstitutionTestPayload,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    统一处理 9题极速版 和 60题专业版 的逻辑分发与结果存储
    """
    mode = payload.mode
    answers = payload.answers
    result_constitutions = []

    if not answers:
        raise HTTPException(status_code=400, detail="未收到有效的答题数据")

    # 🌟 情况 A：专业版逻辑 (60题，使用转化分公式)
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
            "平和质": [58, 59, 60]
        }
        
        scores = {}
        for t_name, ids in type_ids.items():
            # 原始分累加，未答题目默认1分(没有)
            raw_sum = sum([answers.get(str(i), 1) for i in ids])
            n = len(ids)
            # 转化分公式：[(原始分 - n) / (n * 4)] * 100
            scores[t_name] = (raw_sum - n) / (n * 4) * 100

        # 判定 8 种偏颇体质
        for t_name in list(type_ids.keys())[:-1]:
            if scores[t_name] >= 40:
                result_constitutions.append(t_name)
            elif scores[t_name] >= 30:
                result_constitutions.append(f"倾向{t_name}")

        # 判定平和质：平和质分>=60 且 其他偏颇质分均 < 30
        is_biased = any(scores[t] >= 30 for t in list(type_ids.keys())[:-1])
        if scores["平和质"] >= 60 and not is_biased:
            result_constitutions.append("平和质")
        elif not result_constitutions:
            result_constitutions.append("基本平和")

    # 🌟 情况 B：极速版逻辑 (9题，简单阈值判断)
    else:
        # 对应前端 SimpleQuestions 的 ID: 101-109
        simple_map = {
            "101": "气虚质", "102": "阳虚质", "103": "阴虚质", "104": "痰湿质",
            "105": "湿热质", "106": "血瘀质", "107": "气郁质", "108": "特禀质"
        }
        for q_id, name in simple_map.items():
            # 3分(有时)及以上即判定为具有该体质倾向
            if answers.get(q_id, 1) >= 3:
                result_constitutions.append(name)
        
        # 判定平和质 (ID 109)
        if not result_constitutions:
            if answers.get("109", 1) >= 4:
                result_constitutions = ["平和质"]
            else:
                result_constitutions = ["体质特征不明显"]

    # --- 3. 统一写入数据库 ---
    try:
        current_user.constitutions = result_constitutions
        await db.commit()
        await db.refresh(current_user)
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=f"数据库更新失败: {str(e)}")

    return {
        "code": 200, 
        "msg": "体质档案同步成功", 
        "data": result_constitutions
    }

# --- 3. 获取个人档案接口 ---
@router.get("/user/profile")
async def get_user_profile(
    current_user: User = Depends(get_current_user)
):
    """
    返回当前用户的脱敏信息及体质标签
    """
    return {
        "code": 200,
        "msg": "获取档案成功",
        "data": {
            "id": current_user.id,
            "username": current_user.username,
            "email": current_user.email,
            "gender": current_user.gender,
            "constitutions": current_user.constitutions or [] 
        }
    }