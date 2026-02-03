import sys
import os
import asyncio
import pandas as pd
from sqlalchemy import select
from datetime import datetime  # ✅ 1. 新增：导入时间处理模块

# 解决路径问题
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.db.session import AsyncSessionLocal
from app.models.drug import Drug

DATA_PATH = os.path.join(os.path.dirname(__file__), "../data/tcm_data.csv")

async def import_data():
    print(f"📂 正在读取数据: {DATA_PATH}")
    
    try:
        df = pd.read_csv(DATA_PATH, encoding='gb18030', encoding_errors='replace')
    except Exception as e:
        print(f"❌ 读取失败: {e}")
        return

    # 数据清洗
    df = df.where(pd.notnull(df), None)

    print(f"📊 读取成功！准备导入 {len(df)} 条数据...")

    async with AsyncSessionLocal() as session:
        # 查重
        result = await session.execute(select(Drug).limit(1))
        if result.scalars().first():
            print("⚠️ 数据库 drugs 表里已经有数据了！跳过导入。")
            return

        print("⏳ 正在打包数据...")
        drugs_to_add = []
        
        # ✅ 2. 获取当前时间
        current_time = datetime.now()

        for index, row in df.iterrows():
            drug = Drug(
                name=str(row['药品名称']).strip(),
                ingredients=str(row['主要成分']).strip() if row['主要成分'] else "尚不明确",
                character=str(row['性状']).strip() if row['性状'] else None,
                specification=str(row['规格']).strip() if row['规格'] else None,
                functions=str(row['主治功能']).strip() if row['主治功能'] else "尚不明确",
                adverse_reactions=str(row['不良反应']).strip() if row['不良反应'] else None,
                precautions=str(row['注意事项']).strip() if row['注意事项'] else None,
                
                # ✅ 3. 显式填入时间，防止报错！
                created_at=current_time,
                updated_at=current_time 
            )
            drugs_to_add.append(drug)

        print(f"🚀 正在写入 {len(drugs_to_add)} 条数据...")
        session.add_all(drugs_to_add)
        await session.commit()
        
        print("✅ ✅ ✅ 入库成功！恭喜你，数据全部搞定！")

if __name__ == "__main__":
    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
        
    asyncio.run(import_data())