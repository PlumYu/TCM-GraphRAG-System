from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.deps import get_current_admin_user
from app.models.user import User
from app.core.security import get_password_hash

router = APIRouter()


# ── Schemas ──

class UserOut(BaseModel):
    id: int
    username: str
    email: str
    gender: str
    is_active: bool
    is_superuser: bool
    constitutions: list = []

    model_config = {"from_attributes": True}


class UserUpdateByAdmin(BaseModel):
    is_superuser: Optional[bool] = None
    is_active: Optional[bool] = None
    password: Optional[str] = None


# ── 管理员接口 ──

@router.get("/admin/users")
async def list_users(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    keyword: str = Query("", max_length=50),
    admin: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """管理员获取用户列表（支持搜索）"""
    offset = (page - 1) * page_size

    base_filter = [User.deleted_at.is_(None)]
    if keyword:
        base_filter.append(User.username.contains(keyword))

    count_stmt = select(func.count(User.id)).where(*base_filter)
    total = (await db.execute(count_stmt)).scalar() or 0

    stmt = (
        select(User)
        .where(*base_filter)
        .order_by(User.id.asc())
        .offset(offset)
        .limit(page_size)
    )
    result = await db.execute(stmt)
    users = result.scalars().all()

    items = [
        UserOut(
            id=u.id,
            username=u.username,
            email=u.email,
            gender=u.gender,
            is_active=u.is_active,
            is_superuser=u.is_superuser,
            constitutions=u.constitutions or [],
        )
        for u in users
    ]

    return {"code": 200, "data": {"items": items, "total": total, "page": page, "page_size": page_size}}


@router.put("/admin/users/{user_id}")
async def update_user(
    user_id: int,
    body: UserUpdateByAdmin,
    admin: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """管理员修改用户（权限/密码/状态）"""
    stmt = select(User).where(User.id == user_id, User.deleted_at.is_(None))
    result = await db.execute(stmt)
    target_user = result.scalars().first()

    if not target_user:
        raise HTTPException(status_code=404, detail="用户不存在")

    # 不允许修改自己的管理员权限（防止把自己降级）
    if target_user.id == admin.id and body.is_superuser is False:
        raise HTTPException(status_code=400, detail="不能取消自己的管理员权限")

    if body.is_superuser is not None:
        target_user.is_superuser = body.is_superuser
    if body.is_active is not None:
        target_user.is_active = body.is_active
    if body.password:
        target_user.hashed_password = get_password_hash(body.password)

    await db.commit()
    return {"code": 200, "message": "用户信息已更新"}
