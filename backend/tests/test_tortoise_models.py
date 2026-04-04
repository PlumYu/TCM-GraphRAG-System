"""Tortoise ORM 模型测试。"""

import pytest


def test_user_model_exists():
    """验证 User 模型可正常导入。"""
    from app.models.user import User

    assert User is not None


def test_drug_model_exists():
    """验证 Drug 模型可正常导入。"""
    from app.models.drug import Drug

    assert Drug is not None


def test_chat_history_model_exists():
    """验证 ChatHistory 模型可正常导入。"""
    from app.models.history import ChatHistory

    assert ChatHistory is not None


@pytest.mark.asyncio
async def test_user_model_fields():
    """验证 User 模型包含预期字段。"""
    from app.models.user import User

    # Check field names in model meta
    field_names = User._meta.db_fields
    assert "id" in field_names
    assert "username" in field_names
    assert "email" in field_names
    assert "hashed_password" in field_names
    assert "gender" in field_names
    assert "constitutions" in field_names


def test_user_constitutions_default():
    """验证 User.constitutions 具有默认值。"""
    from app.models.user import User

    # Get the field definition
    constitutions_field = User._meta.fields_map.get("constitutions")
    assert constitutions_field is not None
    # Check that default is callable or a list
    default = constitutions_field.default
    if callable(default):
        default = default()
    assert default == ["未知"]


def test_chat_history_foreign_key():
    """验证 ChatHistory 具有指向 User 的外键字段。"""
    from app.models.history import ChatHistory

    # Check foreign key field exists
    fk_fields = ChatHistory._meta.fk_fields
    assert "user" in fk_fields


def test_drug_model_all_fields():
    """验证 Drug 模型保留了 SQLAlchemy 版本的所有字段。"""
    from app.models.drug import Drug

    field_names = Drug._meta.db_fields
    expected_fields = [
        "id",
        "name",
        "ingredients",
        "character",
        "specification",
        "functions",
        "adverse_reactions",
        "precautions",
        "created_at",
        "updated_at",
    ]
    for field in expected_fields:
        assert field in field_names, f"Missing field: {field}"
