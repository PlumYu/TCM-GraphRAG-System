"""用户相关 Agent 工具（体质查询）。"""

import logging

from langchain_core.tools import tool
from tortoise.exceptions import DoesNotExist

from app.models.user import User
from app.tools.responses import ConstitutionProfileResponse

logger = logging.getLogger(__name__)


@tool
async def get_constitution_profile(user_id: int) -> ConstitutionProfileResponse:
    """查询用户的中医体质信息。

    Args:
        user_id: 要查询的用户 ID

    Returns:
        ConstitutionProfileResponse 包含用户的体质类型列表。
        用户不存在时返回空体质列表（遵循 D-03 规范，不返回 None）。
    """
    try:
        user = await User.get(id=user_id)
        constitutions = user.constitutions or []

        logger.info(
            "用户体质信息查询成功",
            extra={"user_id": user_id, "constitutions": constitutions},
        )

        return ConstitutionProfileResponse(
            user_id=user_id,
            constitutions=constitutions,
        )
    except DoesNotExist:
        logger.warning("用户不存在", extra={"user_id": user_id})
        # D-03: 返回空模型，不返回 None
        return ConstitutionProfileResponse(
            user_id=user_id,
            constitutions=[],
        )
