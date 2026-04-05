"""文档相关的请求/响应 Pydantic 模型。"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class DocumentUploadResponse(BaseModel):
    """文档上传响应。"""

    id: int
    filename: str
    status: str
    message: str


class DocumentOut(BaseModel):
    """文档详情输出模型。"""

    id: int
    filename: str
    file_type: str
    file_size: int
    status: str
    chunk_count: int
    error_message: str | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DocumentListResponse(BaseModel):
    """文档列表响应（分页）。"""

    documents: list[DocumentOut]
    total: int
    page: int
    page_size: int


class DocumentProgressEvent(BaseModel):
    """文档处理进度事件（通过 Redis PubSub 推送）。"""

    stage: str
    progress: int
    message: str = ""
