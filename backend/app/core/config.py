from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional

class Settings(BaseSettings):
    # 数据库配置
    DB_HOST: str
    DB_PORT: int
    DB_USER: str
    DB_PASSWORD: str
    DB_NAME: str
    # 项目密钥
    SECRET_KEY: str
# ✅ 【新增】阿里云 API Key
    # Optional[str] = None 表示如果不填也不会立刻报错（但用的时候会报错）
    DASHSCOPE_API_KEY: Optional[str] = None

    # Neo4j 配置
    NEO4J_URI: str = "neo4j://localhost:7687"
    NEO4J_USER: str = "neo4j"
    NEO4J_PASSWORD: str = "tcm_password_123"

    @property
    def DATABASE_URL(self) -> str:
        return f"mysql+aiomysql://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"

    model_config = SettingsConfigDict(
        env_file=".env", 
        env_ignore_empty=True,
        extra='ignore'  # 关键：忽略 .env 里那些没定义的多余变量，防止报错
    )

settings = Settings()
