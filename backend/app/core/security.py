from datetime import datetime, timedelta
from typing import Any, Union

from jose import jwt
from passlib.context import CryptContext
from app.core.config import settings # 导入你的配置

# 1. 定义加密算法配置
# bcrypt 是目前公认最安全的哈希算法之一
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# JWT 签名算法 (通常用 HS256)
ALGORITHM = "HS256"

def create_access_token(subject: Union[str, Any], expires_delta: timedelta = None) -> str:
    """
    生成 JWT Token (用户的临时身份证)
    :param subject: 令牌的主体 (通常是 username 或 user_id)
    :param expires_delta: 过期时间
    """
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        # 如果没传过期时间，默认 30 分钟过期
        expire = datetime.utcnow() + timedelta(minutes=30)
    
    # 构造要把哪些信息塞进 Token 里
    to_encode = {"exp": expire, "sub": str(subject)}
    
    # 使用 SECRET_KEY 进行签名加密
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    验证密码是否正确
    :param plain_password: 用户输入的明文 (如 "123456")
    :param hashed_password: 数据库存的密文
    """
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    """
    把明文密码加密成哈希值
    """
    return pwd_context.hash(password)