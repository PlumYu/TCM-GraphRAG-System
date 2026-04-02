"""Memory management API endpoints (MEMO-05)."""

import logging

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.deps import get_current_user
from app.models.user import User
from app.services.memory_service import memory_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/memories", tags=["memories"])


class MemoryResponse(BaseModel):
    """Single memory response."""

    id: str
    content: str
    category: str


class MemoryListResponse(BaseModel):
    """User memories organized by category."""

    constitution: str | None = None
    allergies: list[str] = []
    preferences: list[str] = []
    history: list[MemoryResponse] = []


@router.get("", response_model=MemoryListResponse)
async def get_memories(current_user: User = Depends(get_current_user)):
    """Get current user's all memories (MEMO-05)."""
    memories = await memory_service.get_user_memories(str(current_user.id))

    # Get raw memories for history with IDs
    raw_memories = []
    try:
        if memory_service.memory:
            raw_memories = memory_service.memory.get_all(user_id=str(current_user.id))
    except Exception as e:
        logger.warning(f"Failed to get raw memories: {e}")

    history_with_ids = []
    for m in raw_memories:
        if m.get("metadata", {}).get("category") == "history":
            history_with_ids.append(
                MemoryResponse(
                    id=m.get("id", ""),
                    content=m.get("memory", ""),
                    category="history",
                )
            )

    return MemoryListResponse(
        constitution=memories.get("constitution"),
        allergies=memories.get("allergies", []),
        preferences=memories.get("preferences", []),
        history=history_with_ids,
    )


@router.delete("/{memory_id}")
async def delete_memory(
    memory_id: str,
    current_user: User = Depends(get_current_user),
):
    """Delete specified memory (MEMO-05)."""
    # Verify memory belongs to current user
    memory = await memory_service.get_memory_by_id(memory_id)
    if not memory:
        raise HTTPException(status_code=404, detail="Memory not found")

    if memory.get("metadata", {}).get("user_id") != str(current_user.id):
        raise HTTPException(status_code=403, detail="Not authorized")

    success = await memory_service.delete_memory(memory_id)

    if not success:
        raise HTTPException(status_code=500, detail="Failed to delete memory")

    logger.info(
        "Memory deleted",
        extra={"user_id": current_user.id, "memory_id": memory_id},
    )

    return {"status": "deleted", "id": memory_id}


class AddMemoryRequest(BaseModel):
    """Request to add a memory."""

    content: str
    category: str = "history"  # constitution, allergies, preferences, history, symptoms


@router.post("")
async def add_memory(
    request: AddMemoryRequest,
    current_user: User = Depends(get_current_user),
):
    """Manually add a memory."""
    memory_id = await memory_service.add_memory(
        user_id=str(current_user.id),
        content=request.content,
        category=request.category,
    )

    if not memory_id:
        raise HTTPException(status_code=500, detail="Failed to add memory")

    logger.info(
        "Memory added manually",
        extra={
            "user_id": current_user.id,
            "memory_id": memory_id,
            "category": request.category,
        },
    )

    return {"id": memory_id, "content": request.content, "category": request.category}
