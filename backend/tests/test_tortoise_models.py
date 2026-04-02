"""Tests for Tortoise ORM models."""

import pytest


def test_user_model_exists():
    """Verify User model can be imported."""
    from app.models.user import User

    assert User is not None


def test_drug_model_exists():
    """Verify Drug model can be imported."""
    from app.models.drug import Drug

    assert Drug is not None


def test_chat_history_model_exists():
    """Verify ChatHistory model can be imported."""
    from app.models.history import ChatHistory

    assert ChatHistory is not None


@pytest.mark.asyncio
async def test_user_model_fields():
    """Verify User model has expected fields."""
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
    """Verify User.constitutions has default value."""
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
    """Verify ChatHistory has ForeignKeyField to User."""
    from app.models.history import ChatHistory

    # Check foreign key field exists
    fk_fields = ChatHistory._meta.fk_fields
    assert "user" in fk_fields


def test_drug_model_all_fields():
    """Verify Drug model preserves all fields from SQLAlchemy version."""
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
