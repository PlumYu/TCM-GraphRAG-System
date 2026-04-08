# backend/app/routers/medication.py
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List

from app.db.session import get_db
from app.deps import get_current_user
from app.models.user import User
from app.services.medication_check import check_medication_safety

router = APIRouter()


class MedicationsPayload(BaseModel):
    medications: List[str]


class MedicationCheckPayload(BaseModel):
    new_drugs: List[str]


@router.get("/user/medications")
async def get_medications(
    current_user: User = Depends(get_current_user)
):
    """获取用户当前用药列表"""
    return {
        "code": 200,
        "data": current_user.current_medications or []
    }


@router.put("/user/medications")
async def update_medications(
    payload: MedicationsPayload,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """更新用户当前用药列表"""
    current_user.current_medications = payload.medications
    await db.commit()
    await db.refresh(current_user)
    return {
        "code": 200,
        "msg": "用药列表已更新",
        "data": current_user.current_medications
    }


@router.post("/medication/check")
async def check_safety(
    payload: MedicationCheckPayload,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    联合用药安全检测：
    将新推荐药品与用户当前用药列表进行交叉检查
    """
    current_meds = current_user.current_medications or []
    result = await check_medication_safety(
        new_drugs=payload.new_drugs,
        current_medications=current_meds,
        db=db
    )
    return {
        "code": 200,
        "data": result
    }
