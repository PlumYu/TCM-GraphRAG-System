"""
为已有文章自动补充体质标签（tags）
根据文章 title + content 中的关键词匹配九种体质
"""
import sys
import os
import asyncio
import json
import re

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import select, update
from app.db.session import AsyncSessionLocal
from app.models.article import Article

# 体质 → 关键词映射
CONSTITUTION_KEYWORDS: dict[str, list[str]] = {
    "气虚": ["气虚", "补气", "黄芪", "人参", "党参", "四君子", "补中益气", "乏力", "气短"],
    "阳虚": ["阳虚", "温阳", "畏寒", "怕冷", "桂附", "附子", "肉桂", "温补", "肾阳"],
    "阴虚": ["阴虚", "滋阴", "六味地黄", "麦冬", "枸杞", "口干", "盗汗", "五心烦热"],
    "痰湿": ["痰湿", "化痰", "祛湿", "健脾", "茯苓", "陈皮", "二陈", "肥胖", "脾虚湿盛"],
    "湿热": ["湿热", "清热", "利湿", "龙胆泻肝", "黄连", "黄芩", "苦参", "口苦", "尿黄"],
    "血瘀": ["血瘀", "活血", "化瘀", "丹参", "三七", "桃仁", "红花", "川芎", "血府逐瘀"],
    "气郁": ["气郁", "疏肝", "理气", "柴胡", "逍遥", "郁闷", "肝郁", "解郁"],
    "特禀": ["特禀", "过敏", "荨麻疹", "鼻炎", "哮喘", "体质敏感", "免疫"],
    "平和": ["平和", "养生", "食疗", "均衡", "保健", "日常调理", "四季养生"],
}

# 额外通用标签关键词
EXTRA_TAG_KEYWORDS: dict[str, list[str]] = {
    "食疗": ["食疗", "药膳", "煲汤", "粥", "食补", "饮食"],
    "养肝": ["养肝", "护肝", "肝脏", "疏肝"],
    "安神": ["安神", "失眠", "助眠", "睡眠", "酸枣仁"],
    "养胃": ["养胃", "脾胃", "消化", "胃痛"],
    "养心": ["养心", "心悸", "心脏", "宁心"],
    "补肾": ["补肾", "肾虚", "腰膝酸软"],
    "润肺": ["润肺", "咳嗽", "止咳", "化痰", "肺燥"],
}


def extract_tags(title: str, content: str) -> list[str]:
    """从标题和内容中提取标签"""
    # 去掉 HTML 标签
    text = title + " " + re.sub(r"<[^>]+>", "", content or "")
    tags = []

    for tag, keywords in CONSTITUTION_KEYWORDS.items():
        for kw in keywords:
            if kw in text:
                tags.append(tag)
                break

    for tag, keywords in EXTRA_TAG_KEYWORDS.items():
        for kw in keywords:
            if kw in text:
                tags.append(tag)
                break

    # 如果一个标签都没匹配到，给个默认
    if not tags:
        tags.append("养生")

    return tags


async def main():
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(Article))
        articles = result.scalars().all()

        if not articles:
            print("数据库中没有文章，跳过")
            return

        updated = 0
        for a in articles:
            tags = extract_tags(a.title, a.content)
            await session.execute(
                update(Article).where(Article.id == a.id).values(tags=json.dumps(tags, ensure_ascii=False))
            )
            updated += 1
            print(f"  [{a.id}] {a.title} → tags={tags}")

        await session.commit()
        print(f"\n共更新 {updated} 篇文章的标签")


if __name__ == "__main__":
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(main())
