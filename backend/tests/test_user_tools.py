"""用户工具测试 (TOOL-04)。"""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.tools.responses import ConstitutionProfileResponse
from app.tools.user_tools import get_constitution_profile


@pytest.fixture
def mock_user_model():
    """用于隔离测试的模拟 User 模型。"""
    mock_user = MagicMock()
    mock_user.id = 1
    mock_user.constitutions = ["气虚质", "阳虚质"]
    return mock_user


@pytest.mark.unit
@pytest.mark.asyncio
async def test_get_constitution_profile_returns_user_constitutions(mock_user_model):
    """TOOL-04: 返回用户的体质类型。"""
    with patch("app.tools.user_tools.User") as mock_user_class:
        mock_user_class.get = AsyncMock(return_value=mock_user_model)

        result = await get_constitution_profile.ainvoke({"user_id": 1})

        assert isinstance(result, ConstitutionProfileResponse)
        assert result.user_id == 1
        assert result.constitutions == ["气虚质", "阳虚质"]
        assert result.source == "database"


@pytest.mark.unit
@pytest.mark.asyncio
async def test_get_constitution_profile_returns_empty_for_missing_user():
    """TOOL-04: 用户不存在时返回空体质列表 (D-03)。"""
    from tortoise.exceptions import DoesNotExist

    with patch("app.tools.user_tools.User") as mock_user_class:
        # DoesNotExist requires model argument
        mock_user_class.get = AsyncMock(side_effect=DoesNotExist("User"))

        result = await get_constitution_profile.ainvoke({"user_id": 999})

        assert result is not None
        assert isinstance(result, ConstitutionProfileResponse)
        assert result.user_id == 999
        assert result.constitutions == []


@pytest.mark.unit
@pytest.mark.asyncio
async def test_get_constitution_profile_never_returns_none(mock_user_model):
    """D-03: 工具永远不返回 None，始终返回响应模型。"""
    with patch("app.tools.user_tools.User") as mock_user_class:
        mock_user_class.get = AsyncMock(return_value=mock_user_model)

        result = await get_constitution_profile.ainvoke({"user_id": 1})

        assert result is not None
        assert isinstance(result, ConstitutionProfileResponse)
