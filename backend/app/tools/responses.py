"""Pydantic response models for agent tools."""

from typing import Literal

from pydantic import BaseModel, Field


class DrugDetailResponse(BaseModel):
    """Structured response for drug detail queries (TOOL-01)."""

    neo4j_id: int = Field(
        default=-1, description="Source Neo4j node ID for traceability"
    )
    name: str = Field(description="Drug name in Chinese")
    ingredients: list[str] = Field(
        default_factory=list, description="Contained ingredients"
    )
    symptoms: list[str] = Field(default_factory=list, description="Treated symptoms")
    source: Literal["graph"] = "graph"


class DrugSummary(BaseModel):
    """Summary of a drug for list responses."""

    neo4j_id: int = Field(default=-1, description="Source Neo4j node ID")
    name: str = Field(description="Drug name")
    constitution_safe: bool = Field(
        default=True, description="Compatible with user constitution"
    )


class DrugsListResponse(BaseModel):
    """Structured response for symptom-based drug queries (TOOL-02)."""

    symptom: str = Field(description="Query symptom")
    drugs: list[DrugSummary] = Field(
        default_factory=list, description="Recommended drugs"
    )
    source: Literal["graph"] = "graph"


class ConflictInfo(BaseModel):
    """Single conflict pair information."""

    drugs: tuple[str, str] = Field(description="Conflicting drug pair")
    severity: Literal["CRITICAL", "WARNING", "INFO"] = Field(
        description="Conflict severity level"
    )
    reason: str = Field(description="Conflict reason text")


class ConflictCheckResponse(BaseModel):
    """Structured response for conflict checking (TOOL-03)."""

    has_conflicts: bool = Field(default=False, description="Whether conflicts detected")
    conflicts: list[ConflictInfo] = Field(
        default_factory=list, description="Conflict pairs with severity"
    )
    checked_drugs: list[str] = Field(
        default_factory=list, description="Drugs that were checked"
    )
    source: Literal["graph"] = "graph"


class HybridSearchResult(BaseModel):
    """Single result from hybrid retrieval."""

    neo4j_id: int = Field(default=-1, description="Source Neo4j node ID")
    name: str = Field(description="Drug/symptom/ingredient name")
    source: Literal["vector", "graph", "both"] = Field(
        description="Which source contributed"
    )
    vector_score: float | None = Field(
        default=None, description="Vector similarity score"
    )
    graph_score: float | None = Field(default=None, description="Graph query position")
    rrf_score: float = Field(description="Combined RRF score")


class HybridSearchResponse(BaseModel):
    """Structured response for hybrid retrieval (TOOL-05)."""

    query: str = Field(description="Original query text")
    results: list[HybridSearchResult] = Field(
        default_factory=list, description="RRF-ranked results"
    )
    vector_count: int = Field(default=0, description="Number of vector results")
    graph_count: int = Field(default=0, description="Number of graph results")
    merged_count: int = Field(default=0, description="Total merged results")


class ConstitutionProfileResponse(BaseModel):
    """Structured response for user constitution (TOOL-04)."""

    user_id: int = Field(description="User ID")
    constitutions: list[str] = Field(
        default_factory=list, description="TCM constitution types"
    )
    source: Literal["database"] = "database"
