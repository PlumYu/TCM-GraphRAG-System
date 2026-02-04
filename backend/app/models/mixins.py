from datetime import datetime
from typing import Optional
from sqlalchemy import DateTime, func
from sqlalchemy.orm import Mapped, mapped_column

# 定义时间戳混入类
class TimestampMixin:
    """
    时间戳混入类
    为模型添加 created_at 和 updated_at 时间戳字段
    """
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        comment="创建时间"
    )
    updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
        comment="更新时间"
    )

# 定义软删除混入类
class SoftDeleteMixin:
    """
    软删除混入类
    为模型添加 is_deleted 字段，实现逻辑删除
    """
    deleted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None,
        comment="删除时间"
    )

    @property
    def is_deleted(self) -> bool:
        """
        判断对象是否已被删除
        """
        return self.deleted_at is not None