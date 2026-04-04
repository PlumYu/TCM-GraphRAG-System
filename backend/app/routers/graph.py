import asyncio
from functools import partial

from fastapi import APIRouter, Depends, Query

from app.deps import get_current_user, get_graph_service
from app.models.user import User
from app.services.graph_service import TCMGraphService

router = APIRouter()


@router.get("/graph/visualize")
async def get_graph_visualization(
    keyword: str = Query("发热", description="要搜索的图谱节点关键词"),
    current_user: User = Depends(get_current_user),
    graph_service: TCMGraphService = Depends(get_graph_service),
):
    """前端专门用来画图谱的接口"""
    # 在线程池中运行同步 Neo4j 调用，避免阻塞事件循环
    loop = asyncio.get_running_loop()
    data = await loop.run_in_executor(
        None, partial(graph_service.get_visual_graph, keyword)
    )
    return {"code": 200, "data": data, "message": "success"}
