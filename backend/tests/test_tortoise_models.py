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

    # Check field types exist on model class
    assert hasattr(User, "id")
    assert hasattr(User, "username")
    assert hasattr(User, "email")
    assert hasattr(User, "hashed_password")
    assert hasattr(User, "gender")
    assert hasattr(User, "constitutions")
