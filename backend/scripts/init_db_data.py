"""从 CSV 导入中药数据到 MySQL（Tortoise ORM）。

用法：
    cd backend
    python scripts/init_db_data.py
"""

import asyncio
import sys
from pathlib import Path

import pandas as pd
from tortoise import Tortoise

# 将 backend 目录加入 sys.path 以支持 app 模块导入
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.config import TORTOISE_ORM

# 默认使用模拟数据；有真实数据时切换为 tcm_data.csv
DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "tcm_mock_data.csv"


async def import_data() -> None:
    print("正在连接数据库...")
    await Tortoise.init(config=TORTOISE_ORM, _enable_global_fallback=True)
    await Tortoise.generate_schemas(safe=True)

    # Tortoise 初始化后才能导入模型
    from app.models.drug import Drug

    # 检查数据是否已存在（幂等）
    existing_count = await Drug.all().count()
    if existing_count > 0:
        print(f"数据库已有 {existing_count} 条中药数据，跳过导入。")
        await Tortoise.close_connections()
        return

    print(f"正在读取数据文件: {DATA_PATH}")
    try:
        df = pd.read_csv(str(DATA_PATH), encoding="gb18030", encoding_errors="replace")
    except Exception as e:
        print(f"读取 CSV 文件失败: {e}")
        await Tortoise.close_connections()
        return

    df = df.where(pd.notnull(df), None)
    print(f"读取 {len(df)} 条记录，开始导入...")

    imported = 0
    for _, row in df.iterrows():
        drug = Drug(
            name=str(row["药品名称"]).strip(),
            ingredients=str(row["主要成分"]).strip() if row["主要成分"] else "尚不明确",
            character=str(row["性状"]).strip() if row["性状"] else None,
            specification=str(row["规格"]).strip() if row["规格"] else None,
            functions=str(row["主治功能"]).strip() if row["主治功能"] else "尚不明确",
            adverse_reactions=(
                str(row["不良反应"]).strip() if row["不良反应"] else None
            ),
            precautions=str(row["注意事项"]).strip() if row["注意事项"] else None,
        )
        await drug.save()
        imported += 1

    print(f"成功导入 {imported} 条中药数据。")
    await Tortoise.close_connections()


if __name__ == "__main__":
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(import_data())
