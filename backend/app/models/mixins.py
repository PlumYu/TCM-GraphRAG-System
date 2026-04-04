"""Tortoise ORM 模型的 Mixin 类。"""

from datetime import datetime
from typing import Optional

from tortoise import fields


class TimestampMixin:
    """时间戳 Mixin，提供 created_at 和 updated_at 字段。"""

    created_at: datetime = fields.DatetimeField(auto_now_add=True, null=False)
    updated_at: datetime = fields.DatetimeField(auto_now=True, null=False)


class SoftDeleteMixin:
    """软删除 Mixin。"""

    deleted_at: Optional[datetime] = fields.DatetimeField(null=True, default=None)

    @property
    def is_deleted(self) -> bool:
        """检查记录是否已被软删除。"""
        return self.deleted_at is not None
