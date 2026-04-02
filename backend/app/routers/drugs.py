"""Drug router for searching and retrieving drug information."""

import logging
from typing import List

from fastapi import APIRouter, HTTPException
from tortoise.expressions import Q

from app.models.drug import Drug
from app.schemas.drug import DrugOut

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/search", response_model=List[DrugOut])
async def search_drugs(keyword: str):
    """
    Search drugs by name, function, or ingredients.
    Supports fuzzy matching with OR logic.
    """
    logger.info("搜索关键词", extra={"keyword": keyword})

    # Use Tortoise ORM Q objects for OR queries
    drugs = (
        await Drug.filter(
            Q(name__contains=keyword)
            | Q(functions__contains=keyword)
            | Q(ingredients__contains=keyword)
        )
        .limit(20)
        .all()
    )

    return drugs


@router.get("/{drug_id}", response_model=DrugOut)
async def get_drug_detail(drug_id: int):
    """Get drug details by ID."""
    drug = await Drug.get_or_none(id=drug_id)
    if drug is None:
        raise HTTPException(status_code=404, detail="找不到该药品")
    return drug
