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

@app.get("/")
async def root():
    return {
        "message": "System is running"
    }

@app.get("/test-db")
async def test_db():
    try:
        async with engine.connect() as conn:
            result = await conn.execute(text("SELECT 1"))
            value = result.scalar()
            return {
                "status": "success", 
                "result": value, 
                "message": "数据库连接成功！MySQL 准备就绪。"
            }
    except Exception as e:
        return {
            "status": "error", 
            "message": f"连接失败: {str(e)}"
        }

# 这一段是为了方便直接用 python 运行 (Debug 模式)
if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)