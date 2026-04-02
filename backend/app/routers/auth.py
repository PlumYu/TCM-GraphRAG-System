"""Authentication router for user registration and login."""

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, EmailStr

from app.core.security import create_access_token, get_password_hash, verify_password
from app.models.user import User

router = APIRouter()


# --- 1. Define data models (Schema) ---


class UserCreate(BaseModel):
    """User registration request data."""

    username: str
    password: str
    email: EmailStr  # Force email format validation
    gender: str


class UserLogin(BaseModel):
    """User login request data."""

    username: str
    password: str


class Token(BaseModel):
    """Token response data."""

    access_token: str
    token_type: str
    username: str


# --- 2. Registration endpoint ---
@router.post("/register", response_model=Token)
async def register(user_data: UserCreate):
    """Register a new user and return authentication token."""
    # Check if username or email already exists
    existing_user = (
        await User.filter(username=user_data.username).first()
        or await User.filter(email=user_data.email).first()
    )

    if existing_user:
        raise HTTPException(status_code=400, detail="用户名或邮箱已存在")

    # Create new user with hashed password
    new_user = User(
        username=user_data.username,
        email=user_data.email,
        hashed_password=get_password_hash(user_data.password),
        gender=user_data.gender,
        is_active=True,
        is_superuser=False,
    )

    await new_user.save()

    # Generate token for auto-login
    access_token = create_access_token(subject=new_user.username)
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "username": new_user.username,
    }


# --- 3. Login endpoint ---
@router.post("/login", response_model=Token)
async def login(user_data: UserLogin):
    """Authenticate user and return token."""
    # Find user by username
    user = await User.get_or_none(username=user_data.username)

    # Validate user exists and password matches
    if not user or not verify_password(user_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Generate token
    access_token = create_access_token(subject=user.username)
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "username": user.username,
    }
