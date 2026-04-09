"""数据迁移：将 is_superuser=True 的用户角色设为 admin（D-03）。

Usage: cd backend && python scripts/migrate_roles.py
"""

import asyncio
import sys
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tortoise import Tortoise

from app.core.config import TORTOISE_ORM


async def migrate_roles() -> None:
    """将 is_superuser=True 的用户角色设为 admin。"""
    await Tortoise.init(config=TORTOISE_ORM)

    from app.models.user import User, UserRole

    updated = await User.filter(is_superuser=True).update(role=UserRole.ADMIN)
    print(f"Migrated {updated} superuser(s) to admin role")

    total = await User.all().count()
    admin_count = await User.filter(role=UserRole.ADMIN).count()
    print(f"Total users: {total}, Admin users: {admin_count}")

    await Tortoise.close_connections()


if __name__ == "__main__":
    asyncio.run(migrate_roles())
