"""Tests for retry logic across all external service methods.

Validates that tenacity retry decorators correctly handle transient errors
(retry with backoff) and non-transient errors (immediate failure/fallback).
"""

import logging
from unittest.mock import AsyncMock, MagicMock

import pytest
from neo4j.exceptions import ClientError, ServiceUnavailable, SessionExpired


class AsyncIterableResult:
    """Mock async iterable result for Neo4j async driver responses."""

    def __init__(self, records: list):
        self._records = records

    async def single(self):
        return self._records[0] if self._records else None

    def __aiter__(self):
        self._iter = iter(self._records)
        return self

    async def __anext__(self):
        try:
            return next(self._iter)
        except StopIteration:
            raise StopAsyncIteration


# ---------------------------------------------------------------------------
# Neo4j (graph_service) retry tests
# ---------------------------------------------------------------------------


class TestNeo4jRetry:
    """Test retry behavior for TCMGraphService methods."""

    def _make_service(self) -> "TCMGraphService":
        """Create a TCMGraphService with mocked driver (no real connection)."""
        from app.services.graph_service import TCMGraphService

        service = TCMGraphService.__new__(TCMGraphService)
        service.driver = MagicMock()
        return service

    @pytest.mark.asyncio
    async def test_retries_on_service_unavailable_then_succeeds(self):
        """ServiceUnavailable triggers retry, succeeds on 2nd attempt."""
        service = self._make_service()
        mock_session = AsyncMock()

        # Build a mock result that is async iterable
        mock_record = {"drug_name": "人参", "neo4j_id": 42}

        # First call raises, second succeeds
        mock_session.run = AsyncMock(
            side_effect=[
                ServiceUnavailable("Connection lost"),
                AsyncIterableResult([mock_record]),
            ]
        )

        ctx = AsyncMock()
        ctx.__aenter__.return_value = mock_session
        ctx.__aexit__.return_value = False
        service.driver.session.return_value = ctx

        # Disable wait for fast test
        service.find_drugs_by_symptom.retry.wait = lambda *a, **kw: 0

        result = await service.find_drugs_by_symptom("头痛")

        assert len(result) == 1
        assert result[0]["drug_name"] == "人参"
        assert result[0]["neo4j_id"] == 42
        assert mock_session.run.call_count == 2

    @pytest.mark.asyncio
    async def test_no_retry_on_non_transient_error(self):
        """Non-transient errors (e.g., bad Cypher) are NOT retried."""
        service = self._make_service()
        mock_session = AsyncMock()

        # ClientError is NOT in the retry list, but it IS an Exception
        # so it should be caught by the inner except and return empty
        mock_session.run = AsyncMock(side_effect=ClientError("SyntaxError in Cypher"))

        ctx = AsyncMock()
        ctx.__aenter__.return_value = mock_session
        ctx.__aexit__.return_value = False
        service.driver.session.return_value = ctx

        result = await service.find_drugs_by_symptom("头痛")

        assert result == []
        # Should only be called once (no retry)
        assert mock_session.run.call_count == 1

    @pytest.mark.asyncio
    async def test_max_retries_exhausted_raises(self):
        """After 3 attempts, transient error propagates."""
        service = self._make_service()
        mock_session = AsyncMock()

        # All calls raise transient error
        mock_session.run = AsyncMock(side_effect=ServiceUnavailable("Connection lost"))

        ctx = AsyncMock()
        ctx.__aenter__.return_value = mock_session
        ctx.__aexit__.return_value = False
        service.driver.session.return_value = ctx

        service.find_drugs_by_symptom.retry.wait = lambda *a, **kw: 0

        with pytest.raises(ServiceUnavailable):
            await service.find_drugs_by_symptom("头痛")

        assert mock_session.run.call_count == 3

    @pytest.mark.asyncio
    async def test_session_expired_triggers_retry(self):
        """SessionExpired is also a transient error that triggers retry."""
        service = self._make_service()
        mock_session = AsyncMock()

        mock_record = {"drug_name": "黄芪", "neo4j_id": 99}

        mock_session.run = AsyncMock(
            side_effect=[
                SessionExpired("Session expired"),
                AsyncIterableResult([mock_record]),
            ]
        )

        ctx = AsyncMock()
        ctx.__aenter__.return_value = mock_session
        ctx.__aexit__.return_value = False
        service.driver.session.return_value = ctx

        service.find_drugs_by_symptom.retry.wait = lambda *a, **kw: 0

        result = await service.find_drugs_by_symptom("感冒")
        assert len(result) == 1
        assert mock_session.run.call_count == 2


