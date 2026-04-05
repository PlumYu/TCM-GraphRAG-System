"""ModelPool, ProviderHealth, build_model_pool_from_config 单元测试。"""

import time
from unittest.mock import MagicMock, patch

import pytest

from app.services.model_pool import (
    ModelPool,
    ModelTier,
    ProviderConfig,
    ProviderHealth,
    build_model_pool_from_config,
)

# ==========================================
# Fixtures
# ==========================================


def _make_provider(
    name: str = "test",
    tier: ModelTier = ModelTier.HEAVY,
    priority: int = 1,
    enabled: bool = True,
) -> ProviderConfig:
    """创建测试用 ProviderConfig。"""
    return ProviderConfig(
        name=name,
        base_url=f"http://{name}.test/v1",
        api_key=f"sk-{name}",
        model_name=f"{name}-model",
        tier=tier,
        priority=priority,
        enabled=enabled,
    )


@pytest.fixture
def heavy_provider() -> ProviderConfig:
    return _make_provider("heavy-1", ModelTier.HEAVY, priority=1)


@pytest.fixture
def light_provider() -> ProviderConfig:
    return _make_provider("light-1", ModelTier.LIGHT, priority=1)


@pytest.fixture
def multi_pool() -> ModelPool:
    """2 HEAVY + 1 LIGHT provider pool."""
    providers = [
        _make_provider("heavy-1", ModelTier.HEAVY, priority=1),
        _make_provider("heavy-2", ModelTier.HEAVY, priority=2),
        _make_provider("light-1", ModelTier.LIGHT, priority=1),
    ]
    return ModelPool(providers)


# ==========================================
# ModelPool Tests
# ==========================================


@patch("app.services.model_pool.ChatOpenAI")
def test_get_llm_returns_heavy_tier_by_default(mock_chat_openai: MagicMock) -> None:
    """默认 get_llm() 返回 HEAVY tier 的 ChatOpenAI 实例。"""
    mock_chat_openai.return_value = MagicMock()
    pool = ModelPool([_make_provider("qwen", ModelTier.HEAVY, priority=1)])

    result = pool.get_llm()

    assert result is not None
    mock_chat_openai.assert_called_once()
    call_kwargs = mock_chat_openai.call_args
    assert call_kwargs.kwargs["api_key"] == "sk-qwen"


@patch("app.services.model_pool.ChatOpenAI")
def test_get_llm_routes_to_correct_tier(mock_chat_openai: MagicMock) -> None:
    """get_llm(tier) 返回对应 tier 的供应商。"""
    mock_light = MagicMock(name="light_llm")
    mock_heavy = MagicMock(name="heavy_llm")
    mock_chat_openai.side_effect = [mock_heavy, mock_light]

    pool = ModelPool(
        [
            _make_provider("heavy-1", ModelTier.HEAVY, priority=1),
            _make_provider("light-1", ModelTier.LIGHT, priority=1),
        ]
    )

    heavy_result = pool.get_llm(ModelTier.HEAVY)
    light_result = pool.get_llm(ModelTier.LIGHT)

    assert heavy_result is mock_heavy
    assert light_result is mock_light


@patch("app.services.model_pool.ChatOpenAI")
def test_get_llm_priority_ordering(mock_chat_openai: MagicMock) -> None:
    """优先返回 priority 值更小的供应商。"""
    mock_p1 = MagicMock(name="priority_1")
    mock_chat_openai.return_value = mock_p1

    pool = ModelPool(
        [
            _make_provider("heavy-2", ModelTier.HEAVY, priority=2),
            _make_provider("heavy-1", ModelTier.HEAVY, priority=1),
        ]
    )

    result = pool.get_llm(ModelTier.HEAVY)

    # Should pick heavy-1 (priority=1) first
    assert result is mock_p1
    call_kwargs = mock_chat_openai.call_args
    assert call_kwargs.kwargs["api_key"] == "sk-heavy-1"


@patch("app.services.model_pool.ChatOpenAI")
def test_get_llm_cross_tier_fallback(mock_chat_openai: MagicMock) -> None:
    """所有 HEAVY 供应商不健康时，回退到 LIGHT 供应商。"""
    mock_light = MagicMock(name="light_fallback")
    mock_chat_openai.return_value = mock_light

    pool = ModelPool(
        [
            _make_provider("heavy-1", ModelTier.HEAVY, priority=1),
            _make_provider("light-1", ModelTier.LIGHT, priority=1),
        ]
    )

    # Mark heavy-1 unhealthy
    pool.mark_unhealthy("heavy-1")

    result = pool.get_llm(ModelTier.HEAVY)

    assert result is mock_light
    # light-1 was used
    assert pool.get_provider_name(result) == "light-1"


