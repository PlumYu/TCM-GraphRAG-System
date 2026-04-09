"""用户认证路由：注册与登录。"""

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, EmailStr, Field

from app.core.security import create_access_token, get_password_hash, verify_password
from app.models.user import User, UserRole

router = APIRouter()


# --- 1. 数据模型定义（Schema）---


class UserCreate(BaseModel):
    """用户注册请求数据。"""

    username: str
    password: str = Field(min_length=8)  # SEC-02: 密码最少 8 位
    email: EmailStr  # 强制邮箱格式校验
    gender: str


class UserLogin(BaseModel):
    """用户登录请求数据。"""

    username: str
    password: str


class Token(BaseModel):
    """Token 响应数据。"""

    access_token: str
    token_type: str
    username: str
    role: str


# --- 2. 注册端点 ---
@router.post("/register", response_model=Token)
async def register(user_data: UserCreate):
    """注册新用户并返回认证 Token。"""
    # 检查用户名或邮箱是否已存在
    existing_user = (
        await User.filter(username=user_data.username).first()
        or await User.filter(email=user_data.email).first()
    )

    if existing_user:
        raise HTTPException(status_code=400, detail="用户名或邮箱已存在")

    # 创建新用户，密码加密存储
    new_user = User(
        username=user_data.username,
        email=user_data.email,
        hashed_password=get_password_hash(user_data.password),
        gender=user_data.gender,
        is_active=True,
        is_superuser=False,
    )

    await new_user.save()

    # 生成 token，实现注册后自动登录
    access_token = create_access_token(
        subject=new_user.username, role=UserRole.PATIENT.value
    )
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "username": new_user.username,
        "role": UserRole.PATIENT.value,
    }


# --- 3. 登录端点 ---
@router.post("/login", response_model=Token)
async def login(user_data: UserLogin):
    """验证用户凭证并返回 Token。"""
    # 根据用户名查找用户
    user = await User.get_or_none(username=user_data.username)

    # 验证用户存在且密码匹配
    if not user or not verify_password(user_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # 生成 token
    access_token = create_access_token(subject=user.username, role=user.role.value)
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "username": user.username,
        "role": user.role.value,
    }