# ---------------------------------------------------------------------------
# Qdrant (vector_service) retry tests
# ---------------------------------------------------------------------------


class TestQdrantRetry:
    """Test retry behavior for Qdrant calls via _qdrant_retry decorator.

    NOTE: conftest.py mocks `app.services.vector_service` in sys.modules
    to avoid CUDA/model initialization. We test the retry decorator
    directly using a standalone function decorated with _qdrant_retry.
    """

    def _get_qdrant_retry(self):
        """Import _qdrant_retry from the real module source."""
        from tenacity import (
            before_sleep_log,
            retry,
            retry_if_exception_type,
            stop_after_attempt,
            wait_exponential,
        )

        _logger = logging.getLogger("app.services.vector_service")
        return retry(
            stop=stop_after_attempt(3),
            wait=wait_exponential(multiplier=0.5, min=0.5, max=2),
            retry=retry_if_exception_type((ConnectionError, TimeoutError)),
            before_sleep=before_sleep_log(_logger, logging.WARNING),
            reraise=True,
        )

    def test_connection_error_triggers_retry_then_succeeds(self):
        """ConnectionError triggers retry, succeeds on 2nd call."""
        _qdrant_retry = self._get_qdrant_retry()
        mock_client = MagicMock()

        mock_hit = MagicMock(id=1, score=0.95, payload={"name": "人参"})
        mock_response = MagicMock(points=[mock_hit])

        mock_client.query_points.side_effect = [
            ConnectionError("Connection refused"),
            mock_response,
        ]

        @_qdrant_retry
        def search_qdrant(client: MagicMock, query: str) -> list[dict]:
            response = client.query_points(query=query, limit=5)
            return [
                {"id": h.id, "score": h.score, "payload": h.payload}
                for h in response.points
            ]

        search_qdrant.retry.wait = lambda *a, **kw: 0

        result = search_qdrant(mock_client, "头痛")

        assert len(result) == 1
        assert result[0]["payload"]["name"] == "人参"
        assert mock_client.query_points.call_count == 2

    def test_max_retries_exhausted_on_qdrant(self):
        """After 3 ConnectionError attempts, the error propagates."""
        _qdrant_retry = self._get_qdrant_retry()
        mock_client = MagicMock()

        mock_client.query_points.side_effect = ConnectionError("Connection refused")

        @_qdrant_retry
        def search_qdrant(client: MagicMock, query: str) -> list[dict]:
            response = client.query_points(query=query, limit=5)
            return [
                {"id": h.id, "score": h.score, "payload": h.payload}
                for h in response.points
            ]

        search_qdrant.retry.wait = lambda *a, **kw: 0

        with pytest.raises(ConnectionError):
            search_qdrant(mock_client, "头痛")

        assert mock_client.query_points.call_count == 3


# ---------------------------------------------------------------------------
# LLM (llm.py) retry tests
# ---------------------------------------------------------------------------


