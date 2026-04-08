from contextlib import asynccontextmanager
from fastapi import FastAPI
from sqlalchemy import text
from app.db.session import engine
import uvicorn

from app.db.session import engine
# 引入 Base 是为了获取所有模型的元数据 (MetaData)
from app.db.base import Base
# 如果不导，SQLAlchemy 就不知道 User 类的存在，也就不会创建 users 表。
from app.models.user import User
from app.models.drug import Drug  # <--- 必须要有这一行！
from app.models.history import ChatHistory

# 导入路由
from app.routers import drugs
from app.routers import chat, graph  # ✅ 新增：导入聊天路由和图谱路由
from app.routers import auth  # ✅ 新增：导入认证路由
from app.routers import user  # 🌟 引入刚写的 user 路由
from app.routers import tongue  # 舌诊识别路由
from app.routers import speech  # 语音识别路由
from app.routers import comparison  # 方剂对比路由
from app.routers import medication  # 联合用药路由
from app.routers import tips  # 科普推送路由

from app.services.graph_service import tcm_graph

# 新增：生命周期管理（Lifespan）
@asynccontextmanager
async def lifespan(app: FastAPI):
    # 🟢 启动阶段：自动创建表结构
    print("🌱 系统启动，正在初始化数据库表结构...")
    async with engine.begin() as conn:
        # run_sync 是异步调用同步代码的桥梁
        # 这句话会检查数据库，如果表不存在就创建，存在就跳过
        await conn.run_sync(Base.metadata.create_all)
    print("✅ 表结构校验完成！")
    
    yield # 服务正常运行中...

    # 🔴 关闭阶段：释放连接
    print("👋 系统关闭，正在断开数据库...")
    await engine.dispose()

# 创建 App 实例
app = FastAPI(
    title="本草·循证 API",
    description="TCM-GraphRAG-System Backend Interface",
    version="0.1.0",
    lifespan=lifespan
)

# ✅ 2. 注册路由 (把 /drugs/xxx 的请求都转给 drugs.py 处理)
app.include_router(auth.router, prefix="/api/auth", tags=["用户认证"])
app.include_router(drugs.router, prefix="/api", tags=["中药查询"])
app.include_router(chat.router, prefix="/api", tags=["AI 问答"]) # ✅ 新增这一行
app.include_router(graph.router, prefix="/api", tags=["图谱可视化"])  # 👈 把新接口挂载到 /api/graph 路径下
app.include_router(user.router, prefix="/api", tags=["用户管理"])  # 🌟 把 user 接口挂载上去
app.include_router(tongue.router, prefix="/api", tags=["舌诊识别"])
app.include_router(speech.router, prefix="/api", tags=["语音识别"])
app.include_router(comparison.router, prefix="/api", tags=["方剂对比"])
app.include_router(medication.router, prefix="/api", tags=["联合用药"])
app.include_router(tips.router, prefix="/api", tags=["科普推送"])


@app.get("/api/health")
async def health_check():
    """Docker healthcheck 端点"""
    return {"status": "ok"}

# 这一段是为了方便直接用 python 运行 (Debug 模式)
if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)