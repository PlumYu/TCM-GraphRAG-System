from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Database configuration
    DB_HOST: str
    DB_PORT: int
    DB_USER: str
    DB_PASSWORD: str
    DB_NAME: str

    # Project secret key
    SECRET_KEY: str

    # Neo4j configuration
    NEO4J_URI: str = "neo4j://localhost:7687"
    NEO4J_USER: str = "neo4j"
    NEO4J_PASSWORD: str = "tcm_password_123"

    # LLM configuration
    LLM_PROVIDER: str = "qwen"  # qwen | glm | deepseek
    LLM_API_KEY: str  # Required - primary API key
    LLM_BASE_URL: Optional[str] = None  # Optional override
    LLM_MODEL_NAME: Optional[str] = None  # Optional override

    # Backward compatibility - DASHSCOPE_API_KEY maps to LLM_API_KEY
    DASHSCOPE_API_KEY: Optional[str] = None

    # Logging configuration
    LOG_FORMAT: str = "text"  # text (dev) | json (prod)

    # Qdrant configuration
    QDRANT_HOST: str = "localhost"
    QDRANT_PORT: int = 6333
    QDRANT_API_KEY: Optional[str] = None  # Optional API key for authenticated Qdrant

    # Embedding model configuration
    EMBEDDING_MODEL: str = "BAAI/bge-large-zh-v1.5"
    EMBEDDING_DEVICE: str = "cuda"
    EMBEDDING_BATCH_SIZE: int = 16

    # Agent configuration (AGNT-04)
    AGENT_MAX_STEPS: int = 5

    # Mem0 configuration (MEMO-01)
    MEM0_COLLECTION: str = "tcm_memories"
    MEM0_EMBEDDING_MODEL: str = "BAAI/bge-large-zh-v1.5"  # Reuse Phase 2 model

    # Memory TTL configuration (MEMO-06)
    MEMORY_TTL_CONSTITUTION_DAYS: int = (
        36500  # Constitution type: permanent (100 years)
    )
    MEMORY_TTL_SYMPTOM_DAYS: int = 30  # Symptom type: 30 days expiry

    @property
    def DATABASE_URL(self) -> str:
        """Tortoise ORM format: mysql:// (NOT mysql+aiomysql://)"""
        return f"mysql://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"

    @property
    def LLM_API_KEY_RESOLVED(self) -> str:
        """Resolve API key from LLM_API_KEY or DASHSCOPE_API_KEY for backward compatibility."""
        return self.LLM_API_KEY or self.DASHSCOPE_API_KEY or ""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_ignore_empty=True,
        extra="ignore",  # Ignore undefined env variables
    )


settings = Settings()

# TORTOISE_ORM configuration for Aerich
TORTOISE_ORM = {
    "connections": {
        "default": f"mysql://{settings.DB_USER}:{settings.DB_PASSWORD}@{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}"
    },
    "apps": {
        "models": {
            "models": ["app.models.user", "app.models.drug", "app.models.history"],
            "default_connection": "default",
        }
    },
}