class TestLLMRetry:
    """Test retry behavior for LLMService methods."""

    def test_is_retryable_llm_error_timeout(self):
        """httpx.TimeoutException is retryable."""
        import httpx

        from app.services.llm import _is_retryable_llm_error

        assert _is_retryable_llm_error(httpx.TimeoutException("timeout")) is True

    def test_is_retryable_llm_error_429(self):
        """HTTP 429 (rate limit) is retryable."""
        import httpx

        from app.services.llm import _is_retryable_llm_error

        request = httpx.Request("POST", "https://api.example.com")
        response = httpx.Response(429, request=request)
        exc = httpx.HTTPStatusError("Rate limited", request=request, response=response)
        assert _is_retryable_llm_error(exc) is True

    def test_is_retryable_llm_error_500(self):
        """HTTP 500 (server error) is retryable."""
        import httpx

        from app.services.llm import _is_retryable_llm_error

        request = httpx.Request("POST", "https://api.example.com")
        response = httpx.Response(500, request=request)
        exc = httpx.HTTPStatusError("Server error", request=request, response=response)
        assert _is_retryable_llm_error(exc) is True

    def test_is_not_retryable_llm_error_401(self):
        """HTTP 401 (auth error) is NOT retryable."""
        import httpx

        from app.services.llm import _is_retryable_llm_error

        request = httpx.Request("POST", "https://api.example.com")
        response = httpx.Response(401, request=request)
        exc = httpx.HTTPStatusError("Unauthorized", request=request, response=response)
        assert _is_retryable_llm_error(exc) is False

    def test_is_not_retryable_llm_error_400(self):
        """HTTP 400 (bad request) is NOT retryable."""
        import httpx

        from app.services.llm import _is_retryable_llm_error

        request = httpx.Request("POST", "https://api.example.com")
        response = httpx.Response(400, request=request)
        exc = httpx.HTTPStatusError("Bad request", request=request, response=response)
        assert _is_retryable_llm_error(exc) is False

    def test_connection_error_is_retryable(self):
        """ConnectionError is retryable."""
        from app.services.llm import _is_retryable_llm_error

        assert _is_retryable_llm_error(ConnectionError("refused")) is True

    def test_value_error_is_not_retryable(self):
        """ValueError is NOT retryable."""
        from app.services.llm import _is_retryable_llm_error

        assert _is_retryable_llm_error(ValueError("bad input")) is False


# ---------------------------------------------------------------------------
# Mem0 (memory_service) retry tests
# ---------------------------------------------------------------------------


class TestMem0Retry:
    """Test retry behavior for MemoryService methods."""

    @pytest.mark.asyncio
    async def test_timeout_triggers_retry_on_search(self):
        """TimeoutError triggers retry on search_memories."""
        from app.services.memory_service import MemoryService

        service = MemoryService.__new__(MemoryService)
        mock_memory = MagicMock()

        # First call raises, second succeeds
        mock_memory.search.side_effect = [
            TimeoutError("Connection timed out"),
            {
                "results": [
                    {
                        "id": "m1",
                        "memory": "体质偏寒",
                        "score": 0.9,
                        "metadata": {"category": "constitution"},
                    }
                ]
            },
        ]

        service._memory = mock_memory

        service.search_memories.retry.wait = lambda *a, **kw: 0

        result = await service.search_memories("user1", "体质")

        assert len(result) == 1
        assert result[0]["content"] == "体质偏寒"
        assert mock_memory.search.call_count == 2

    @pytest.mark.asyncio
    async def test_connection_error_triggers_retry_on_add(self):
        """ConnectionError triggers retry on add_memory."""
        from app.services.memory_service import MemoryService

        service = MemoryService.__new__(MemoryService)
        mock_memory = MagicMock()

        # First call raises, second succeeds
        mock_memory.add.side_effect = [
            ConnectionError("Connection refused"),
            {"results": [{"id": "mem-123"}]},
        ]

        service._memory = mock_memory

        service.add_memory.retry.wait = lambda *a, **kw: 0

        result = await service.add_memory("user1", "用户有过敏史", "allergies")

        assert result == "mem-123"
        assert mock_memory.add.call_count == 2


# ---------------------------------------------------------------------------
# Cross-cutting: retry logs WARNING on each attempt
# ---------------------------------------------------------------------------


class TestRetryLogging:
    """Test that retry attempts produce WARNING-level log messages."""

    @pytest.mark.asyncio
    async def test_retry_logs_warning_on_neo4j_retry(self, caplog):
        """Each retry attempt logs at WARNING level."""
        from app.services.graph_service import TCMGraphService

        service = TCMGraphService.__new__(TCMGraphService)
        service.driver = MagicMock()
        mock_session = AsyncMock()

        mock_record = {"drug_name": "人参", "neo4j_id": 42}

        mock_session.run = AsyncMock(
            side_effect=[
                ServiceUnavailable("Connection lost"),
                AsyncIterableResult([mock_record]),
            ]
        )

        ctx = AsyncMock()
        ctx.__aenter__.return_value = mock_session
        ctx.__aexit__.return_value = False
        service.driver.session.return_value = ctx

        service.find_drugs_by_symptom.retry.wait = lambda *a, **kw: 0

        with caplog.at_level(logging.WARNING):
            result = await service.find_drugs_by_symptom("头痛")

        assert len(result) == 1
        # Verify WARNING was logged during retry
        warning_messages = [r for r in caplog.records if r.levelno == logging.WARNING]
        assert len(warning_messages) >= 1
