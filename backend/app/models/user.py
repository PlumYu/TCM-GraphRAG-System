from sqlalchemy import Integer, String, DateTime, Boolean, Column, JSON
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
from app.db.base import Base

from app.models.mixins import TimestampMixin, SoftDeleteMixin

class User(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "users"

    # 主键 ID
    id: Mapped[int] = mapped_column(primary_key=True, index=True, autoincrement=True)
    
    # 业务字段
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True, comment="用户名")
    email: Mapped[str] = mapped_column(String(100), unique=True, index=True, comment="邮箱")
    hashed_password: Mapped[str] = mapped_column(String(255), comment="加密密码")
    
    # 普通状态字段
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, comment="是否激活")
    is_superuser: Mapped[bool] = mapped_column(Boolean, default=False, comment="是否管理员")

    chat_histories = relationship("ChatHistory", back_populates="user", cascade="all, delete-orphan")
    gender: Mapped[str] = mapped_column(String(10), nullable=False, comment="性别: 男/女")
    # 🌟 新增：用户的中医体质标签列表（存 JSON 数组）
    constitutions = Column(JSON, nullable=True, default=["未知"], comment="中医九种体质标签列表")
    # 🌟 新增：用户当前用药列表（存 JSON 数组）
    current_medications = Column(JSON, nullable=True, default=[], comment="当前用药列表")

    def __repr__(self):
        return f"<User(id={self.id}, username={self.username})>"