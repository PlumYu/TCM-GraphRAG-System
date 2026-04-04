"""用户记忆管理 API 端点 (MEMO-05)。"""

import logging

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.deps import get_current_user, get_memory_service
from app.models.user import User
from app.services.memory_service import MemoryService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/memories", tags=["memories"])


class MemoryResponse(BaseModel):
    """单条记忆响应。"""

    id: str
    content: str
    category: str


class MemoryListResponse(BaseModel):
    """按类别组织的用户记忆列表。"""

    constitution: str | None = None
    allergies: list[str] = []
    preferences: list[str] = []
    history: list[MemoryResponse] = []


@router.get("", response_model=MemoryListResponse)
async def get_memories(
    current_user: User = Depends(get_current_user),
    mem_service: MemoryService = Depends(get_memory_service),
):
    """获取当前用户的所有记忆 (MEMO-05)。"""
    memories = await mem_service.get_user_memories(str(current_user.id))

    # 获取带 ID 的原始记忆用于历史记录
    raw_memories = []
    try:
        if mem_service.memory:
            import asyncio

            raw_result = await asyncio.to_thread(
                mem_service.memory.get_all, user_id=str(current_user.id)
            )
            if isinstance(raw_result, dict):
                raw_memories = raw_result.get("results", [])
            else:
                raw_memories = raw_result
    except Exception as e:
        logger.warning("获取原始记忆失败", extra={"error": str(e)})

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
    mem_service: MemoryService = Depends(get_memory_service),
):
    """删除指定记忆 (MEMO-05)。"""
    # 验证记忆归属当前用户
    memory = await mem_service.get_memory_by_id(memory_id)
    if not memory:
        raise HTTPException(status_code=404, detail="Memory not found")

    # 从顶层字段获取 user_id（Mem0 提升到顶层），回退到 metadata
    memory_user_id = memory.get("user_id") or memory.get("metadata", {}).get("user_id")
    if memory_user_id != str(current_user.id):
        raise HTTPException(status_code=403, detail="Not authorized")

    success = await mem_service.delete_memory(memory_id)

    if not success:
        raise HTTPException(status_code=500, detail="Failed to delete memory")

    logger.info(
        "记忆已删除",
        extra={"user_id": current_user.id, "memory_id": memory_id},
    )

    return {"status": "deleted", "id": memory_id}


class AddMemoryRequest(BaseModel):
    """添加记忆请求体。"""

    content: str
    category: str = "history"  # constitution, allergies, preferences, history, symptoms


@router.post("")
async def add_memory(
    request: AddMemoryRequest,
    current_user: User = Depends(get_current_user),
    mem_service: MemoryService = Depends(get_memory_service),
):
    """手动添加一条记忆。"""
    memory_id = await mem_service.add_memory(
        user_id=str(current_user.id),
        content=request.content,
        category=request.category,
    )

    if not memory_id:
        raise HTTPException(status_code=500, detail="Failed to add memory")

    logger.info(
        "手动添加记忆",
        extra={
            "user_id": current_user.id,
            "memory_id": memory_id,
            "category": request.category,
        },
    )

    return {"id": memory_id, "content": request.content, "category": request.category}
