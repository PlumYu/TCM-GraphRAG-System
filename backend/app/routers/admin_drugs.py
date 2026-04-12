"""管理员中药管理 API — CRUD + CSV 批量导入"""
import csv, io
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from pydantic import BaseModel

from app.db.session import get_db
from app.deps import get_current_admin_user
from app.models.drug import Drug
from app.models.user import User

router = APIRouter(prefix="/admin/drugs", tags=["中药管理(管理员)"])


class DrugCreate(BaseModel):
    name: str
    ingredients: str
    functions: str
    character: Optional[str] = None
    specification: Optional[str] = None
    adverse_reactions: Optional[str] = None
    precautions: Optional[str] = None
    pregnancy_warning: bool = False
    children_warning: bool = False
    elderly_warning: bool = False
    lactation_warning: bool = False


class DrugUpdate(BaseModel):
    name: Optional[str] = None
    ingredients: Optional[str] = None
    functions: Optional[str] = None
    character: Optional[str] = None
    specification: Optional[str] = None
    adverse_reactions: Optional[str] = None
    precautions: Optional[str] = None
    pregnancy_warning: Optional[bool] = None
    children_warning: Optional[bool] = None
    elderly_warning: Optional[bool] = None
    lactation_warning: Optional[bool] = None


@router.get("")
async def list_drugs(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    keyword: str = "",
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_admin_user),
):
    query = select(Drug)
    if keyword:
        query = query.where(or_(
            Drug.name.like(f"%{keyword}%"),
            Drug.ingredients.like(f"%{keyword}%"),
        ))
    total = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar()
    rows = (await db.execute(
        query.order_by(Drug.id.desc()).offset((page - 1) * page_size).limit(page_size)
    )).scalars().all()
    return {"total": total, "items": [_drug_dict(d) for d in rows]}


@router.post("")
async def create_drug(
    body: DrugCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_admin_user),
):
    exists = (await db.execute(select(Drug.id).where(Drug.name == body.name))).scalar()
    if exists:
        raise HTTPException(400, f"药品「{body.name}」已存在")
    drug = Drug(**body.dict())
    db.add(drug)
    await db.commit()
    await db.refresh(drug)
    return {"msg": "创建成功", "id": drug.id}


@router.put("/{drug_id}")
async def update_drug(
    drug_id: int,
    body: DrugUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_admin_user),
):
    drug = (await db.execute(select(Drug).where(Drug.id == drug_id))).scalars().first()
    if not drug:
        raise HTTPException(404, "药品不存在")
    for k, v in body.dict(exclude_none=True).items():
        setattr(drug, k, v)
    await db.commit()
    return {"msg": "更新成功"}


@router.delete("/{drug_id}")
async def delete_drug(
    drug_id: int,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_admin_user),
):
    drug = (await db.execute(select(Drug).where(Drug.id == drug_id))).scalars().first()
    if not drug:
        raise HTTPException(404, "药品不存在")
    await db.delete(drug)
    await db.commit()
    return {"msg": "删除成功"}


@router.post("/import")
async def import_drugs_csv(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_admin_user),
):
    """CSV 批量导入药品。CSV 列: name,ingredients,functions,character,specification"""
    if not file.filename.endswith(".csv"):
        raise HTTPException(400, "仅支持 CSV 文件")
    content = (await file.read()).decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(content))
    added, skipped = 0, 0
    for row in reader:
        name = (row.get("name") or "").strip()
        if not name:
            continue
        exists = (await db.execute(select(Drug.id).where(Drug.name == name))).scalar()
        if exists:
            skipped += 1
            continue
        drug = Drug(
            name=name,
            ingredients=(row.get("ingredients") or "").strip(),
            functions=(row.get("functions") or "").strip(),
            character=(row.get("character") or "").strip(),
            specification=(row.get("specification") or "").strip(),
        )
        db.add(drug)
        added += 1
    await db.commit()
    return {"msg": f"导入完成：新增 {added} 条，跳过重复 {skipped} 条", "added": added, "skipped": skipped}


def _drug_dict(d: Drug) -> dict:
    return {
        "id": d.id, "name": d.name, "ingredients": d.ingredients,
        "functions": d.functions, "character": d.character,
        "specification": d.specification,
        "pregnancy_warning": d.pregnancy_warning,
        "children_warning": d.children_warning,
        "elderly_warning": d.elderly_warning,
        "lactation_warning": d.lactation_warning,
    }
