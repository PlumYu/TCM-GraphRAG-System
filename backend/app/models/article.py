from datetime import datetime
from typing import Optional
from sqlalchemy import String, Text, Integer, DateTime, ForeignKey, JSON, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import TimestampMixin, SoftDeleteMixin


class Article(Base, TimestampMixin, SoftDeleteMixin):
    """文章/论坛帖子模型"""
    __tablename__ = "articles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False, comment="文章标题")
    summary: Mapped[Optional[str]] = mapped_column(String(500), nullable=True, comment="文章摘要")
    content: Mapped[str] = mapped_column(Text, nullable=False, comment="富文本内容(HTML)")
    cover_image: Mapped[Optional[str]] = mapped_column(String(500), nullable=True, comment="封面图URL")
    author_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False, comment="作者ID")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="draft", comment="状态: draft/published")
    published_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True, comment="发布时间")
    view_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, comment="浏览量")
    tags = mapped_column(JSON, nullable=True, default=list, comment="文章标签，如['气虚','养肝','食疗']")

    author = relationship("User", lazy="selectin")
