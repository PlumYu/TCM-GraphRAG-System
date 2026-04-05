"""FastAPI 依赖注入：认证、授权和服务访问。"""

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt

from app.core.config import settings
from app.core.security import ALGORITHM
from app.models.user import User
from app.services.document_service import DocumentService
from app.services.graph_service import TCMGraphService
from app.services.hybrid_retrieval import HybridRetrievalService
from app.services.llm import LLMService
from app.services.memory_service import MemoryService
from app.services.vector_service import VectorService

security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> User:
    """核心依赖：验证 JWT 令牌并返回当前用户对象。"""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        # 解码 token
        payload = jwt.decode(
            credentials.credentials, settings.SECRET_KEY, algorithms=[ALGORITHM]
        )
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    # 使用 Tortoise ORM 查询用户
    user = await User.get_or_none(username=username)
    if user is None:
        raise credentials_exception

    return user


# D-01: Service DI helpers for routers via Depends()
def get_graph_service(request: Request) -> TCMGraphService:
    """Get TCMGraphService from app state."""
    return request.app.state.graph_service


def get_vector_service(request: Request) -> VectorService:
    """Get VectorService from app state."""
    return request.app.state.vector_service


def get_hybrid_retrieval(request: Request) -> HybridRetrievalService:
    """Get HybridRetrievalService from app state."""
    return request.app.state.hybrid_retrieval


def get_llm_service(request: Request) -> LLMService:
    """Get LLMService from app state."""
    return request.app.state.llm_service


def get_memory_service(request: Request) -> MemoryService:
    """Get MemoryService from app state."""
    return request.app.state.memory_service


def get_cache_service(request: Request):
    """Get CacheService from app state (may be None if Redis unavailable)."""
    return request.app.state.cache_service


def get_reranker_service(request: Request):
    """Get RerankerService from app state."""
    return request.app.state.reranker_service


# KNOW-01: Document management DI helpers
def get_document_service(request: Request) -> DocumentService:
    """Get DocumentService from app state."""
    return request.app.state.document_service


def get_redis(request: Request):
    """Get Redis client from app state (may be None)."""
    return request.app.state.redis