@patch("app.services.model_pool.ChatOpenAI")
def test_get_llm_all_unhealthy_raises(mock_chat_openai: MagicMock) -> None:
    """所有供应商不健康且冷却未过时，抛出 RuntimeError。"""
    pool = ModelPool(
        [
            _make_provider("heavy-1", ModelTier.HEAVY, priority=1),
            _make_provider("light-1", ModelTier.LIGHT, priority=1),
        ]
    )

    pool.mark_unhealthy("heavy-1")
    pool.mark_unhealthy("light-1")

    with pytest.raises(RuntimeError, match="All LLM providers are unhealthy"):
        pool.get_llm(ModelTier.HEAVY)


# ==========================================
# ProviderHealth Tests
# ==========================================


def test_provider_health_mark_unhealthy() -> None:
    """mark_unhealthy 设置 healthy=False 并递增 failure_count。"""
    health = ProviderHealth()

    assert health.healthy is True
    assert health.failure_count == 0

    health.mark_unhealthy()

    assert health.healthy is False
    assert health.failure_count == 1
    assert health.last_failure > 0


def test_provider_health_check_recovery_before_cooldown() -> None:
    """冷却时间未过时，check_recovery 返回 False。"""
    health = ProviderHealth(cooldown_seconds=60.0)
    health.mark_unhealthy()

    # Immediately after marking unhealthy, cooldown not elapsed
    result = health.check_recovery()

    assert result is False
    assert health.healthy is False


def test_provider_health_check_recovery_after_cooldown() -> None:
    """冷却时间过后，check_recovery 返回 True 并恢复健康。"""
    health = ProviderHealth(cooldown_seconds=60.0)
    health.mark_unhealthy()

    # Simulate cooldown elapsed by manipulating last_failure
    health.last_failure = time.monotonic() - 61.0

    result = health.check_recovery()

    assert result is True
    assert health.healthy is True
    assert health.failure_count == 0


# ==========================================
# build_model_pool_from_config Tests
# ==========================================


@patch("app.services.model_pool.ChatOpenAI")
def test_build_model_pool_from_config_legacy(mock_chat_openai: MagicMock) -> None:
    """空 MODEL_POOL_CONFIG 时使用 legacy 单供应商回退。"""
    mock_settings = MagicMock()
    mock_settings.MODEL_POOL_CONFIG = "[]"
    mock_settings.LLM_PROVIDER = "qwen"
    mock_settings.LLM_API_KEY = "sk-test"
    mock_settings.LLM_API_KEY_RESOLVED = "sk-test"
    mock_settings.LLM_BASE_URL = None
    mock_settings.LLM_MODEL_NAME = None
    mock_settings.OLLAMA_ENABLED = False

    pool = build_model_pool_from_config(mock_settings)

    assert pool.provider_count == 1
    # Verify it works
    mock_chat_openai.return_value = MagicMock()
    llm = pool.get_llm(ModelTier.HEAVY)
    assert llm is not None


@patch("app.services.model_pool.ChatOpenAI")
def test_build_model_pool_from_config_with_ollama(
    mock_chat_openai: MagicMock,
) -> None:
    """OLLAMA_ENABLED=True 时，pool 包含 ollama 供应商。"""
    mock_settings = MagicMock()
    mock_settings.MODEL_POOL_CONFIG = "[]"
    mock_settings.LLM_PROVIDER = "qwen"
    mock_settings.LLM_API_KEY = "sk-test"
    mock_settings.LLM_API_KEY_RESOLVED = "sk-test"
    mock_settings.LLM_BASE_URL = None
    mock_settings.LLM_MODEL_NAME = None
    mock_settings.OLLAMA_ENABLED = True
    mock_settings.OLLAMA_BASE_URL = "http://localhost:11434/v1"
    mock_settings.OLLAMA_MODEL = "qwen2.5:7b"
    mock_settings.OLLAMA_TIER = "heavy"
    mock_settings.OLLAMA_PRIORITY = 10

    pool = build_model_pool_from_config(mock_settings)

    # 1 legacy + 1 ollama = 2
    assert pool.provider_count == 2


@patch("app.services.model_pool.ChatOpenAI")
def test_provider_count_excludes_disabled(mock_chat_openai: MagicMock) -> None:
    """disabled 的供应商不计入 provider_count。"""
    pool = ModelPool(
        [
            _make_provider("enabled-1", ModelTier.HEAVY, priority=1, enabled=True),
            _make_provider("disabled-1", ModelTier.HEAVY, priority=2, enabled=False),
        ]
    )

    assert pool.provider_count == 1
