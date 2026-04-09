"""TCM GraphRAG 系统的用户模型。"""

from enum import Enum

from tortoise import Model, fields

from app.models.mixins import SoftDeleteMixin, TimestampMixin


class UserRole(str, Enum):
    """用户角色枚举。层级: patient < student < doctor < admin。"""

    PATIENT = "patient"
    STUDENT = "student"
    DOCTOR = "doctor"
    ADMIN = "admin"


ROLE_HIERARCHY: dict[UserRole, int] = {
    UserRole.PATIENT: 0,
    UserRole.STUDENT: 1,
    UserRole.DOCTOR: 2,
    UserRole.ADMIN: 3,
}


class User(Model, TimestampMixin, SoftDeleteMixin):
    """用户模型，用于认证和个人信息管理。"""

    id = fields.IntField(primary_key=True, autoincrement=True)
    username = fields.CharField(
        max_length=50, unique=True, db_index=True, description="用户名"
    )
    email = fields.CharField(
        max_length=100, unique=True, db_index=True, description="邮箱"
    )
    hashed_password = fields.CharField(max_length=255, description="加密密码")
    is_active = fields.BooleanField(default=True, description="是否激活")
    is_superuser = fields.BooleanField(default=False, description="是否管理员")
    gender = fields.CharField(max_length=10, null=False, description="性别: 男/女")
    constitutions = fields.JSONField(
        default=["未知"], null=True, description="中医九种体质标签列表"
    )
    role = fields.CharEnumField(
        UserRole, default=UserRole.PATIENT, max_length=10, description="用户角色"
    )

    # 与聊天历史的反向关系
    chat_histories: fields.ReverseRelation["ChatHistory"]

    class Meta:
        table = "users"

    def __repr__(self) -> str:
        return f"<User(id={self.id}, username={self.username})>"
