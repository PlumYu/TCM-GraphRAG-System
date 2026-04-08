from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select, func, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.deps import get_current_user, get_current_admin_user
from app.models.user import User
from app.models.article import Article

router = APIRouter()


# ── Pydantic Schemas ──

class ArticleCreate(BaseModel):
    title: str
    summary: Optional[str] = None
    content: str
    cover_image: Optional[str] = None
    status: str = "draft"


class ArticleUpdate(BaseModel):
    title: Optional[str] = None
    summary: Optional[str] = None
    content: Optional[str] = None
    cover_image: Optional[str] = None
    status: Optional[str] = None


class ArticleOut(BaseModel):
    id: int
    title: str
    summary: Optional[str]
    content: str
    cover_image: Optional[str]
    author_name: str
    status: str
    published_at: Optional[datetime]
    view_count: int
    created_at: datetime

    model_config = {"from_attributes": True}


class ArticleListItem(BaseModel):
    id: int
    title: str
    summary: Optional[str]
    cover_image: Optional[str]
    author_name: str
    published_at: Optional[datetime]
    view_count: int
    created_at: datetime

    model_config = {"from_attributes": True}


# ── 公开接口（登录用户） ──

@router.get("/articles")
async def list_articles(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
    _user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """获取已发布的文章列表（分页）"""
    offset = (page - 1) * page_size

    # 总数
    count_stmt = select(func.count(Article.id)).where(
        Article.status == "published",
        Article.deleted_at.is_(None),
    )
    total = (await db.execute(count_stmt)).scalar() or 0

    # 列表
    stmt = (
        select(Article)
        .where(Article.status == "published", Article.deleted_at.is_(None))
        .order_by(Article.published_at.desc())
        .offset(offset)
        .limit(page_size)
    )
    result = await db.execute(stmt)
    articles = result.scalars().all()

    items = [
        ArticleListItem(
            id=a.id,
            title=a.title,
            summary=a.summary,
            cover_image=a.cover_image,
            author_name=a.author.username if a.author else "未知",
            published_at=a.published_at,
            view_count=a.view_count,
            created_at=a.created_at,
        )
        for a in articles
    ]

    return {"code": 200, "data": {"items": items, "total": total, "page": page, "page_size": page_size}}


@router.get("/articles/{article_id}")
async def get_article(
    article_id: int,
    _user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """获取文章详情，自动增加浏览量"""
    stmt = select(Article).where(
        Article.id == article_id,
        Article.status == "published",
        Article.deleted_at.is_(None),
    )
    result = await db.execute(stmt)
    article = result.scalars().first()

    if not article:
        raise HTTPException(status_code=404, detail="文章不存在")

    # 浏览量 +1
    await db.execute(
        update(Article).where(Article.id == article_id).values(view_count=Article.view_count + 1)
    )
    await db.commit()
    await db.refresh(article)

    return {
        "code": 200,
        "data": ArticleOut(
            id=article.id,
            title=article.title,
            summary=article.summary,
            content=article.content,
            cover_image=article.cover_image,
            author_name=article.author.username if article.author else "未知",
            status=article.status,
            published_at=article.published_at,
            view_count=article.view_count,
            created_at=article.created_at,
        ),
    }


# ── 管理员接口 ──

@router.get("/admin/articles")
async def admin_list_articles(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    admin: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """管理员获取所有文章列表（含草稿）"""
    offset = (page - 1) * page_size

    count_stmt = select(func.count(Article.id)).where(Article.deleted_at.is_(None))
    total = (await db.execute(count_stmt)).scalar() or 0

    stmt = (
        select(Article)
        .where(Article.deleted_at.is_(None))
        .order_by(Article.created_at.desc())
        .offset(offset)
        .limit(page_size)
    )
    result = await db.execute(stmt)
    articles = result.scalars().all()

    items = [
        ArticleOut(
            id=a.id,
            title=a.title,
            summary=a.summary,
            content=a.content,
            cover_image=a.cover_image,
            author_name=a.author.username if a.author else "未知",
            status=a.status,
            published_at=a.published_at,
            view_count=a.view_count,
            created_at=a.created_at,
        )
        for a in articles
    ]

    return {"code": 200, "data": {"items": items, "total": total, "page": page, "page_size": page_size}}


@router.post("/admin/articles")
async def create_article(
    body: ArticleCreate,
    admin: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """创建文章"""
    article = Article(
        title=body.title,
        summary=body.summary,
        content=body.content,
        cover_image=body.cover_image,
        author_id=admin.id,
        status=body.status,
        published_at=datetime.now() if body.status == "published" else None,
    )
    db.add(article)
    await db.commit()
    await db.refresh(article)

    return {"code": 200, "data": {"id": article.id}, "message": "文章创建成功"}


@router.put("/admin/articles/{article_id}")
async def update_article(
    article_id: int,
    body: ArticleUpdate,
    admin: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """编辑文章"""
    stmt = select(Article).where(Article.id == article_id, Article.deleted_at.is_(None))
    result = await db.execute(stmt)
    article = result.scalars().first()

    if not article:
        raise HTTPException(status_code=404, detail="文章不存在")

    update_data = body.model_dump(exclude_unset=True)

    # 如果状态改为 published 且之前没有发布时间，设置发布时间
    if update_data.get("status") == "published" and article.published_at is None:
        update_data["published_at"] = datetime.now()

    for field, value in update_data.items():
        setattr(article, field, value)

    await db.commit()
    await db.refresh(article)

    return {"code": 200, "message": "文章更新成功"}


@router.delete("/admin/articles/{article_id}")
async def delete_article(
    article_id: int,
    admin: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """软删除文章"""
    stmt = select(Article).where(Article.id == article_id, Article.deleted_at.is_(None))
    result = await db.execute(stmt)
    article = result.scalars().first()

    if not article:
        raise HTTPException(status_code=404, detail="文章不存在")

    article.deleted_at = datetime.now()
    await db.commit()

    return {"code": 200, "message": "文章已删除"}
