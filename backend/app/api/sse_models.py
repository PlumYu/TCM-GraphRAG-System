"""SSE 事件负载的 Pydantic 模型。

为 Swagger UI 文档提供结构化的 SSE 事件模型。
每个模型对应 sse_events.py 中的一个 SSEEventType。

Decision: D-05 (Phase 5 CONTEXT.md)
"""

from typing import Literal

from pydantic import BaseModel, Field


class AgentStartEvent(BaseModel):
    """agent_start SSE 事件的负载。"""

    session_id: str = Field(description="本次会话的唯一标识符")


class ToolCallEvent(BaseModel):
    """tool_call SSE 事件的负载。"""

    name: str = Field(description="被调用的工具函数名称")
    args: dict = Field(description="传递给工具的参数")
    id: str = Field(description="本次工具调用的唯一标识符")


class ToolResultEvent(BaseModel):
    """tool_result SSE 事件的负载。"""

    name: str = Field(description="已完成执行的工具函数名称")
    result: dict = Field(description="工具返回的结果")
    id: str = Field(description="与对应 tool_call 匹配的唯一标识符")


class ContentEvent(BaseModel):
    """content SSE 事件的负载（LLM 流式输出）。"""

    text: str = Field(description="LLM 响应的文本片段")


class ConflictWarningEvent(BaseModel):
    """conflict_warning SSE 事件的负载。

    当 check_drug_conflicts 检测到不兼容药物对时触发。
    严重程度与 tools/responses.py 中的 ConflictInfo 一致。
    """

    severity: Literal["CRITICAL", "WARNING", "INFO"] = Field(
        description="冲突严重程度：CRITICAL（禁忌）、WARNING（慎用）、INFO（注意）"
    )
    pairs: list[str] = Field(description="冲突药物对，例如 ['人参 + 藜芦']")
    reasons: list[str] = Field(description="来自知识图谱的冲突原因")


class DoneEvent(BaseModel):
    """done SSE 事件的负载（终止事件）。"""

    session_id: str = Field(description="已完成的会话标识符")
    max_steps_reached: bool = Field(
        default=False, description="Agent 因达到最大迭代次数而停止时为 True"
    )


class SourcesEvent(BaseModel):
    """sources SSE 事件的负载（来源引用）。

    在 done 事件之前发送，汇总本次 Agent 运行中所有工具返回的来源引用。
    Decision: D-07/D-08/D-09 (STAB-01)
    """

    citations: list[dict] = Field(description="来源引用列表")


class ErrorEvent(BaseModel):
    """error SSE 事件的负载（终止事件）。"""

    message: str = Field(description="描述失败原因的错误信息")
    code: str = Field(
        description="错误码：LLM_FAILED、TOOL_FAILED、DATABASE_ERROR、INTERNAL_ERROR"
    )
