"""FastAPI application entry point with Tortoise ORM initialization."""

import logging
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, Response
from tortoise import Tortoise

from app.core.config import TORTOISE_ORM, settings
from app.core.logging import setup_logging

# Import routers
from app.routers import auth, chat, drugs, graph, memory, user

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan context manager for startup/shutdown events."""
    # Setup logging first
    setup_logging(settings.LOG_FORMAT)
    logger.info("系统启动", extra={"phase": "lifespan_start"})

    # Initialize Tortoise ORM directly (NOT register_tortoise - avoids race condition!)
    await Tortoise.init(config=TORTOISE_ORM)

    # Generate schemas only for missing tables (existing data preserved)
    await Tortoise.generate_schemas(safe=True)

    logger.info(
        "数据库初始化完成",
        extra={
            "db_url": settings.DATABASE_URL,
            "tables": ["users", "drugs", "chat_history"],
        },
    )

    yield  # Server running

    # Cleanup: close connections
    await Tortoise.close_connections()
    logger.info("数据库连接关闭", extra={"phase": "lifespan_end"})


# Create App instance
app = FastAPI(
    title="本草·循证 API",
    description="TCM-GraphRAG-System Backend Interface",
    version="2.0.0",
    lifespan=lifespan,
)


@app.get("/health")
async def health_check():
    """Health check endpoint to verify ORM initialization."""
    return Response(status_code=200, content="OK")


# Register routers
app.include_router(auth.router, prefix="/api/auth", tags=["用户认证"])
app.include_router(drugs.router, prefix="/api", tags=["中药查询"])
app.include_router(chat.router, prefix="/api", tags=["AI 问答"])
app.include_router(graph.router, prefix="/api", tags=["图谱可视化"])
app.include_router(user.router, prefix="/api", tags=["用户管理"])
app.include_router(memory.router, prefix="/api", tags=["记忆管理"])

# Debug mode entry point
if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
