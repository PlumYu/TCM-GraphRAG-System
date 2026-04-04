"""对话历史模型，用于会话存储。"""

from datetime import datetime

from tortoise import Model, fields


class ChatHistory(Model):
    """对话历史模型。"""

    id = fields.IntField(primary_key=True, autoincrement=True)
    session_id = fields.CharField(
        max_length=64, null=False, db_index=True, default="default"
    )
    session_title = fields.CharField(
        max_length=100, null=True, default=None
    )  # 可选的会话标题（仅在首条消息时设置）
    role = fields.CharField(max_length=20, null=False)  # "user" or "ai"
    content = fields.TextField(null=False)
    created_at: datetime = fields.DatetimeField(auto_now_add=True)

    # 外键关联 User（自动创建 user_id 字段）
    user: fields.ForeignKeyRelation["User"] = fields.ForeignKeyField(
        "models.User", related_name="chat_histories", db_index=True
    )

    class Meta:
        table = "chat_history"
        # user_id + session_id 联合索引
        indexes = [("user_id", "session_id")]

    def __repr__(self) -> str:
        return f"<ChatHistory(id={self.id}, user_id={self.user_id}, role={self.role})>"
