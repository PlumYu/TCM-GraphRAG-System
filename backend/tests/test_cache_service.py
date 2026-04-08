"""Tests for CacheService and cache integration in HybridRetrievalService (STAB-04)."""

from unittest.mock import AsyncMock, MagicMock

import orjson
import pytest

from app.services.cache_service import DEFAULT_TTL, CacheService

# -- Fixtures --


@pytest.fixture
def mock_redis() -> AsyncMock:
    """Create a mock async Redis client."""
    redis = AsyncMock()
    redis.get = AsyncMock(return_value=None)
    redis.set = AsyncMock()
    redis.delete = AsyncMock()

    # scan_iter returns async iterator
    async def _scan_iter(match: str = "*", count: int = 100):
        return
        yield  # noqa: E275 — makes this an async generator

    redis.scan_iter = _scan_iter
    return redis


@pytest.fixture
def cache(mock_redis: AsyncMock) -> CacheService:
    """Create CacheService backed by mock Redis."""
    return CacheService(mock_redis)


# -- CacheService unit tests --


@pytest.mark.asyncio
async def test_cache_miss_returns_none(
    cache: CacheService, mock_redis: AsyncMock
) -> None:
    """cache.get returns None for uncached query."""
    mock_redis.get.return_value = None
    result = await cache.get("头痛", "tcm_drugs")
    assert result is None
    mock_redis.get.assert_called_once()


@pytest.mark.asyncio
async def test_cache_hit_returns_data(
    cache: CacheService, mock_redis: AsyncMock
) -> None:
    """cache.set then cache.get returns the cached data."""
    data = {
        "query": "头痛",
        "results": [],
        "vector_count": 0,
        "graph_count": 0,
        "merged_count": 0,
    }
    mock_redis.get.return_value = orjson.dumps(data)
    result = await cache.get("头痛", "tcm_drugs")
    assert result == data


@pytest.mark.asyncio
async def test_cache_set_stores_with_ttl(
    cache: CacheService, mock_redis: AsyncMock
) -> None:
    """cache.set stores data with default 1-hour TTL."""
    data = {"query": "头痛", "results": []}
    await cache.set("头痛", "tcm_drugs", data)
    mock_redis.set.assert_called_once()
    call_args = mock_redis.set.call_args
    assert call_args.kwargs.get("ex") == DEFAULT_TTL


@pytest.mark.asyncio
async def test_different_collections_produce_different_keys(
    cache: CacheService,
) -> None:
    """Same query with different collection produces different cache keys."""
    key_a = cache._cache_key("头痛", "tcm_drugs")
    key_b = cache._cache_key("头痛", "tcm_symptoms")
    assert key_a != key_b
    assert "tcm_drugs" in key_a
    assert "tcm_symptoms" in key_b


@pytest.mark.asyncio
async def test_invalidate_collection_deletes_matching_keys(
    mock_redis: AsyncMock,
) -> None:
    """invalidate_collection only deletes entries for the specified collection."""
    keys_to_delete = [b"tcm:retrieval:tcm_drugs:abc", b"tcm:retrieval:tcm_drugs:def"]

    async def _scan_iter(match: str = "*", count: int = 100):
        for key in keys_to_delete:
            yield key

    mock_redis.scan_iter = _scan_iter
    cache = CacheService(mock_redis)

    deleted = await cache.invalidate_collection("tcm_drugs")
    assert deleted == 2
    assert mock_redis.delete.call_count == 2


@pytest.mark.asyncio
async def test_hybrid_retrieve_returns_cached_on_hit() -> None:
    """hybrid_retrieve returns cached result without calling vector/graph."""
    from app.services.hybrid_retrieval import HybridRetrievalService
    from app.tools.responses import HybridSearchResponse

    cached_data = {
        "query": "补气",
        "results": [],
        "vector_count": 3,
        "graph_count": 2,
        "merged_count": 4,
    }

    mock_cache = AsyncMock()
    mock_cache.get = AsyncMock(return_value=cached_data)

    mock_vector = MagicMock()
    mock_graph = MagicMock()

    svc = HybridRetrievalService(
        vector_service=mock_vector,
        graph_service=mock_graph,
        cache_service=mock_cache,
    )

    result = await svc.hybrid_retrieve("补气", "tcm_drugs")

    assert isinstance(result, HybridSearchResponse)
    assert result.query == "补气"
    assert result.vector_count == 3
    # Vector/graph search should NOT be called on cache hit
    mock_vector.search.assert_not_called()
    mock_graph.find_drugs_by_symptom.assert_not_called()


@pytest.mark.asyncio
async def test_hybrid_retrieve_caches_on_miss() -> None:
    """hybrid_retrieve calls vector+graph on cache miss, then caches result."""
    from app.services.hybrid_retrieval import HybridRetrievalService

    mock_cache = AsyncMock()
    mock_cache.get = AsyncMock(return_value=None)
    mock_cache.set = AsyncMock()

    mock_vector = MagicMock()
    mock_vector.search = MagicMock(return_value=[])

    mock_graph = MagicMock()
    mock_graph.find_drugs_by_symptom = AsyncMock(return_value=[])

    svc = HybridRetrievalService(
        vector_service=mock_vector,
        graph_service=mock_graph,
        cache_service=mock_cache,
    )

    _result = await svc.hybrid_retrieve("清热", "tcm_drugs")

    # Should have called vector and graph
    mock_vector.search.assert_called_once()
    mock_graph.find_drugs_by_symptom.assert_called_once()
    # Should have cached the result
    mock_cache.set.assert_called_once()
    call_args = mock_cache.set.call_args
    assert call_args[0][0] == "清热"
    assert call_args[0][1] == "tcm_drugs"


@pytest.mark.asyncio
async def test_hybrid_retrieve_works_without_cache() -> None:
    """hybrid_retrieve works normally when cache_service is None (graceful degradation)."""
    from app.services.hybrid_retrieval import HybridRetrievalService

    mock_vector = MagicMock()
    mock_vector.search = MagicMock(return_value=[])

    mock_graph = MagicMock()
    mock_graph.find_drugs_by_symptom = AsyncMock(return_value=[])

    svc = HybridRetrievalService(
        vector_service=mock_vector,
        graph_service=mock_graph,
        cache_service=None,
    )

    result = await svc.hybrid_retrieve("头痛", "tcm_drugs")

    # Should work without crashing
    assert result.query == "头痛"
    mock_vector.search.assert_called_once()
    mock_graph.find_drugs_by_symptom.assert_called_once()
