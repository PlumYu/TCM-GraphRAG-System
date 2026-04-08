# backend/app/routers/tips.py
from fastapi import APIRouter, Depends

from app.deps import get_current_user
from app.models.user import User
from app.services.tips_service import get_personalized_tips

router = APIRouter()


@router.get("/tips/personalized")
async def get_tips(
    current_user: User = Depends(get_current_user)
):
    """
    根据用户体质 + 当前季节返回个性化中医药科普内容
    """
    constitutions = current_user.constitutions or []
    result = get_personalized_tips(constitutions)
    return {
        "code": 200,
        "data": result,
    }
