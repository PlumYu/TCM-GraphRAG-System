"""管理后台路由：管理员专属中药 CRUD + 三库同步（KNOW-04）。"""

import logging

from fastapi import APIRouter, Depends, HTTPException, status
from tortoise.expressions import Q

from app.deps import get_drug_management_service, require_role
from app.models.drug import Drug
from app.models.user import User, UserRole
from app.schemas.admin import DrugAdminOut, DrugCreateRequest, DrugUpdateRequest
from app.services.drug_management_service import DrugManagementService

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/drugs", response_model=DrugAdminOut, status_code=201)
async def create_drug(
    data: DrugCreateRequest,
    user: User = Depends(require_role(UserRole.ADMIN)),
    service: DrugManagementService = Depends(get_drug_management_service),
) -> DrugAdminOut:
    """创建中药条目，同步写入 MySQL、Neo4j 和 Qdrant。"""
    existing = await Drug.get_or_none(name=data.name)
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Drug with name '{data.name}' already exists",
        )

    drug, sync_status = await service.create_drug(data)

    logger.info(
        "Drug created by admin",
        extra={
            "drug_id": drug.id,
            "drug_name": drug.name,
            "sync_status": sync_status,
            "user_id": user.id,
        },
    )

    return DrugAdminOut.model_validate(drug, from_attributes=True).model_copy(
        update={"sync_status": sync_status}
    )


@router.put("/drugs/{drug_id}", response_model=DrugAdminOut)
async def update_drug(
    drug_id: int,
    data: DrugUpdateRequest,
    user: User = Depends(require_role(UserRole.ADMIN)),
    service: DrugManagementService = Depends(get_drug_management_service),
) -> DrugAdminOut:
    """更新中药条目，变更同步至三个数据库。"""
    try:
        drug, sync_status = await service.update_drug(drug_id, data)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Drug with id={drug_id} not found",
        )

    logger.info(
        "Drug updated by admin",
        extra={
            "drug_id": drug.id,
            "sync_status": sync_status,
            "user_id": user.id,
        },
    )

    return DrugAdminOut.model_validate(drug, from_attributes=True).model_copy(
        update={"sync_status": sync_status}
    )


@router.delete("/drugs/{drug_id}")
async def delete_drug(
    drug_id: int,
    user: User = Depends(require_role(UserRole.ADMIN)),
    service: DrugManagementService = Depends(get_drug_management_service),
) -> dict[str, str | int]:
    """删除中药条目，按 Qdrant -> Neo4j -> MySQL 顺序移除。"""
    try:
        sync_status = await service.delete_drug(drug_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Drug with id={drug_id} not found",
        )

    logger.info(
        "Drug deleted by admin",
        extra={
            "drug_id": drug_id,
            "sync_status": sync_status,
            "user_id": user.id,
        },
    )

    return {"message": "Drug deleted", "id": drug_id, "sync_status": sync_status}


@router.get("/drugs")
async def list_drugs(
    page: int = 1,
    page_size: int = 20,
    search: str | None = None,
    user: User = Depends(require_role(UserRole.ADMIN)),
) -> dict:
    """分页列出所有中药，支持关键词搜索。"""
    query = Drug.all()

    if search:
        query = query.filter(
            Q(name__icontains=search)
            | Q(functions__icontains=search)
            | Q(ingredients__icontains=search)
        )

    total = await query.count()
    offset = (page - 1) * page_size
    drugs = await query.offset(offset).limit(page_size)

    return {
        "drugs": [DrugAdminOut.model_validate(d, from_attributes=True) for d in drugs],
        "total": total,
        "page": page,
        "page_size": page_size,
    }
