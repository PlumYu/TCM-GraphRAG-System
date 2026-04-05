"""文档模型定义，用于用户上传的知识库文档管理。"""

from typing import TYPE_CHECKING

from tortoise import Model, fields

from app.models.mixins import SoftDeleteMixin, TimestampMixin

if TYPE_CHECKING:
    from app.models.user import User


class Document(Model, TimestampMixin, SoftDeleteMixin):
    """用户上传文档模型，跟踪解析和索引状态。"""

    id = fields.IntField(primary_key=True, autoincrement=True)
    filename = fields.CharField(max_length=255, description="Original filename")
    storage_path = fields.CharField(max_length=500, description="UUID-based disk path")
    file_type = fields.CharField(max_length=10, description="pdf/docx/txt/md")
    file_size = fields.IntField(description="File size in bytes")
    status = fields.CharField(
        max_length=20,
        default="pending",
        description="pending/parsing/chunking/embedding/completed/error",
    )
    chunk_count = fields.IntField(default=0, description="Number of chunks created")
    error_message = fields.TextField(null=True, description="Error details if failed")
    user: fields.ForeignKeyRelation["User"] = fields.ForeignKeyField(
        "models.User", related_name="documents", db_index=True
    )

    class Meta:
        table = "documents"
        ordering = ["-created_at"]

    def __repr__(self) -> str:
        return f"<Document(id={self.id}, filename={self.filename})>"
