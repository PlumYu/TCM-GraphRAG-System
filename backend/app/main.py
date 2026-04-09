"""FastAPI 应用入口，负责 Tortoise ORM 生命周期管理。"""

import logging
from contextlib import asynccontextmanager

import uvicorn
from fastapi import Depends, FastAPI, Response
from tortoise import Tortoise

from app.core.config import TORTOISE_ORM, settings
from app.core.logging import setup_logging
from app.deps import require_role
from app.models.user import UserRole

# 导入路由
from app.routers import admin as admin_router_module
from app.routers import auth, chat, documents, drugs, graph, memory, multimodal, user

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期上下文管理器，处理启动和关闭事件。"""
    # 首先配置日志
    setup_logging(settings.LOG_FORMAT)
    logger.info("系统启动", extra={"phase": "lifespan_start"})

    # Initialize Tortoise ORM with global fallback for backward compatibility
    await Tortoise.init(config=TORTOISE_ORM)

    # 仅为缺失的表生成 schema（保留已有数据）
    await Tortoise.generate_schemas(safe=True)

    logger.info(
        "数据库初始化完成",
        extra={
            "db_url": settings.DATABASE_URL,
            "tables": ["users", "drugs", "chat_history", "documents"],
        },
    )

    # D-01: Service initialization (lifespan-managed DI)
    from app.services.graph_service import TCMGraphService
    from app.services.hybrid_retrieval import HybridRetrievalService
    from app.services.llm import LLMService
    from app.services.memory_service import MemoryService
    from app.services.model_pool import build_model_pool_from_config
    from app.services.reranker_service import RerankerService
    from app.services.vector_service import VectorService
    from app.tools.registry import register_services

    app.state.vector_service = VectorService()
    app.state.graph_service = TCMGraphService()
    model_pool = build_model_pool_from_config(settings)
    app.state.model_pool = model_pool
    app.state.llm_service = LLMService(model_pool)
    logger.info(
        "ModelPool initialized",
        extra={"providers": model_pool.provider_count},
    )
    app.state.reranker_service = RerankerService()

    # Redis + Cache (STAB-04, graceful degradation per Pitfall 4)
    import redis.asyncio as aioredis

    from app.services.cache_service import CacheService

    try:
        redis_client = aioredis.from_url(settings.REDIS_URL, decode_responses=False)
        await redis_client.ping()
        app.state.redis = redis_client
        app.state.cache_service = CacheService(redis_client)
        logger.info(
            "Redis cache enabled",
            extra={"redis_url": settings.REDIS_URL},
        )
    except Exception as e:
        logger.warning(
            "Redis unavailable, cache disabled",
            extra={"error": str(e), "redis_url": settings.REDIS_URL},
        )
        app.state.redis = None
        app.state.cache_service = None

    # Ensure tcm_documents collection for uploaded content (KNOW-01)
    from qdrant_client.models import Distance, PayloadSchemaType, VectorParams

    if not app.state.vector_service.client.collection_exists(
        settings.DOCUMENT_COLLECTION
    ):
        app.state.vector_service.client.create_collection(
            collection_name=settings.DOCUMENT_COLLECTION,
            vectors_config=VectorParams(size=1024, distance=Distance.COSINE),
        )
        logger.info(
            "Qdrant collection created",
            extra={"collection": settings.DOCUMENT_COLLECTION},
        )
    # Create payload index for document_id filtering (KNOW-06)
    try:
        app.state.vector_service.client.create_payload_index(
            collection_name=settings.DOCUMENT_COLLECTION,
            field_name="document_id",
            field_schema=PayloadSchemaType.INTEGER,
        )
    except Exception:
        pass  # Index may already exist

    # Initialize DocumentService (KNOW-01)
    from app.services.document_service import DocumentService

    app.state.document_service = DocumentService(
        vector_service=app.state.vector_service,
        redis_client=app.state.redis,
    )

    app.state.hybrid_retrieval = HybridRetrievalService(
        vector_service=app.state.vector_service,
        graph_service=app.state.graph_service,
        cache_service=app.state.cache_service,
        reranker=app.state.reranker_service,
    )
    app.state.memory_service = MemoryService()
    logger.info("服务初始化完成", extra={"phase": "services_ready"})

    # VLM Service for image recognition (MULT-01, MULT-03)
    from app.services.vlm_service import VLMService

    app.state.vlm_service = VLMService()
    if app.state.vlm_service.available:
        logger.info("VLM service ready", extra={"model": settings.VLM_MODEL_NAME})
    else:
        logger.warning("VLM service unavailable (VLM_API_KEY not set)")

    # ASR fallback service (MULT-02, D-18) — optional
    from app.services.asr_service import ASRService

    app.state.asr_service = ASRService()

    # 初始化 DrugManagementService（KNOW-04）
    from app.services.drug_management_service import DrugManagementService

    app.state.drug_management_service = DrugManagementService(
        graph_service=app.state.graph_service,
        vector_service=app.state.vector_service,
        cache_service=app.state.cache_service,
    )

    # Register services for agent tools (Pitfall 2 workaround)
    register_services(
        {
            "graph_service": app.state.graph_service,
            "vector_service": app.state.vector_service,
            "llm_service": app.state.llm_service,
            "hybrid_retrieval": app.state.hybrid_retrieval,
            "memory_service": app.state.memory_service,
            "cache_service": app.state.cache_service,  # May be None
            "reranker_service": app.state.reranker_service,
            "document_service": app.state.document_service,
            "drug_management_service": app.state.drug_management_service,
            "model_pool": app.state.model_pool,
            "vlm_service": app.state.vlm_service,
            "asr_service": app.state.asr_service,
        }
    )

    yield  # 服务器运行中

    # Cleanup: close connections
    if app.state.redis is not None:
        await app.state.redis.close()
    await app.state.graph_service.close()
    await Tortoise.close_connections()
    logger.info("连接关闭", extra={"phase": "lifespan_end"})


# Create App instance
app = FastAPI(
    title="本草·循证 API",
    description="TCM-GraphRAG-System Backend Interface",
    version="2.0.0",
    lifespan=lifespan,
)

# CORS middleware for cross-origin requests
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health_check():
    """健康检查端点。"""
    return Response(status_code=200, content="OK")


# 注册路由
app.include_router(auth.router, prefix="/api/auth", tags=["用户认证"])
app.include_router(drugs.router, prefix="/api/drugs", tags=["中药查询"])
app.include_router(chat.router, prefix="/api", tags=["AI 问答"])
app.include_router(graph.router, prefix="/api", tags=["图谱可视化"])
app.include_router(user.router, prefix="/api", tags=["用户管理"])
app.include_router(memory.router, prefix="/api", tags=["记忆管理"])
app.include_router(
    documents.router,
    prefix="/api/documents",
    tags=["文档管理"],
    dependencies=[Depends(require_role(UserRole.DOCTOR))],
)
app.include_router(admin_router_module.router, prefix="/api/admin", tags=["管理后台"])
app.include_router(multimodal.router, prefix="/api/multimodal", tags=["多模态"])

# 调试模式入口
if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
