"""User-related tools for TCM agent (TOOL-04)."""

import logging

from langchain_core.tools import tool
from tortoise.exceptions import DoesNotExist

from app.models.user import User
from app.tools.responses import ConstitutionProfileResponse

logger = logging.getLogger(__name__)


@tool
async def get_constitution_profile(user_id: int) -> ConstitutionProfileResponse:
    """Get the TCM constitution profile for a user.

    Args:
        user_id: The ID of the user to query

    Returns:
        ConstitutionProfileResponse with user's constitution types.
        Returns empty constitutions list if user not found (per D-03, never None).
    """
    try:
        user = await User.get(id=user_id)
        constitutions = user.constitutions or []

        logger.info(
            "Constitution profile retrieved",
            extra={"user_id": user_id, "constitutions": constitutions},
        )

        return ConstitutionProfileResponse(
            user_id=user_id,
            constitutions=constitutions,
        )
    except DoesNotExist:
        logger.warning("User not found", extra={"user_id": user_id})
        # D-03: Return empty model, not None
        return ConstitutionProfileResponse(
            user_id=user_id,
            constitutions=[],
        )
