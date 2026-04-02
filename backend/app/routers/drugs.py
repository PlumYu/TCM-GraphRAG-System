# backend/app/routers/drugs.py
import logging
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models.drug import Drug
from app.schemas.drug import DrugOut

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/search", response_model=List[DrugOut])
async def search_drugs(keyword: str, db: AsyncSession = Depends(get_db)):
    """
    中药搜索接口
    支持搜：药品名称、主治功能、主要成分
    """
    logger.info("搜索关键词", extra={"keyword": keyword})

    # 构造查询语句：在 "名字" OR "功能" OR "成分" 里找
    query = (
        select(Drug)
        .where(
            or_(
                Drug.name.like(f"%{keyword}%"),
                Drug.functions.like(f"%{keyword}%"),
                Drug.ingredients.like(f"%{keyword}%"),
            )
        )
        .limit(20)
    )  # 限制只返回前 20 条，防止数据太多卡死

    result = await db.execute(query)
    drugs = result.scalars().all()

    if not drugs:
        return []

    return drugs


@router.get("/{drug_id}", response_model=DrugOut)
async def get_drug_detail(drug_id: int, db: AsyncSession = Depends(get_db)):
    """
    根据 ID 查看某种药的详情
    """
    result = await db.execute(select(Drug).where(Drug.id == drug_id))
    drug = result.scalars().first()
    if drug is None:
        raise HTTPException(status_code=404, detail="找不到该药品")
    return drug
