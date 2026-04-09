"""
独立建表脚本 — Docker entrypoint 中在数据初始化之前调用
功能等同于 main.py lifespan 中的 Base.metadata.create_all
"""
import sys
import os
import asyncio

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.db.session import engine
from app.db.base import Base
# 必须导入所有 Model 类，SQLAlchemy 才能感知到要创建的表
from app.models.user import User
from app.models.drug import Drug
from app.models.history import ChatHistory
from app.models.article import Article


async def create_all_tables():
    print("🔧 正在创建数据库表结构...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await engine.dispose()
    print("✅ 表结构创建完成！")


if __name__ == "__main__":
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(create_all_tables())
