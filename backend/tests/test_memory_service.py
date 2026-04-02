"""Tests for MemoryService (MEMO-01, MEMO-05, MEMO-06)."""

from datetime import datetime, timedelta
from unittest.mock import MagicMock, patch

import pytest

from app.core.config import settings
from app.services.memory_service import MemoryService


@pytest.fixture
def mock_memory():
    """Mock Mem0 Memory client."""
    with patch("app.services.memory_service._get_memory_client") as mock:
        yield mock


@pytest.fixture
def memory_service(mock_memory):
    """Create MemoryService with mocked client."""
    service = MemoryService()
    service._memory = MagicMock()
    return service


# ==========================================
# Singleton tests
# ==========================================


@pytest.mark.unit
def test_memory_service_singleton():
    """MemoryService is a singleton."""
    s1 = MemoryService.get_instance()
    s2 = MemoryService.get_instance()
    assert s1 is s2


# ==========================================
# add_memory tests
# ==========================================


@pytest.mark.unit
@pytest.mark.asyncio
async def test_add_memory_constitution_forever(memory_service):
    """MEMO-06: Constitution type memory is permanent."""
    memory_service.memory.add.return_value = {"id": "mem_123"}

    result = await memory_service.add_memory(
        user_id="user_1",
        content="Qi deficiency constitution",
        category="constitution",
    )

    assert result == "mem_123"

    # Verify TTL setting
    call_args = memory_service.memory.add.call_args
    expires_at = call_args.kwargs.get("expires_at")
    assert expires_at is not None
    # Should be a very long time (permanent)
    assert expires_at > datetime.now() + timedelta(days=365)


@pytest.mark.unit
@pytest.mark.asyncio
async def test_add_memory_symptom_30_days(memory_service):
    """MEMO-06: Symptom type memory expires in 30 days."""
    memory_service.memory.add.return_value = {"id": "mem_456"}

    await memory_service.add_memory(
        user_id="user_1",
        content="Headache, fatigue",
        category="symptoms",
    )

    # Verify TTL setting
    call_args = memory_service.memory.add.call_args
    expires_at = call_args.kwargs.get("expires_at")
    assert expires_at is not None
    # Should be about 30 days later
    expected = datetime.now() + timedelta(days=30)
    delta = abs((expires_at - expected).total_seconds())
    assert delta < 60  # Error less than 1 minute


@pytest.mark.unit
@pytest.mark.asyncio
async def test_add_memory_with_metadata(memory_service):
    """Memory is added with correct metadata."""
    memory_service.memory.add.return_value = {"id": "mem_789"}

    await memory_service.add_memory(
        user_id="user_1",
        content="Allergic to pollen",
        category="allergies",
        metadata={"severity": "mild"},
    )

    call_args = memory_service.memory.add.call_args
    metadata = call_args.kwargs.get("metadata")
    assert metadata["category"] == "allergies"
    assert metadata["user_id"] == "user_1"
    assert metadata["severity"] == "mild"


# ==========================================
# get_user_memories tests
# ==========================================


@pytest.mark.unit
@pytest.mark.asyncio
async def test_get_user_memories_organized_by_category(memory_service):
    """MEMO-02: Memories are organized by category."""
    memory_service.memory.get_all.return_value = [
        {
            "memory": "Qi deficiency constitution",
            "metadata": {"category": "constitution"},
        },
        {"memory": "Allergic to pollen", "metadata": {"category": "allergies"}},
        {"memory": "Prefers ginseng", "metadata": {"category": "preferences"}},
        {"memory": "Asked about cold", "metadata": {"category": "history"}},
    ]

    result = await memory_service.get_user_memories("user_1")

    assert result["constitution"] == "Qi deficiency constitution"
    assert "Allergic to pollen" in result["allergies"]
    assert "Prefers ginseng" in result["preferences"]
    assert "Asked about cold" in result["history"]


@pytest.mark.unit
@pytest.mark.asyncio
async def test_get_user_memories_empty(memory_service):
    """Empty memories return correct structure."""
    memory_service.memory.get_all.return_value = []

    result = await memory_service.get_user_memories("user_1")

    assert result["constitution"] is None
    assert result["allergies"] == []
    assert result["preferences"] == []
    assert result["history"] == []


# ==========================================
# delete_memory tests
# ==========================================


@pytest.mark.unit
@pytest.mark.asyncio
async def test_delete_memory_success(memory_service):
    """MEMO-05: Delete memory succeeds."""
    memory_service.memory.delete.return_value = None

    result = await memory_service.delete_memory("mem_123")

    assert result is True
    memory_service.memory.delete.assert_called_once_with("mem_123")


@pytest.mark.unit
@pytest.mark.asyncio
async def test_delete_memory_failure(memory_service):
    """MEMO-05: Delete memory failure returns False."""
    memory_service.memory.delete.side_effect = Exception("Not found")

    result = await memory_service.delete_memory("mem_404")

    assert result is False


# ==========================================
# search_memories tests
# ==========================================


@pytest.mark.unit
@pytest.mark.asyncio
async def test_search_memories(memory_service):
    """Search returns formatted results."""
    memory_service.memory.search.return_value = [
        {
            "id": "mem_1",
            "memory": "Qi deficiency",
            "score": 0.9,
            "metadata": {"category": "constitution"},
        },
        {
            "id": "mem_2",
            "memory": "Fatigue symptom",
            "score": 0.7,
            "metadata": {"category": "symptoms"},
        },
    ]

    results = await memory_service.search_memories("user_1", "fatigue", limit=5)

    assert len(results) == 2
    assert results[0]["id"] == "mem_1"
    assert results[0]["content"] == "Qi deficiency"
    assert results[0]["score"] == 0.9
    assert results[0]["category"] == "constitution"


# ==========================================
# TTL configuration tests
# ==========================================


@pytest.mark.unit
def test_ttl_settings():
    """TTL settings are correctly configured."""
    assert settings.MEMORY_TTL_CONSTITUTION_DAYS == 36500
    assert settings.MEMORY_TTL_SYMPTOM_DAYS == 30


@pytest.mark.unit
def test_mem0_settings():
    """Mem0 settings are correctly configured."""
    assert settings.MEM0_COLLECTION == "tcm_memories"
    assert settings.MEM0_EMBEDDING_MODEL == "BAAI/bge-large-zh-v1.5"


# ==========================================
# Edge cases
# ==========================================


@pytest.mark.unit
@pytest.mark.asyncio
async def test_add_memory_service_unavailable():
    """Add memory handles unavailable service gracefully."""
    service = MemoryService()
    service._memory = None

    with patch("app.services.memory_service._get_memory_client", return_value=None):
        result = await service.add_memory("user_1", "test", "history")

    assert result == ""


@pytest.mark.unit
@pytest.mark.asyncio
async def test_get_user_memories_service_unavailable():
    """Get memories handles unavailable service gracefully."""
    service = MemoryService()
    service._memory = None

    with patch("app.services.memory_service._get_memory_client", return_value=None):
        result = await service.get_user_memories("user_1")

    assert result["constitution"] is None
    assert result["allergies"] == []
