"""FastAPI 依赖注入：认证、授权和服务访问。"""

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import InvalidTokenError

from app.core.config import settings
from app.core.security import ALGORITHM
from app.models.user import ROLE_HIERARCHY, User, UserRole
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
    except InvalidTokenError:
        raise credentials_exception

    # 使用 Tortoise ORM 查询用户
    user = await User.get_or_none(username=username)
    if user is None:
        raise credentials_exception

    # D-07: 旧 JWT 无 role claim 时，从 DB 获取角色（迁移后默认 patient）
    role_claim: str | None = payload.get("role")
    if role_claim is not None:
        try:
            user.role = UserRole(role_claim)
        except ValueError:
            user.role = UserRole.PATIENT

    return user


# D-01: 路由服务依赖注入辅助函数
def get_graph_service(request: Request) -> TCMGraphService:
    """从应用状态获取 TCMGraphService。"""
    return request.app.state.graph_service


def get_vector_service(request: Request) -> VectorService:
    """从应用状态获取 VectorService。"""
    return request.app.state.vector_service


def get_hybrid_retrieval(request: Request) -> HybridRetrievalService:
    """从应用状态获取 HybridRetrievalService。"""
    return request.app.state.hybrid_retrieval


def get_llm_service(request: Request) -> LLMService:
    """从应用状态获取 LLMService。"""
    return request.app.state.llm_service


def get_memory_service(request: Request) -> MemoryService:
    """从应用状态获取 MemoryService。"""
    return request.app.state.memory_service


def get_cache_service(request: Request):
    """从应用状态获取 CacheService（Redis 不可用时为 None）。"""
    return request.app.state.cache_service


def get_reranker_service(request: Request):
    """从应用状态获取 RerankerService。"""
    return request.app.state.reranker_service


# KNOW-01: 文档管理依赖注入
def get_document_service(request: Request) -> DocumentService:
    """从应用状态获取 DocumentService。"""
    return request.app.state.document_service


def get_redis(request: Request):
    """从应用状态获取 Redis 客户端（可能为 None）。"""
    return request.app.state.redis


# KNOW-04: 中药管理依赖注入
def get_drug_management_service(request: Request) -> "DrugManagementService":
    """从应用状态获取 DrugManagementService。"""
    from app.services.drug_management_service import DrugManagementService  # noqa: F811

    svc: DrugManagementService = request.app.state.drug_management_service
    return svc


async def get_superuser(
    user: User = Depends(get_current_user),
) -> User:
    """超级用户权限校验，非超级用户返回 403。"""
    if not user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required",
        )
    return user


def require_role(minimum_role: UserRole):
    """工厂函数：返回检查用户角色层级是否达到最低要求的 FastAPI 依赖。"""

    async def _role_dependency(
        user: User = Depends(get_current_user),
    ) -> User:
        user_level = ROLE_HIERARCHY.get(user.role, 0)
        required_level = ROLE_HIERARCHY[minimum_role]
        if user_level < required_level:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Requires {minimum_role.value} role or higher",
            )
        return user

    return _role_dependency
