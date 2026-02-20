from fastapi import APIRouter, Depends, Query

# ✅ 1. 导入必要的依赖和模型
from app.models.user import User
from app.deps import get_current_user
from app.services.graph_service import tcm_graph

# ✅ 2. 声明这是一个路由实例（这句绝对不能漏！）
router = APIRouter()

# ✅ 3. 你的接口代码
@router.get("/graph/visualize")
async def get_graph_visualization(
    keyword: str = Query("发热", description="要搜索的图谱节点关键词"),
    current_user: User = Depends(get_current_user)
):
    """前端专门用来画图谱的接口"""
    data = tcm_graph.get_visual_graph(keyword)
    return {
        "code": 200,
        "data": data,
        "message": "success"
    }