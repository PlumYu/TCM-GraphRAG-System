"""ChatHistory model for conversation storage."""

from datetime import datetime

from tortoise import Model, fields


class ChatHistory(Model):
    """Chat history model."""

    id = fields.IntField(primary_key=True, autoincrement=True)
    session_id = fields.CharField(
        max_length=64, null=False, db_index=True, default="default"
    )
    role = fields.CharField(max_length=20, null=False)  # "user" or "ai"
    content = fields.TextField(null=False)
    created_at: datetime = fields.DatetimeField(auto_now_add=True)

    # Foreign key to User (automatically creates user_id field)
    user: fields.ForeignKeyRelation["User"] = fields.ForeignKeyField(
        "models.User", related_name="chat_histories", db_index=True
    )

    class Meta:
        table = "chat_history"
        # Composite index for user_id + session_id
        indexes = [("user_id", "session_id")]

    def __repr__(self) -> str:
        return f"<ChatHistory(id={self.id}, user_id={self.user_id}, role={self.role})>"
