"""Admin schemas for drug CRUD operations (KNOW-04)."""

from pydantic import BaseModel, ConfigDict, Field


class DrugCreateRequest(BaseModel):
    """Request model for creating a new drug entry."""

    name: str = Field(min_length=1, max_length=255)
    ingredients: str = Field(min_length=1)
    functions: str = Field(min_length=1)
    character: str | None = None
    specification: str | None = None
    adverse_reactions: str | None = None
    precautions: str | None = None
    symptoms: list[str] = Field(default_factory=list)
    ingredient_names: list[str] = Field(default_factory=list)


class DrugUpdateRequest(BaseModel):
    """Request model for updating an existing drug entry.

    All fields optional -- only non-None fields are applied.
    """

    name: str | None = Field(default=None, min_length=1, max_length=255)
    ingredients: str | None = None
    functions: str | None = None
    character: str | None = None
    specification: str | None = None
    adverse_reactions: str | None = None
    precautions: str | None = None
    symptoms: list[str] | None = None
    ingredient_names: list[str] | None = None


class DrugAdminOut(BaseModel):
    """Response model for admin drug operations with sync status."""

    id: int
    name: str
    ingredients: str | None = None
    functions: str | None = None
    specification: str | None = None
    character: str | None = None
    adverse_reactions: str | None = None
    precautions: str | None = None
    sync_status: str = "synced"

    model_config = ConfigDict(from_attributes=True)
