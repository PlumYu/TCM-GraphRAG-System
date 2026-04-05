"""统一 LLM 服务，通过 ModelPool 支持多供应商分层路由和故障转移。"""

import logging
from typing import AsyncIterator

import httpx
from langchain_openai import ChatOpenAI
from tenacity import (
    before_sleep_log,
    retry,
    retry_if_exception,
    stop_after_attempt,
    wait_exponential,
)

from app.services.model_pool import ModelPool, ModelTier

logger = logging.getLogger(__name__)


def _is_retryable_llm_error(exc: BaseException) -> bool:
    """Determine if an LLM error is transient and worth retrying."""
    if isinstance(exc, (httpx.TimeoutException, ConnectionError, TimeoutError)):
        return True
    if isinstance(exc, httpx.HTTPStatusError):
        return exc.response.status_code in (429, 500, 502, 503, 504)
    return False


_llm_retry = retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=0.5, min=0.5, max=2),
    retry=retry_if_exception(_is_retryable_llm_error),
    before_sleep=before_sleep_log(logger, logging.WARNING),
    reraise=True,
)


class LLMService:
    """
    统一 LLM 服务，通过 ModelPool 实现多供应商分层路由。

    通过构造函数注入 ModelPool，支持 tier-based 路由（light/heavy）。
    """

    def __init__(self, model_pool: ModelPool) -> None:
        self._pool = model_pool

    def get_llm(self, tier: str = "heavy") -> ChatOpenAI:
        """获取指定 tier 的 ChatOpenAI 实例。"""
        model_tier = ModelTier(tier)
        return self._pool.get_llm(model_tier)

    @_llm_retry
    async def call(self, messages: list[dict], tier: str = "heavy") -> str:
        """
        非流式调用，支持 tier 路由和故障转移 (D-10)。

        Args:
            messages: 消息字典列表，包含 role 和 content
            tier: 模型分层，"light" 或 "heavy"

        Returns:
            响应内容字符串
        """
        llm = self.get_llm(tier=tier)
        provider_name = self._pool.get_provider_name(llm)
        logger.info(
            "LLM call",
            extra={"tier": tier, "provider": provider_name},
        )
        try:
            response = await llm.ainvoke(messages)
            return response.content
        except Exception as e:
            if _is_retryable_llm_error(e) and provider_name:
                self._pool.mark_unhealthy(provider_name)
            raise

    async def stream(
        self, messages: list[dict], tier: str = "heavy"
    ) -> AsyncIterator[str]:
        """
        流式调用，用于 SSE 响应。

        Args:
            messages: 消息字典列表，包含 role 和 content
            tier: 模型分层，"light" 或 "heavy"

        Yields:
            文本片段字符串
        """
        llm = self.get_llm(tier=tier)
        provider_name = self._pool.get_provider_name(llm)
        logger.info(
            "LLM stream",
            extra={"tier": tier, "provider": provider_name},
        )
        async for chunk in llm.astream(messages):
            yield chunk.content
