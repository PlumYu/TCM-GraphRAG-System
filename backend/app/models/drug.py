"""Drug model for TCM knowledge."""

from tortoise import Model, fields

from app.models.mixins import TimestampMixin


class Drug(Model, TimestampMixin):
    """中药模型."""

    id = fields.IntField(primary_key=True, autoincrement=True)
    name = fields.CharField(
        max_length=255, db_index=True, null=False, description="药品名称"
    )
    ingredients = fields.TextField(null=False, description="主要成分")
    character = fields.TextField(null=True, description="性状")
    specification = fields.CharField(max_length=255, null=True, description="规格")
    functions = fields.TextField(null=False, description="主治功能")
    adverse_reactions = fields.TextField(null=True, description="不良反应")
    precautions = fields.TextField(null=True, description="注意事项")

    class Meta:
        table = "drugs"

    def __repr__(self) -> str:
        return f"<Drug(name={self.name})>"
