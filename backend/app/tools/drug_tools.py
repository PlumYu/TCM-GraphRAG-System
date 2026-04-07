"""Drug-related tools for TCM agent (TOOL-01, TOOL-02, TOOL-03)."""

import logging
from typing import Literal

from langchain_core.tools import tool

from app.tools.registry import get_service
from app.tools.responses import (
    ConflictCheckResponse,
    ConflictInfo,
    DrugDetailResponse,
    DrugsListResponse,
    DrugSummary,
    SourceCitation,
)

logger = logging.getLogger(__name__)


@tool
async def search_drug_by_name(drug_name: str) -> DrugDetailResponse:
    """Search for a TCM drug by its Chinese name. Returns structured details including ingredients and symptoms.

    Args:
        drug_name: The Chinese name of the drug to search (e.g., "人参", "黄芪")

    Returns:
        DrugDetailResponse with drug details, or empty model with neo4j_id=-1 if not found.
        Per D-03, never returns None.
    """
    graph_service = get_service("graph_service")
    result = await graph_service.get_drug_details(drug_name)
    if not result:
        # D-03: Return empty model, not None
        logger.warning("Drug not found", extra={"drug_name": drug_name})
        return DrugDetailResponse(
            neo4j_id=-1, name=drug_name, ingredients=[], symptoms=[]
        )

    # Use real neo4j_id from graph_service
    return DrugDetailResponse(
        neo4j_id=result["neo4j_id"],
        name=result["drug"],
        ingredients=result["ingredients"],
        symptoms=result["symptoms"],
        citations=[
            SourceCitation(
                source_type="graph",
                source_name="知识图谱",
                entry_name=result["drug"],
                neo4j_id=result["neo4j_id"],
            )
        ],
    )


@tool
async def search_drugs_by_symptom(
    symptom: str,
    user_constitutions: list[str] | None = None,
) -> DrugsListResponse:
    """Search for TCM drugs that treat a symptom, filtered by constitution.

    Args:
        symptom: The symptom to search (e.g., "脾虚", "气虚")
        user_constitutions: Optional user TCM constitution types
            (e.g., ["气虚质", "阳虚质"])

    Returns:
        DrugsListResponse with list of recommended drugs.
        Constitution filtering via CONTRAINDICATED_FOR (D-11).
    """
    graph_service = get_service("graph_service")
    drug_results = await graph_service.find_drugs_by_symptom(symptom)

    # D-11: Real constitution filtering via CONTRAINDICATED_FOR
    contraindicated: set[str] = set()
    if user_constitutions:
        for constitution in user_constitutions:
            contraindicated |= (
                await graph_service.get_contraindicated_drugs_for_constitution(
                    constitution
                )
            )

    drugs = []
    citations = []
    for item in drug_results:
        drugs.append(
            DrugSummary(
                neo4j_id=item["neo4j_id"],
                name=item["drug_name"],
                constitution_safe=(item["drug_name"] not in contraindicated),
            )
        )
        citations.append(
            SourceCitation(
                source_type="graph",
                source_name="知识图谱",
                entry_name=item["drug_name"],
                neo4j_id=item["neo4j_id"],
            )
        )

    logger.info(
        "Symptom search completed",
        extra={
            "symptom": symptom,
            "count": len(drugs),
            "contraindicated_count": len(contraindicated),
        },
    )
    return DrugsListResponse(symptom=symptom, drugs=drugs, citations=citations)


@tool
async def check_drug_conflicts(drug_names: list[str]) -> ConflictCheckResponse:
    """Check for TCM compatibility conflicts (十八反/十九畏) among a list of drugs.

    Args:
        drug_names: List of drug names to check for conflicts (e.g., ["人参", "藜芦"])

    Returns:
        ConflictCheckResponse with has_conflicts flag and list of conflict pairs.
        Severity levels: CRITICAL (禁忌), WARNING (慎用), INFO (注意).
    """
    graph_service = get_service("graph_service")
    # Join names for text-based conflict detection
    text = " ".join(drug_names)
    conflicts_raw = await graph_service.detect_conflicts_in_text(text)

    conflicts = []
    citations = []
    for c in conflicts_raw:
        # Map conflict type to severity (based on existing Neo4j data)
        severity: Literal["CRITICAL", "WARNING", "INFO"] = "CRITICAL"
        if c.get("type") == "慎用":
            severity = "WARNING"
        elif c.get("type") == "注意":
            severity = "INFO"

        conflicts.append(
            ConflictInfo(
                drugs=c["drugs"],
                severity=severity,
                reason=c.get("reason", ""),
            )
        )
        citations.append(
            SourceCitation(
                source_type="graph",
                source_name="知识图谱",
                entry_name=f"{c['drugs'][0]} - {c['drugs'][1]}",
            )
        )

    has_conflicts = len(conflicts) > 0
    logger.info(
        "Conflict check completed",
        extra={
            "drugs": drug_names,
            "has_conflicts": has_conflicts,
            "count": len(conflicts),
        },
    )

    return ConflictCheckResponse(
        has_conflicts=has_conflicts,
        conflicts=conflicts,
        checked_drugs=drug_names,
        citations=citations,
    )
