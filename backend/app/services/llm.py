"""Unified LLM service supporting Qwen, GLM, DeepSeek via ChatOpenAI."""

import logging
from typing import AsyncIterator, Dict, List

from langchain_openai import ChatOpenAI

from app.core.config import settings

logger = logging.getLogger(__name__)


class LLMService:
    """
    Unified LLM service supporting multiple providers.

    Provider switching controlled by LLM_PROVIDER environment variable.
    All providers use OpenAI-compatible interface via ChatOpenAI.
    """

    _instance = None
    _llm: ChatOpenAI = None

    # Provider configuration mapping (per RESEARCH.md Pattern 4)
    PROVIDER_CONFIGS = {
        "qwen": {
            "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
            "default_model": "qwen-plus",
        },
        "glm": {
            "base_url": "https://open.bigmodel.cn/api/paas/v4/",
            "default_model": "glm-4",
        },
        "deepseek": {
            "base_url": "https://api.deepseek.com/v1",
            "default_model": "deepseek-chat",
        },
    }

    def __new__(cls):
        """Singleton pattern to ensure single LLM instance."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialize()
        return cls._instance

    def _initialize(self):
        """Initialize ChatOpenAI with provider-specific configuration."""
        provider = settings.LLM_PROVIDER.lower()
        if provider not in self.PROVIDER_CONFIGS:
            logger.warning(
                "Unknown LLM provider, falling back to qwen",
                extra={"requested": provider, "fallback": "qwen"},
            )
            provider = "qwen"

        config = self.PROVIDER_CONFIGS[provider]

        # Allow override from settings (per CONTEXT.md discretion)
        base_url = settings.LLM_BASE_URL or config["base_url"]
        model = settings.LLM_MODEL_NAME or config["default_model"]
        api_key = settings.LLM_API_KEY_RESOLVED  # Handles backward compatibility

        self._llm = ChatOpenAI(
            api_key=api_key,
            base_url=base_url,
            model=model,
            temperature=0,  # Per existing nodes.py pattern
        )

        logger.info(
            "LLM service initialized",
            extra={
                "provider": provider,
                "model": model,
                "base_url": base_url,
            },
        )

    def get_llm(self) -> ChatOpenAI:
        """Get the ChatOpenAI instance for direct use."""
        return self._llm

    async def call(self, messages: List[Dict]) -> str:
        """
        Non-streaming call.

        Args:
            messages: List of message dicts with role and content

        Returns:
            Response content string
        """
        response = await self._llm.ainvoke(messages)
        return response.content

    async def stream(self, messages: List[Dict]) -> AsyncIterator[str]:
        """
        Streaming call for SSE responses.

        Args:
            messages: List of message dicts with role and content

        Yields:
            Content chunks as strings
        """
        async for chunk in self._llm.astream(messages):
            yield chunk.content


# Singleton instance for application-wide use
llm_service = LLMService()
