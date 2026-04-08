"""Session endpoint tests with dual-user permission isolation (TEST-03)."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException

# Patch missing call_qwen_multi_turn before chat module import (legacy dead code)
import app.services.llm as _llm_mod

if not hasattr(_llm_mod, "call_qwen_multi_turn"):
    _llm_mod.call_qwen_multi_turn = lambda *a, **kw: ""  # type: ignore[attr-defined]

from app.routers.chat import (
    RenameSessionRequest,
    delete_session,
    get_chat_sessions,
    rename_session,
)


@pytest.fixture
def user_a():
    """Mock user A with id=1."""
    user = MagicMock()
    user.id = 1
    user.username = "user_a"
    return user


@pytest.fixture
def user_b():
    """Mock user B with id=2."""
    user = MagicMock()
    user.id = 2
    user.username = "user_b"
    return user


@pytest.fixture
def mock_chat_history():
    """Mock ChatHistory ORM class with chainable query methods."""
    with patch("app.routers.chat.ChatHistory") as mock_cls:
        qs = MagicMock()
        mock_cls.filter.return_value = qs
        qs.filter.return_value = qs
        qs.order_by.return_value = qs
        qs.annotate.return_value = qs
        qs.group_by.return_value = qs
        qs.limit.return_value = qs
        qs.first = AsyncMock(return_value=None)
        qs.count = AsyncMock(return_value=0)
        qs.delete = AsyncMock(return_value=0)
        qs.values = AsyncMock(return_value=[])
        qs.all = AsyncMock(return_value=[])
        yield mock_cls, qs


# ==========================================
# GET /chat/sessions (D-09)
# ==========================================


@pytest.mark.unit
@pytest.mark.asyncio
async def test_get_sessions_returns_sessions_with_titles(user_a, mock_chat_history):
    """D-09: Sessions with explicit session_title are returned directly."""
    mock_cls, qs = mock_chat_history
    qs.values = AsyncMock(
        return_value=[
            {
                "session_id": "s1",
                "session_title": "My Session",
                "latest": "2026-01-01",
            }
        ]
    )

    result = await get_chat_sessions(current_user=user_a)

    assert len(result) == 1
    assert result[0]["id"] == "s1"
    assert result[0]["title"] == "My Session"
    mock_cls.filter.assert_called_with(user_id=1, role="user")


@pytest.mark.unit
@pytest.mark.asyncio
async def test_get_sessions_fallback_title_truncation(user_a, mock_chat_history):
    """D-09: Sessions without session_title fallback to first message, truncated to 15 chars + '...'."""
    mock_cls, qs = mock_chat_history

    long_content = "这是一个很长的问题内容超过十五个字符的文本"
    assert len(long_content) > 15  # sanity check

    # First call: session query returns session without title
    # Second call: first-message query returns the long content
    qs.values = AsyncMock(
        side_effect=[
            [
                {
                    "session_id": "s2",
                    "session_title": None,
                    "latest": "2026-01-01",
                }
            ],
            [{"session_id": "s2", "content": long_content}],
        ]
    )

    result = await get_chat_sessions(current_user=user_a)

    assert len(result) == 1
    expected_title = long_content[:15] + "..."
    assert result[0]["title"] == expected_title


# ==========================================
# PATCH /chat/sessions/{id} rename (D-09, D-10)
# ==========================================


@pytest.mark.unit
@pytest.mark.asyncio
async def test_rename_session_success(user_a, mock_chat_history):
    """D-09: Rename session updates first user message content."""
    _mock_cls, qs = mock_chat_history
    mock_msg = MagicMock()
    mock_msg.content = "old title"
    mock_msg.save = AsyncMock()
    qs.first = AsyncMock(return_value=mock_msg)

    result = await rename_session(
        "s1", RenameSessionRequest(title="New Title"), current_user=user_a
    )

    assert result["id"] == "s1"
    assert result["title"] == "New Title"  # len("New Title") == 9, < 15, no "..."
    assert mock_msg.content == "New Title"
    mock_msg.save.assert_awaited_once()


@pytest.mark.unit
@pytest.mark.asyncio
async def test_rename_session_title_gte_15_appends_ellipsis(user_a, mock_chat_history):
    """D-10: Title with exactly 15 chars gets '...' appended to display title."""
    _mock_cls, qs = mock_chat_history
    mock_msg = MagicMock()
    mock_msg.save = AsyncMock()
    qs.first = AsyncMock(return_value=mock_msg)

    # Exactly 15 chars
    title_15 = "a" * 15
    assert len(title_15) == 15

    result = await rename_session(
        "s1", RenameSessionRequest(title=title_15), current_user=user_a
    )

    assert result["title"].endswith("...")
    assert result["title"] == title_15 + "..."


@pytest.mark.unit
@pytest.mark.asyncio
async def test_rename_session_title_14_no_ellipsis(user_a, mock_chat_history):
    """D-10: Title with 14 chars does not get '...' appended."""
    _mock_cls, qs = mock_chat_history
    mock_msg = MagicMock()
    mock_msg.save = AsyncMock()
    qs.first = AsyncMock(return_value=mock_msg)

    title_14 = "a" * 14
    assert len(title_14) == 14

    result = await rename_session(
        "s1", RenameSessionRequest(title=title_14), current_user=user_a
    )

    assert not result["title"].endswith("...")
    assert result["title"] == title_14


@pytest.mark.unit
@pytest.mark.asyncio
async def test_rename_session_title_gt_50_truncated(user_a, mock_chat_history):
    """D-10: Title > 50 chars is truncated to 50, and display gets '...' (50 >= 15)."""
    _mock_cls, qs = mock_chat_history
    mock_msg = MagicMock()
    mock_msg.save = AsyncMock()
    qs.first = AsyncMock(return_value=mock_msg)

    title_55 = "a" * 55
    assert len(title_55) == 55

    result = await rename_session(
        "s1", RenameSessionRequest(title=title_55), current_user=user_a
    )

    # Content should be truncated to 50
    assert len(mock_msg.content) == 50
    # Display title: 50 chars >= 15, so gets "..."
    assert result["title"].endswith("...")


@pytest.mark.unit
@pytest.mark.asyncio
async def test_rename_session_not_found_returns_404(user_a, mock_chat_history):
    """D-09: Rename non-existent session returns 404."""
    _mock_cls, qs = mock_chat_history
    qs.first = AsyncMock(return_value=None)

    with pytest.raises(HTTPException) as exc_info:
        await rename_session(
            "nonexistent",
            RenameSessionRequest(title="New"),
            current_user=user_a,
        )

    assert exc_info.value.status_code == 404


# ==========================================
# DELETE /chat/sessions/{id} (D-09)
# ==========================================


@pytest.mark.unit
@pytest.mark.asyncio
async def test_delete_session_success(user_a, mock_chat_history):
    """D-09: Delete session removes all messages and returns count."""
    _mock_cls, qs = mock_chat_history
    qs.count = AsyncMock(return_value=3)
    qs.delete = AsyncMock(return_value=3)

    result = await delete_session("s1", current_user=user_a)

    assert result == {"id": "s1", "deleted": True, "messages_count": 3}


@pytest.mark.unit
@pytest.mark.asyncio
async def test_delete_session_not_found_returns_404(user_a, mock_chat_history):
    """D-09: Delete non-existent session returns 404."""
    _mock_cls, qs = mock_chat_history
    qs.count = AsyncMock(return_value=0)

    with pytest.raises(HTTPException) as exc_info:
        await delete_session("nonexistent", current_user=user_a)

    assert exc_info.value.status_code == 404


# ==========================================
# Permission isolation (D-08)
# ==========================================


@pytest.mark.unit
@pytest.mark.asyncio
async def test_delete_session_permission_isolation(user_b, mock_chat_history):
    """D-08: user_b cannot delete user_a's session (filtered by user_b.id finds nothing)."""
    mock_cls, qs = mock_chat_history
    qs.count = AsyncMock(return_value=0)

    with pytest.raises(HTTPException) as exc_info:
        await delete_session("session_of_user_a", current_user=user_b)

    assert exc_info.value.status_code == 404
    mock_cls.filter.assert_called_with(user_id=2, session_id="session_of_user_a")


@pytest.mark.unit
@pytest.mark.asyncio
async def test_rename_session_permission_isolation(user_b, mock_chat_history):
    """D-08: user_b cannot rename user_a's session (filtered by user_b.id finds nothing)."""
    mock_cls, qs = mock_chat_history
    qs.first = AsyncMock(return_value=None)

    with pytest.raises(HTTPException) as exc_info:
        await rename_session(
            "session_of_user_a",
            RenameSessionRequest(title="Hacked"),
            current_user=user_b,
        )

    assert exc_info.value.status_code == 404
