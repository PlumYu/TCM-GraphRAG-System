"""多供应商 LLM 模型池：支持分层路由、健康检测和自动故障转移。"""

import json
import logging
import time
from dataclasses import dataclass
from enum import Enum

from langchain_openai import ChatOpenAI

logger = logging.getLogger(__name__)


# 供应商配置映射（从 LLMService 迁移，用于 legacy 单供应商回退）
LEGACY_PROVIDER_CONFIGS = {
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


class ModelTier(str, Enum):
    """模型分层：轻量（闲聊）vs 重型（医疗问答）。"""

    LIGHT = "light"
    HEAVY = "heavy"


@dataclass
class ProviderConfig:
    """单个 LLM 供应商的配置。"""

    name: str  # provider identifier, e.g. "qwen-heavy"
    base_url: str
    api_key: str
    model_name: str
    tier: ModelTier
    priority: int  # lower = higher priority, per D-12
    enabled: bool = True


@dataclass
class ProviderHealth:
    """供应商健康状态追踪，支持 60s 冷却恢复 (D-11)。"""

    healthy: bool = True
    last_failure: float = 0.0  # time.monotonic timestamp
    failure_count: int = 0
    cooldown_seconds: float = 60.0  # per D-11

    def mark_unhealthy(self) -> None:
        """标记供应商为不健康状态。"""
        self.healthy = False
        self.last_failure = time.monotonic()
        self.failure_count += 1

    def check_recovery(self) -> bool:
        """检查冷却时间是否已过，若是则恢复健康状态。"""
        if self.healthy:
            return True
        elapsed = time.monotonic() - self.last_failure
        if elapsed >= self.cooldown_seconds:
            self.healthy = True
            self.failure_count = 0
            return True
        return False


class ModelPool:
    """多供应商模型池，支持分层路由和故障转移。"""

    def __init__(self, providers: list[ProviderConfig]) -> None:
        self._providers = providers
        self._health: dict[str, ProviderHealth] = {
            p.name: ProviderHealth() for p in providers
        }
        self._llm_cache: dict[str, ChatOpenAI] = {}

    def get_llm(self, tier: ModelTier = ModelTier.HEAVY) -> ChatOpenAI:
        """根据 tier 获取健康的 LLM 实例，支持优先级排序和跨层回退。"""
        # 按 tier 过滤 + 按 priority 排序
        candidates = sorted(
            [p for p in self._providers if p.tier == tier and p.enabled],
            key=lambda p: p.priority,
        )

        # 在目标 tier 内查找健康供应商
        for provider in candidates:
            health = self._health[provider.name]
            health.check_recovery()
            if health.healthy:
                logger.info(
                    "LLM provider selected",
                    extra={
                        "provider": provider.name,
                        "tier": tier.value,
                        "priority": provider.priority,
                    },
                )
                return self._get_or_create_llm(provider)

        # 跨层回退：尝试所有其他健康且启用的供应商
        fallback_candidates = sorted(
            [p for p in self._providers if p.tier != tier and p.enabled],
            key=lambda p: p.priority,
        )
        for provider in fallback_candidates:
            health = self._health[provider.name]
            health.check_recovery()
            if health.healthy:
                logger.warning(
                    "Cross-tier fallback",
                    extra={
                        "requested_tier": tier.value,
                        "fallback_provider": provider.name,
                        "fallback_tier": provider.tier.value,
                    },
                )
                return self._get_or_create_llm(provider)

        raise RuntimeError("All LLM providers are unhealthy")

    def mark_unhealthy(self, provider_name: str) -> None:
        """标记指定供应商为不健康。"""
        if provider_name in self._health:
            self._health[provider_name].mark_unhealthy()
            logger.warning(
                "Provider marked unhealthy",
                extra={
                    "provider": provider_name,
                    "failure_count": self._health[provider_name].failure_count,
                },
            )

    def get_provider_name(self, llm: ChatOpenAI) -> str | None:
        """从 _llm_cache 反查供应商名称。"""
        for name, cached_llm in self._llm_cache.items():
            if cached_llm is llm:
                return name
        return None

    def _get_or_create_llm(self, provider: ProviderConfig) -> ChatOpenAI:
        """获取或创建 ChatOpenAI 实例（按 provider.name 缓存）。"""
        if provider.name not in self._llm_cache:
            self._llm_cache[provider.name] = ChatOpenAI(
                api_key=provider.api_key,
                base_url=provider.base_url,
                model=provider.model_name,
                temperature=0,
            )
        return self._llm_cache[provider.name]

    @property
    def provider_count(self) -> int:
        """返回已启用的供应商数量。"""
        return len([p for p in self._providers if p.enabled])


def build_model_pool_from_config(settings: object) -> ModelPool:
    """从 Settings 构建 ModelPool，支持 JSON 多供应商配置和 legacy 单供应商回退。"""
    providers: list[ProviderConfig] = []

    model_pool_config = getattr(settings, "MODEL_POOL_CONFIG", "[]")

    # 尝试从 MODEL_POOL_CONFIG 解析 JSON 数组
    if model_pool_config and model_pool_config.strip() != "[]":
        try:
            raw_configs = json.loads(model_pool_config)
            for cfg in raw_configs:
                providers.append(
                    ProviderConfig(
                        name=cfg["name"],
                        base_url=cfg["base_url"],
                        api_key=cfg["api_key"],
                        model_name=cfg["model_name"],
                        tier=ModelTier(cfg["tier"]),
                        priority=cfg["priority"],
                        enabled=cfg.get("enabled", True),
                    )
                )
            logger.info(
                "ModelPool configured from MODEL_POOL_CONFIG",
                extra={"provider_count": len(providers)},
            )
        except (json.JSONDecodeError, KeyError) as e:
            logger.warning(
                "Invalid MODEL_POOL_CONFIG, falling back to legacy",
                extra={"error": str(e)},
            )
            providers = []

    # legacy 单供应商回退
    if not providers:
        provider_name = getattr(settings, "LLM_PROVIDER", "qwen").lower()
        if provider_name not in LEGACY_PROVIDER_CONFIGS:
            logger.warning(
                "Unknown LLM provider, falling back to qwen",
                extra={"requested": provider_name},
            )
            provider_name = "qwen"

        legacy_cfg = LEGACY_PROVIDER_CONFIGS[provider_name]
        base_url = getattr(settings, "LLM_BASE_URL", None) or legacy_cfg["base_url"]
        model_name = (
            getattr(settings, "LLM_MODEL_NAME", None) or legacy_cfg["default_model"]
        )
        api_key = getattr(settings, "LLM_API_KEY_RESOLVED", None) or getattr(
            settings, "LLM_API_KEY", ""
        )

        providers.append(
            ProviderConfig(
                name=provider_name,
                base_url=base_url,
                api_key=api_key,
                model_name=model_name,
                tier=ModelTier.HEAVY,
                priority=1,
            )
        )
        logger.info(
            "ModelPool configured from legacy env vars",
            extra={"provider": provider_name, "model": model_name},
        )

    # Ollama 本地模型支持 (LLM-02, D-05/D-06/D-07)
    ollama_enabled = getattr(settings, "OLLAMA_ENABLED", False)
    if ollama_enabled:
        providers.append(
            ProviderConfig(
                name="ollama",
                base_url=getattr(
                    settings, "OLLAMA_BASE_URL", "http://localhost:11434/v1"
                ),
                api_key="ollama",
                model_name=getattr(settings, "OLLAMA_MODEL", "qwen2.5:7b"),
                tier=ModelTier(getattr(settings, "OLLAMA_TIER", "heavy")),
                priority=getattr(settings, "OLLAMA_PRIORITY", 10),
                enabled=True,
            )
        )
        logger.info(
            "Ollama provider added to ModelPool",
            extra={
                "model": getattr(settings, "OLLAMA_MODEL", "qwen2.5:7b"),
                "tier": getattr(settings, "OLLAMA_TIER", "heavy"),
            },
        )

    return ModelPool(providers)
