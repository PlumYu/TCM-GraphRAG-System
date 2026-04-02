"""Tests for user-related tools (TOOL-04)."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.tools.responses import ConstitutionProfileResponse
from app.tools.user_tools import get_constitution_profile


@pytest.fixture
def mock_user_model():
    """Mock User model for isolated testing."""
    mock_user = MagicMock()
    mock_user.id = 1
    mock_user.constitutions = ["气虚质", "阳虚质"]
    return mock_user


@pytest.mark.unit
@pytest.mark.asyncio
async def test_get_constitution_profile_returns_user_constitutions(mock_user_model):
    """TOOL-04: Returns user's constitution types."""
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
    """TOOL-04: Returns empty constitutions for non-existent user (D-03)."""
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
    """D-03: Tool never returns None, always returns response model."""
    with patch("app.tools.user_tools.User") as mock_user_class:
        mock_user_class.get = AsyncMock(return_value=mock_user_model)

        result = await get_constitution_profile.ainvoke({"user_id": 1})

        assert result is not None
        assert isinstance(result, ConstitutionProfileResponse)
