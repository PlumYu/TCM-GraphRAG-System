# backend/app/services/medication_check.py
from typing import List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_

from app.models.drug import Drug
from app.services.graph_service import tcm_graph


async def check_medication_safety(
    new_drugs: List[str],
    current_medications: List[str],
    db: AsyncSession
) -> dict:
    """
    联合用药安全检测：
    1. Neo4j CONFLICTS_WITH 配伍禁忌检测
    2. 重复成分检测（共享 CONTAINS）
    3. 特殊人群交叉警告
    """
    all_drugs = list(set(new_drugs + current_medications))
    result = {
        "conflicts": [],
        "duplicate_ingredients": [],
        "warnings": [],
        "safe": True,
    }

    if len(all_drugs) < 2:
        return result

    # 1. 配伍禁忌检测（Neo4j CONFLICTS_WITH）
    combined_text = " ".join(all_drugs)
    conflicts = tcm_graph.detect_conflicts_in_text(combined_text)
    if conflicts:
        result["safe"] = False
        for c in conflicts:
            result["conflicts"].append({
                "drug1": c["drugs"][0],
                "drug2": c["drugs"][1],
                "type": c["type"],
                "reason": c["reason"],
            })

    # 2. 重复成分检测（通过 Neo4j 查询共享成分）
    try:
        for i in range(len(all_drugs)):
            for j in range(i + 1, len(all_drugs)):
                similar = tcm_graph.find_similar_drugs(all_drugs[i], top_n=10)
                for s in similar:
                    if all_drugs[j] in s["name"] or s["name"] in all_drugs[j]:
                        if s["shared"] >= 3:
                            result["duplicate_ingredients"].append({
                                "drug1": all_drugs[i],
                                "drug2": s["name"],
                                "shared_count": s["shared"],
                                "similarity": s["similarity"],
                            })
    except Exception as e:
        print(f"重复成分检测出错: {e}")

    # 3. 特殊人群交叉警告
    if all_drugs:
        conditions = [Drug.name.contains(name) for name in all_drugs]
        stmt = select(Drug).where(
            or_(*conditions),
            or_(
                Drug.pregnancy_warning == True,
                Drug.children_warning == True,
                Drug.elderly_warning == True,
                Drug.lactation_warning == True,
            )
        )
        db_result = await db.execute(stmt)
        warned_drugs = db_result.scalars().all()
        for d in warned_drugs:
            tags = []
            if d.pregnancy_warning:
                tags.append("孕妇慎用")
            if d.children_warning:
                tags.append("儿童慎用")
            if d.elderly_warning:
                tags.append("老年人慎用")
            if d.lactation_warning:
                tags.append("哺乳期慎用")
            result["warnings"].append({
                "drug": d.name,
                "tags": tags,
            })

    if result["conflicts"] or result["duplicate_ingredients"] or result["warnings"]:
        result["safe"] = False

    return result
