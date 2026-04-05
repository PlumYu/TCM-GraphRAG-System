"""管理后台 Schema：中药 CRUD 请求/响应模型（KNOW-04）。"""

from pydantic import BaseModel, ConfigDict, Field


class DrugCreateRequest(BaseModel):
    """创建中药条目的请求模型。"""

    name: str = Field(min_length=1, max_length=255)
    ingredients: str = Field(min_length=1)
    functions: str = Field(min_length=1)
    character: str | None = None
    specification: str | None = None
    adverse_reactions: str | None = None
    precautions: str | None = None
    symptoms: list[str] = Field(default_factory=list)
    ingredient_names: list[str] = Field(default_factory=list)


class DrugUpdateRequest(BaseModel):
    """更新中药条目的请求模型。

    所有字段可选 -- 仅非 None 字段会被更新。
    """

    name: str | None = Field(default=None, min_length=1, max_length=255)
    ingredients: str | None = None
    functions: str | None = None
    character: str | None = None
    specification: str | None = None
    adverse_reactions: str | None = None
    precautions: str | None = None
    symptoms: list[str] | None = None
    ingredient_names: list[str] | None = None


class DrugAdminOut(BaseModel):
    """管理后台中药操作的响应模型（含同步状态）。"""

    id: int
    name: str
    ingredients: str | None = None
    functions: str | None = None
    specification: str | None = None
    character: str | None = None
    adverse_reactions: str | None = None
    precautions: str | None = None
    sync_status: str = "synced"

    model_config = ConfigDict(from_attributes=True)
