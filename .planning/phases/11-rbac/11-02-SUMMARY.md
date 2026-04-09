---
phase: 11-rbac
plan: 02
status: complete
started: 2026-04-09
completed: 2026-04-09
---

## Summary

将 RBAC 权限守卫应用到路由层：admin router 4 个端点全部迁移到 require_role(ADMIN)，documents router 整体加 doctor 角色守卫，创建 is_superuser -> admin 数据迁移脚本，编写全角色矩阵 RBAC 测试。

## Key Changes

### Task 1: admin 路由迁移 + documents 守卫 + 迁移脚本
- `backend/app/routers/admin.py`: 替换 `get_superuser` 为 `require_role(UserRole.ADMIN)` (4 个端点)
- `backend/app/main.py`: documents router 注册加 `dependencies=[Depends(require_role(UserRole.DOCTOR))]`
- `backend/scripts/migrate_roles.py`: 新建迁移脚本，将 is_superuser=True 用户设为 admin 角色

### Task 2: RBAC 测试 + admin 测试更新
- `backend/tests/test_rbac.py`: 新建 11 个测试 — UserRole 枚举 (4)、require_role 全角色矩阵 (7)、JWT role claim (2)
- `backend/tests/test_admin_router.py`: TestSuperuserGuard -> TestRoleGuard，使用 require_role 替代 get_superuser

## Commits
- `feat(rbac): migrate admin router to require_role, add documents doctor guard`
- `test(rbac): add RBAC unit tests and update admin guard tests`

## Self-Check: PASSED

key-files:
  created:
    - backend/tests/test_rbac.py
    - backend/scripts/migrate_roles.py
  modified:
    - backend/app/routers/admin.py
    - backend/app/main.py
    - backend/tests/test_admin_router.py
