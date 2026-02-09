from sqlalchemy import Column, Integer, String, Text, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.base_class import Base

class ChatHistory(Base):
    __tablename__ = "chat_history"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    role = Column(String(20), nullable=False)  # "user" 或 "ai"
    content = Column(Text, nullable=False)     # 聊天内容
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # 关联用户（可选，方便反向查询）
    user = relationship("User", back_populates="chat_histories")