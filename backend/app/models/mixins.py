"""Mixin classes for Tortoise ORM models."""

from datetime import datetime
from typing import Optional

from tortoise import fields


class TimestampMixin:
    """Mixin for created_at and updated_at timestamps."""

    created_at: datetime = fields.DatetimeField(auto_now_add=True, null=False)
    updated_at: datetime = fields.DatetimeField(auto_now=True, null=False)


class SoftDeleteMixin:
    """Mixin for soft delete functionality."""

    deleted_at: Optional[datetime] = fields.DatetimeField(null=True, default=None)

    @property
    def is_deleted(self) -> bool:
        """Check if the record has been soft deleted."""
        return self.deleted_at is not None
