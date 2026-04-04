"""Tests for observability metrics: MetricsAccumulator, token tracking, latency."""

from unittest.mock import AsyncMock, MagicMock

import pytest

from app.agent.state import AgentState, MetricsAccumulator, TokenUsage


class TestMetricsAccumulator:
    """Test MetricsAccumulator TypedDict has explicit typed fields."""

    def test_token_usage_has_explicit_fields(self) -> None:
        """TokenUsage TypedDict has input_tokens and output_tokens."""
        usage: TokenUsage = {"input_tokens": 100, "output_tokens": 50}
        assert usage["input_tokens"] == 100
        assert usage["output_tokens"] == 50

    def test_metrics_accumulator_has_token_usage_and_latency(self) -> None:
        """MetricsAccumulator has token_usage list and latency_ms dict."""
        metrics: MetricsAccumulator = {
            "token_usage": [{"input_tokens": 10, "output_tokens": 5}],
            "latency_ms": {"vector_ms": 12.3, "graph_ms": 5.1},
        }
        assert isinstance(metrics["token_usage"], list)
        assert isinstance(metrics["latency_ms"], dict)
        assert len(metrics["token_usage"]) == 1

    def test_agent_state_accepts_metrics_field(self) -> None:
        """AgentState TypedDict accepts metrics field of type MetricsAccumulator."""
        state: AgentState = {
            "messages": [],
            "question": "test",
            "iterations": 0,
            "max_iterations": 5,
            "tool_call_history": [],
            "conflicts_checked": False,
            "is_chat": False,
            "entities": [],
            "user_id": 1,
            "metrics": {
                "token_usage": [],
                "latency_ms": {},
            },
        }
        assert "metrics" in state
        assert state["metrics"]["token_usage"] == []
        assert state["metrics"]["latency_ms"] == {}


class TestAgentNodeTokenTracking:
    """Test agent_node records token usage from LLM response."""

    @pytest.mark.asyncio
    async def test_agent_node_records_token_usage_with_metadata(
        self, mock_service_registry: dict
    ) -> None:
        """agent_node records token_usage when usage_metadata is present."""
        from app.agent.nodes import agent_node

        # Mock LLM response with usage_metadata
        mock_response = MagicMock()
        mock_response.tool_calls = []
        mock_response.usage_metadata = {
            "input_tokens": 150,
            "output_tokens": 80,
        }

        mock_llm = MagicMock()
        mock_llm.bind_tools.return_value = mock_llm
        mock_llm.ainvoke = AsyncMock(return_value=mock_response)
        mock_service_registry["llm_service"].get_llm.return_value = mock_llm

        state: AgentState = {
            "messages": [{"role": "user", "content": "test"}],
            "question": "test",
            "iterations": 0,
            "max_iterations": 5,
            "tool_call_history": [],
            "conflicts_checked": False,
            "is_chat": False,
            "entities": [],
            "user_id": 1,
            "metrics": {"token_usage": [], "latency_ms": {}},
        }

        result = await agent_node(state)

        assert "metrics" in result
        assert len(result["metrics"]["token_usage"]) == 1
        assert result["metrics"]["token_usage"][0]["input_tokens"] == 150
        assert result["metrics"]["token_usage"][0]["output_tokens"] == 80

    @pytest.mark.asyncio
    async def test_agent_node_sets_zero_when_no_usage_metadata(
        self, mock_service_registry: dict
    ) -> None:
        """agent_node sets token_usage to zeros when usage_metadata is None."""
        from app.agent.nodes import agent_node

        mock_response = MagicMock()
        mock_response.tool_calls = []
        mock_response.usage_metadata = None

        mock_llm = MagicMock()
        mock_llm.bind_tools.return_value = mock_llm
        mock_llm.ainvoke = AsyncMock(return_value=mock_response)
        mock_service_registry["llm_service"].get_llm.return_value = mock_llm

        state: AgentState = {
            "messages": [{"role": "user", "content": "test"}],
            "question": "test",
            "iterations": 0,
            "max_iterations": 5,
            "tool_call_history": [],
            "conflicts_checked": False,
            "is_chat": False,
            "entities": [],
            "user_id": 1,
            "metrics": {"token_usage": [], "latency_ms": {}},
        }

        result = await agent_node(state)

        assert "metrics" in result
        assert len(result["metrics"]["token_usage"]) == 1
        assert result["metrics"]["token_usage"][0]["input_tokens"] == 0
        assert result["metrics"]["token_usage"][0]["output_tokens"] == 0

    @pytest.mark.asyncio
    async def test_agent_node_accumulates_token_usage_across_calls(
        self, mock_service_registry: dict
    ) -> None:
        """agent_node accumulates token_usage across multiple calls."""
        from app.agent.nodes import agent_node

        mock_response = MagicMock()
        mock_response.tool_calls = []
        mock_response.usage_metadata = {
            "input_tokens": 200,
            "output_tokens": 100,
        }

        mock_llm = MagicMock()
        mock_llm.bind_tools.return_value = mock_llm
        mock_llm.ainvoke = AsyncMock(return_value=mock_response)
        mock_service_registry["llm_service"].get_llm.return_value = mock_llm

        # First call with empty metrics
        state: AgentState = {
            "messages": [{"role": "user", "content": "test"}],
            "question": "test",
            "iterations": 0,
            "max_iterations": 5,
            "tool_call_history": [],
            "conflicts_checked": False,
            "is_chat": False,
            "entities": [],
            "user_id": 1,
            "metrics": {"token_usage": [], "latency_ms": {}},
        }

        result1 = await agent_node(state)
        assert len(result1["metrics"]["token_usage"]) == 1

        # Second call with previous metrics in state
        state["metrics"] = result1["metrics"]
        state["iterations"] = result1["iterations"]

        result2 = await agent_node(state)
        assert len(result2["metrics"]["token_usage"]) == 2
        assert result2["metrics"]["token_usage"][0]["input_tokens"] == 200
        assert result2["metrics"]["token_usage"][1]["input_tokens"] == 200
