# backend/app/routers/auth.py
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_
from pydantic import BaseModel, EmailStr
from app.db.session import get_db
from app.models.user import User
from app.core.security import get_password_hash, verify_password, create_access_token
from datetime import datetime

router = APIRouter()

# --- 1. 定义数据模型 (Schema) ---
# 用来接收前端发来的注册数据
class UserCreate(BaseModel):
    username: str
    password: str
    email: EmailStr  # 强制验证邮箱格式\
    gender: str

# 用来接收登录数据
class UserLogin(BaseModel):
    username: str
    password: str

# 用来返回 Token 给前端
class Token(BaseModel):
    access_token: str
    token_type: str
    username: str
    is_superuser: bool = False

# --- 2. 注册接口 ---
@router.post("/register", response_model=Token)
async def register(user_data: UserCreate, db: AsyncSession = Depends(get_db)):
    # A. 检查用户名或邮箱是否已经存在
    # select * from users where username=xxx OR email=xxx
    result = await db.execute(
        select(User).where(
            or_(User.username == user_data.username, User.email == user_data.email)
        )
    )
    if result.scalars().first():
        raise HTTPException(
            status_code=400, 
            detail="用户名或邮箱已存在"
        )

    # B. 创建新用户 (记得加密密码！)
    new_user = User(
        username=user_data.username,
        email=user_data.email,
        hashed_password=get_password_hash(user_data.password),
        gender=user_data.gender,
        is_active=True,
        is_superuser=False,
    )
    
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)

    # C. 注册成功后，直接给用户发一个 Token，让他自动登录
    access_token = create_access_token(subject=new_user.username)
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "username": new_user.username,
        "is_superuser": new_user.is_superuser,
    }

# --- 3. 登录接口 ---
@router.post("/login", response_model=Token)
async def login(user_data: UserLogin, db: AsyncSession = Depends(get_db)):
    # A. 去数据库找这个人
    result = await db.execute(select(User).where(User.username == user_data.username))
    user = result.scalars().first()

    # B. 验证用户是否存在，以及密码是否匹配
    if not user or not verify_password(user_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # C. 生成 Token
    access_token = create_access_token(subject=user.username)
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "username": user.username,
        "is_superuser": user.is_superuser,
    }