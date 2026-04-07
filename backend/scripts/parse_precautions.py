"""
解析 drugs 表的 precautions 字段，提取特殊人群警告标记
"""
import sys
import os
import re
import asyncio

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import select, update
from app.db.session import AsyncSessionLocal
from app.models.drug import Drug

# 正则匹配模式
PREGNANCY_PATTERN = re.compile(r'孕妇|妊娠|怀孕')
CHILDREN_PATTERN = re.compile(r'儿童|小儿|婴幼儿|新生儿|幼儿|三岁以下|周岁')
ELDERLY_PATTERN = re.compile(r'老[年人]|年老体[弱虚]|高龄')
LACTATION_PATTERN = re.compile(r'哺乳|授乳')


async def parse_and_update():
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Drug.id, Drug.precautions).where(Drug.precautions.isnot(None))
        )
        rows = result.all()
        print("[INFO] Found %d drug records with precautions" % len(rows))

        pregnancy_count = 0
        children_count = 0
        elderly_count = 0
        lactation_count = 0

        for drug_id, precautions in rows:
            if not precautions:
                continue

            p = bool(PREGNANCY_PATTERN.search(precautions))
            c = bool(CHILDREN_PATTERN.search(precautions))
            e = bool(ELDERLY_PATTERN.search(precautions))
            l = bool(LACTATION_PATTERN.search(precautions))

            if p or c or e or l:
                await session.execute(
                    update(Drug).where(Drug.id == drug_id).values(
                        pregnancy_warning=p,
                        children_warning=c,
                        elderly_warning=e,
                        lactation_warning=l
                    )
                )
                if p: pregnancy_count += 1
                if c: children_count += 1
                if e: elderly_count += 1
                if l: lactation_count += 1

        await session.commit()

        print("\n[DONE] Parse complete! Results:")
        print("  Pregnancy warning: %d" % pregnancy_count)
        print("  Children warning:  %d" % children_count)
        print("  Elderly warning:   %d" % elderly_count)
        print("  Lactation warning: %d" % lactation_count)


if __name__ == "__main__":
    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

    asyncio.run(parse_and_update())
