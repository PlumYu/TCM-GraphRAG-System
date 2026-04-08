# backend/app/routers/drugs.py
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_, func
from typing import List, Optional

from app.db.session import get_db
from app.models.drug import Drug
from app.schemas.drug import DrugOut
from app.deps import get_current_user
from app.models.user import User

router = APIRouter()


@router.get("/drugs", response_model=dict)
async def list_drugs(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    keyword: str = "",
    pregnancy_safe: Optional[bool] = None,
    children_safe: Optional[bool] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    中成药分页列表 + 关键词搜索 + 特殊人群筛选
    """
    query = select(Drug)
    count_q = select(func.count(Drug.id))

    if keyword:
        filter_cond = or_(
            Drug.name.like(f"%{keyword}%"),
            Drug.functions.like(f"%{keyword}%"),
            Drug.ingredients.like(f"%{keyword}%")
        )
        query = query.where(filter_cond)
        count_q = count_q.where(filter_cond)

    if pregnancy_safe is True:
        query = query.where(Drug.pregnancy_warning == False)
        count_q = count_q.where(Drug.pregnancy_warning == False)

    if children_safe is True:
        query = query.where(Drug.children_warning == False)
        count_q = count_q.where(Drug.children_warning == False)

    total = (await db.execute(count_q)).scalar()
    result = await db.execute(
        query.order_by(Drug.id).offset((page - 1) * page_size).limit(page_size)
    )
    drugs = result.scalars().all()

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "data": [DrugOut.model_validate(d) for d in drugs]
    }


@router.get("/search", response_model=List[DrugOut])
async def search_drugs(
    keyword: str, 
    db: AsyncSession = Depends(get_db)
):
    """
    🔍 中药搜索接口
    支持搜：药品名称、主治功能、主要成分
    """
    print(f"正在搜索关键词: {keyword}")
    
    # 构造查询语句：在 "名字" OR "功能" OR "成分" 里找
    query = select(Drug).where(
        or_(
            Drug.name.like(f"%{keyword}%"),
            Drug.functions.like(f"%{keyword}%"),
            Drug.ingredients.like(f"%{keyword}%")
        )
    ).limit(20) # 限制只返回前 20 条，防止数据太多卡死

    result = await db.execute(query)
    drugs = result.scalars().all()
    
    if not drugs:
        return []
        
    return drugs

@router.get("/drugs/{drug_id}", response_model=DrugOut)
async def get_drug_detail(
    drug_id: int, 
    db: AsyncSession = Depends(get_db)
):
    """
    根据 ID 查看某种药的详情
    """
    result = await db.execute(select(Drug).where(Drug.id == drug_id))
    drug = result.scalars().first()
    if drug is None:
        raise HTTPException(status_code=404, detail="找不到该药品")
    return drug