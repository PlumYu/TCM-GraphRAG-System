"""统计大屏 API"""
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, case, cast, Date

from app.db.session import get_db
from app.deps import get_current_user
from app.models.user import User
from app.models.drug import Drug
from app.models.article import Article
from app.models.history import ChatHistory
from app.services.graph_service import TCMGraphService

router = APIRouter(prefix="/stats")


@router.get("/dashboard")
async def get_dashboard_stats(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """统计大屏数据聚合接口"""

    # ---------- 1. 基础计数 ----------
    drug_count = (await db.execute(select(func.count(Drug.id)))).scalar() or 0
    user_count = (await db.execute(select(func.count(User.id)))).scalar() or 0
    article_count = (await db.execute(
        select(func.count(Article.id)).where(Article.status == "published")
    )).scalar() or 0
    chat_count = (await db.execute(
        select(func.count(ChatHistory.id)).where(ChatHistory.role == "user")
    )).scalar() or 0

    # ---------- 2. 药品安全警告占比 ----------
    warning_rows = (await db.execute(select(
        func.sum(case((Drug.pregnancy_warning == True, 1), else_=0)).label("pregnancy"),
        func.sum(case((Drug.children_warning == True, 1), else_=0)).label("children"),
        func.sum(case((Drug.elderly_warning == True, 1), else_=0)).label("elderly"),
        func.sum(case((Drug.lactation_warning == True, 1), else_=0)).label("lactation"),
    ))).first()
    drug_warnings = {
        "孕妇慎用": warning_rows.pregnancy or 0,
        "儿童慎用": warning_rows.children or 0,
        "老人慎用": warning_rows.elderly or 0,
        "哺乳期慎用": warning_rows.lactation or 0,
    }

    # ---------- 3. 体质分布 ----------
    users_with_const = (await db.execute(
        select(User.constitutions).where(User.constitutions.isnot(None))
    )).scalars().all()
    constitution_map: dict[str, int] = {}
    for const_list in users_with_const:
        if isinstance(const_list, list):
            for c in const_list:
                if c and c != "未知":
                    constitution_map[c] = constitution_map.get(c, 0) + 1

    # ---------- 4. 最近7天聊天趋势 ----------
    seven_days_ago = datetime.now() - timedelta(days=6)
    chat_trend_rows = (await db.execute(
        select(
            cast(ChatHistory.created_at, Date).label("day"),
            func.count(ChatHistory.id).label("cnt"),
        )
        .where(ChatHistory.role == "user", ChatHistory.created_at >= seven_days_ago)
        .group_by("day")
        .order_by("day")
    )).all()
    chat_trend = [{"date": str(r.day), "count": r.cnt} for r in chat_trend_rows]

    # ---------- 5. 热门文章 TOP5 ----------
    top_articles_rows = (await db.execute(
        select(Article.title, Article.view_count)
        .where(Article.status == "published")
        .order_by(Article.view_count.desc())
        .limit(5)
    )).all()
    top_articles = [{"title": r.title, "views": r.view_count} for r in top_articles_rows]

    # ---------- 6. Neo4j 图谱统计 ----------
    graph_stats = {"nodes": 0, "edges": 0, "node_labels": {}, "rel_types": {}}
    try:
        graph = TCMGraphService()
        with graph.driver.session() as s:
            # 各类节点数
            label_rows = s.run("MATCH (n) RETURN labels(n)[0] AS label, count(*) AS cnt").data()
            for row in label_rows:
                graph_stats["node_labels"][row["label"]] = row["cnt"]
                graph_stats["nodes"] += row["cnt"]
            # 各类关系数
            rel_rows = s.run("MATCH ()-[r]->() RETURN type(r) AS rtype, count(*) AS cnt").data()
            for row in rel_rows:
                graph_stats["rel_types"][row["rtype"]] = row["cnt"]
                graph_stats["edges"] += row["cnt"]
        graph.close()
    except Exception:
        pass  # Neo4j 不可用时降级

    # ---------- 7. 用户性别分布 ----------
    gender_rows = (await db.execute(
        select(User.gender, func.count(User.id)).group_by(User.gender)
    )).all()
    gender_dist = {r[0]: r[1] for r in gender_rows if r[0]}

    return {
        "overview": {
            "drug_count": drug_count,
            "user_count": user_count,
            "article_count": article_count,
            "chat_count": chat_count,
            "graph_nodes": graph_stats["nodes"],
            "graph_edges": graph_stats["edges"],
        },
        "drug_warnings": drug_warnings,
        "constitution_dist": constitution_map,
        "chat_trend": chat_trend,
        "top_articles": top_articles,
        "graph_stats": graph_stats,
        "gender_dist": gender_dist,
    }
