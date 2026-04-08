from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # 数据库配置
    DB_HOST: str
    DB_PORT: int
    DB_USER: str
    DB_PASSWORD: str
    DB_NAME: str

    # 项目密钥
    SECRET_KEY: str

    # CORS 白名单（SEC-01）
    CORS_ORIGINS: str = "http://localhost:5173"

    # JWT 配置
    ACCESS_TOKEN_EXPIRE_HOURS: int = 24

    # Neo4j configuration
    NEO4J_URI: str = "neo4j://localhost:7687"
    NEO4J_USER: str = "neo4j"
    NEO4J_PASSWORD: str

    # LLM configuration
    LLM_PROVIDER: str = "qwen"  # qwen | glm | deepseek
    LLM_API_KEY: str  # Required - primary API key
    LLM_BASE_URL: Optional[str] = None  # 可选覆盖
    LLM_MODEL_NAME: Optional[str] = None  # 可选覆盖

    # 向后兼容 - DASHSCOPE_API_KEY 映射到 LLM_API_KEY
    DASHSCOPE_API_KEY: Optional[str] = None

    # 日志配置
    LOG_FORMAT: str = "text"  # text (dev) | json (prod)

    # Qdrant 配置
    QDRANT_HOST: str = "localhost"
    QDRANT_PORT: int = 6333
    QDRANT_API_KEY: Optional[str] = None  # Optional API key for authenticated Qdrant

    # 嵌入模型配置
    EMBEDDING_MODEL: str = "BAAI/bge-large-zh-v1.5"
    EMBEDDING_DEVICE: str = "cuda"
    EMBEDDING_BATCH_SIZE: int = 16
    SHOW_EMBEDDING_PROGRESS: bool = False

    # Reranker 配置 (D-01)
    RERANKER_MODEL: str = "BAAI/bge-reranker-v2-m3"
    RERANKER_BATCH_SIZE: int = 16

    # Agent 配置
    AGENT_MAX_STEPS: int = 5

    # Multi-model pool (LLM-01, D-01)
    MODEL_POOL_CONFIG: str = "[]"

    # Ollama local model (LLM-02, D-05/D-06/D-07)
    OLLAMA_BASE_URL: str = "http://localhost:11434/v1"
    OLLAMA_MODEL: str = "qwen2.5:7b"
    OLLAMA_ENABLED: bool = False
    OLLAMA_TIER: str = "heavy"
    OLLAMA_PRIORITY: int = 10

    # VLM configuration (MULT-01, MULT-03, D-16)
    VLM_PROVIDER: str = "qwen"
    VLM_API_KEY: str = ""
    VLM_BASE_URL: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    VLM_MODEL_NAME: str = "qwen-vl-plus"

    # Image upload limits (MULT-01)
    MAX_IMAGE_SIZE: int = 10485760  # 10MB
    IMAGE_MAX_DIMENSION: int = 1024  # Max pixels on longest side

    # ASR fallback (MULT-02, D-18)
    ASR_ENABLED: bool = False
    ASR_MODEL: str = "paraformer-zh"

    # Mem0 configuration (MEMO-01)
    MEM0_COLLECTION: str = "tcm_memories"
    MEM0_EMBEDDING_MODEL: str = "BAAI/bge-large-zh-v1.5"  # Reuse Phase 2 model

    # Memory TTL configuration (MEMO-06)
    MEMORY_TTL_CONSTITUTION_DAYS: int = 36500  # 体质类型：永久保存
    MEMORY_TTL_SYMPTOM_DAYS: int = 30  # 症状类型：30 天过期

    # Redis 配置 (STAB-04)
    REDIS_URL: str = "redis://localhost:6379/0"

    # Document upload 配置 (KNOW-01)
    UPLOAD_DIR: str = "uploads"
    MAX_UPLOAD_SIZE: int = 52428800  # 50MB
    DOCUMENT_COLLECTION: str = "tcm_documents"

    @property
    def DATABASE_URL(self) -> str:
        """Tortoise ORM 格式的数据库连接 URL（mysql://，非 mysql+aiomysql://）。"""
        return f"mysql://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"

    @property
    def LLM_API_KEY_RESOLVED(self) -> str:
        """解析 API 密钥，优先使用 LLM_API_KEY，兼容旧版 DASHSCOPE_API_KEY。"""
        return self.LLM_API_KEY or self.DASHSCOPE_API_KEY or ""

    @property
    def cors_origins_list(self) -> list[str]:
        """解析 CORS_ORIGINS 逗号分隔字符串为列表。"""
        return [
            origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()
        ]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_ignore_empty=True,
        extra="ignore",  # 忽略未定义的环境变量
    )


settings = Settings()

# TORTOISE_ORM configuration for Aerich
TORTOISE_ORM = {
    "connections": {
        "default": f"mysql://{settings.DB_USER}:{settings.DB_PASSWORD}@{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}"
    },
    "apps": {
        "models": {
            "models": [
                "app.models.user",
                "app.models.drug",
                "app.models.history",
                "app.models.document",
                "aerich.models",
            ],
            "default_connection": "default",
        }
    },
}
