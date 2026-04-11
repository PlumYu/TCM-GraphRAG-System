from sqlalchemy import Column, Integer, String, Text, ForeignKey, DateTime, Index
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.base import Base

class ChatHistory(Base):
    __tablename__ = "chat_history"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    session_id = Column(String(64), nullable=False, index=True, server_default="default")

    role = Column(String(20), nullable=False)  # "user" 或 "ai"
    content = Column(Text, nullable=False)     # 聊天内容
    image_urls = Column(Text, nullable=True)   # 用户上传图片路径，JSON 数组
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # 关联用户（可选，方便反向查询）
    user = relationship("User", back_populates="chat_histories")

    # ✅ 联合索引：加速特定用户在特定会话下的查询
    __table_args__ = (
        Index('ix_chat_history_user_session', 'user_id', 'session_id'),
    )