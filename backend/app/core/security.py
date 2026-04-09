"""安全工具：密码哈希和 JWT 令牌生成。"""

from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.core.config import settings

# JWT signing algorithm
ALGORITHM = "HS256"

# UTC timezone for JWT expiration
_UTC = timezone.utc


def create_access_token(
    subject: str,
    role: str = "patient",
    expires_delta: timedelta | None = None,
) -> str:
    """
    生成 JWT 访问令牌。

    Args:
        subject: 令牌主题（通常为用户名或用户 ID）
        role: 用户角色
        expires_delta: 令牌过期时间

    Returns:
        编码后的 JWT 令牌字符串
    """
    if expires_delta:
        expire = datetime.now(_UTC) + expires_delta
    else:
        expire = datetime.now(_UTC) + timedelta(
            hours=settings.ACCESS_TOKEN_EXPIRE_HOURS
        )

    to_encode = {"exp": expire, "sub": str(subject), "role": role}
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    验证密码是否与哈希密码匹配。

    Args:
        plain_password: 用户输入的明文密码
        hashed_password: 存储的哈希密码

    Returns:
        密码匹配返回 True，否则返回 False
    """
    return bcrypt.checkpw(
        plain_password.encode("utf-8"),
        hashed_password.encode("utf-8")
        if isinstance(hashed_password, str)
        else hashed_password,
    )


def get_password_hash(password: str) -> str:
    """
    使用 bcrypt 对明文密码进行哈希。

    Args:
        password: 待哈希的明文密码

    Returns:
        哈希后的密码字符串
    """
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
    return hashed.decode("utf-8")
