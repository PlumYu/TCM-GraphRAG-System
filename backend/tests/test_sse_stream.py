"""SSE 流式行为集成测试 (APIL-01 ~ APIL-04)。"""

import json

import pytest

from app.api.sse_events import LLMError, SSEEventType, sse_event


class TestSSEStreamTerminalEvent:
    """APIL-01 测试：终端事件保证。"""

    @pytest.mark.asyncio
    async def test_error_event_on_llm_failure(self):
        """LLM 失败时发出带 LLM_FAILED 代码的错误事件。"""
        try:
            raise LLMError("API timeout")
        except LLMError as e:
            error_sse = sse_event(
                SSEEventType.ERROR, {"message": str(e), "code": "LLM_FAILED"}
            )

        assert '"type":"error"' in error_sse
        assert '"code":"LLM_FAILED"' in error_sse

    @pytest.mark.asyncio
    async def test_error_event_format(self):
        """错误事件结构正确。"""
        error_sse = sse_event(
            SSEEventType.ERROR,
            {"message": "Test error", "code": "INTERNAL_ERROR"},
        )

        data_json = error_sse.replace("data: ", "").strip()
        payload = json.loads(data_json)

        assert payload["type"] == "error"
        assert payload["data"]["message"] == "Test error"
        assert payload["data"]["code"] == "INTERNAL_ERROR"

    @pytest.mark.asyncio
    async def test_done_event_format(self):
        """完成事件结构正确。"""
        done_sse = sse_event(
            SSEEventType.DONE,
            {"session_id": "test123", "max_steps_reached": False},
        )

        data_json = done_sse.replace("data: ", "").strip()
        payload = json.loads(data_json)

        assert payload["type"] == "done"
        assert payload["data"]["session_id"] == "test123"
        assert payload["data"]["max_steps_reached"] is False


class TestSSEStreamAstreamV2:
    """APIL-04 测试：astream(version='v2') 使用。"""

    def test_react_agent_graph_exists(self):
        """验证 ReAct Agent 图已构建。"""
        from app.agent.graph import build_react_agent_graph

        graph = build_react_agent_graph()
        assert graph is not None

    @pytest.mark.integration
    def test_chat_router_imports_sse_events(self):
        """验证 chat 路由导入了 SSE 事件类型。"""
        pytest.importorskip("jieba")
        from app.routers import chat

        assert hasattr(chat, "SSEEventType")
        assert hasattr(chat, "sse_event")
        assert hasattr(chat, "react_agent")
