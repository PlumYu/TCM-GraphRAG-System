# backend/app/routers/comparison.py
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List

from app.db.session import get_db
from app.models.drug import Drug
from app.deps import get_current_user
from app.models.user import User

router = APIRouter()


class CompareRequest(BaseModel):
    drug_ids: List[int]


def _parse_ingredients(text: str) -> set:
    """从成分文本中拆分出单个成分集合"""
    if not text:
        return set()
    separators = ["、", "，", ",", "；", ";", " "]
    items = [text]
    for sep in separators:
        new_items = []
        for item in items:
            new_items.extend(item.split(sep))
        items = new_items
    return {i.strip() for i in items if i.strip()}


def _safety_score(drug: Drug) -> int:
    """计算安全评分（0-100），无警告为100，每个警告扣25"""
    warnings = sum([
        drug.pregnancy_warning or False,
        drug.children_warning or False,
        drug.elderly_warning or False,
        drug.lactation_warning or False,
    ])
    return max(0, 100 - warnings * 25)


def _indication_breadth(text: str) -> int:
    """估算适应症广度：从功能主治文本中拆分症状/适应症数量"""
    if not text:
        return 0
    separators = ["、", "，", ",", "；", ";", "。"]
    items = [text]
    for sep in separators:
        new_items = []
        for item in items:
            new_items.extend(item.split(sep))
        items = new_items
    return len([i for i in items if i.strip()])


@router.post("/drugs/compare")
async def compare_drugs(
    payload: CompareRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    方剂对比接口：接收 2-3 个药品 ID，返回雷达图数据和对比表格数据
    """
    drug_ids = payload.drug_ids
    if len(drug_ids) < 2 or len(drug_ids) > 3:
        raise HTTPException(status_code=400, detail="请选择 2-3 种药品进行对比")

    result = await db.execute(select(Drug).where(Drug.id.in_(drug_ids)))
    drugs = result.scalars().all()

    if len(drugs) < 2:
        raise HTTPException(status_code=404, detail="部分药品未找到")

    # 解析每种药品的成分集合
    drug_ingredients = {}
    for d in drugs:
        drug_ingredients[d.id] = _parse_ingredients(d.ingredients)

    # 计算两两 Jaccard 相似度
    similarity_matrix = {}
    drug_list = list(drugs)
    for i in range(len(drug_list)):
        for j in range(i + 1, len(drug_list)):
            d1, d2 = drug_list[i], drug_list[j]
            s1, s2 = drug_ingredients[d1.id], drug_ingredients[d2.id]
            union = s1 | s2
            intersection = s1 & s2
            jaccard = round(len(intersection) / len(union) * 100, 1) if union else 0
            key = f"{d1.id}-{d2.id}"
            similarity_matrix[key] = {
                "jaccard": jaccard,
                "shared_ingredients": sorted(list(intersection)),
                "shared_count": len(intersection)
            }

    # 构建雷达图维度数据
    radar_indicators = [
        {"name": "成分数量", "max": 30},
        {"name": "适应症广度", "max": 20},
        {"name": "安全评分", "max": 100},
    ]

    radar_data = []
    table_data = []
    for d in drugs:
        ingredients = drug_ingredients[d.id]
        ingredient_count = len(ingredients)
        indication = _indication_breadth(d.functions)
        safety = _safety_score(d)

        radar_data.append({
            "name": d.name,
            "value": [ingredient_count, indication, safety]
        })

        table_data.append({
            "id": d.id,
            "name": d.name,
            "ingredients": d.ingredients or "",
            "functions": d.functions or "",
            "ingredient_count": ingredient_count,
            "indication_breadth": indication,
            "safety_score": safety,
            "pregnancy_warning": d.pregnancy_warning or False,
            "children_warning": d.children_warning or False,
            "elderly_warning": d.elderly_warning or False,
            "lactation_warning": d.lactation_warning or False,
        })

    return {
        "radar": {
            "indicators": radar_indicators,
            "data": radar_data,
        },
        "table": table_data,
        "similarity": similarity_matrix,
    }
