#!/bin/bash
set -e

# ── 等待 MySQL 就绪 ──
echo "⏳ 等待 MySQL ($DB_HOST:$DB_PORT) ..."
until python -c "
import pymysql
pymysql.connect(host='$DB_HOST', port=int('${DB_PORT:-3306}'), user='$DB_USER', password='$DB_PASSWORD')
" 2>/dev/null; do
  sleep 2
done
echo "✅ MySQL 已就绪"

# ── 等待 Neo4j 就绪 ──
echo "⏳ 等待 Neo4j ($NEO4J_URI) ..."
until python -c "
from neo4j import GraphDatabase
d = GraphDatabase.driver('$NEO4J_URI', auth=('$NEO4J_USER', '$NEO4J_PASSWORD'))
d.verify_connectivity()
d.close()
" 2>/dev/null; do
  sleep 2
done
echo "✅ Neo4j 已就绪"

# ── 首次启动执行数据初始化（标记文件防止重复） ──
INIT_FLAG="/app/.initialized"
if [ ! -f "$INIT_FLAG" ]; then
  echo ""
  echo "=========================================="
  echo "  🚀 首次启动，执行数据初始化..."
  echo "=========================================="
  echo ""

  # 1. 建表（等同于 main.py lifespan 中的 create_all）
  python scripts/create_tables.py

  # 2. 导入药品数据到 MySQL
  python scripts/init_db_data.py
  echo "✅ [1/5] 药品数据导入完成"

  # 3. 解析注意事项 → 填充 warning 布尔字段
  python scripts/parse_precautions.py
  echo "✅ [2/5] 注意事项解析完成"

  # 4. 注入十八反/十九畏到 Neo4j
  python scripts/import_risk_data.py
  echo "✅ [3/5] 配伍禁忌导入完成"

  # 5. MySQL → Neo4j 全量同步
  python sync_mysql_to_neo4j.py
  echo "✅ [4/5] MySQL → Neo4j 同步完成"

  # 6. 导入证候数据
  python scripts/import_syndrome_data.py
  echo "✅ [5/5] 证候数据导入完成"

  touch "$INIT_FLAG"
  echo ""
  echo "=========================================="
  echo "  🎉 数据初始化全部完成！"
  echo "=========================================="
  echo ""
fi

# ── 启动主服务 ──
exec "$@"
