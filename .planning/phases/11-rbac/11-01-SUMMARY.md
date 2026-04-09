---
phase: 11-rbac
plan: 01
status: complete
started: 2026-04-09
completed: 2026-04-09
---

## Summary

建立 RBAC 后端核心基础层：UserRole 枚举（patient/student/doctor/admin 四级层级）、User 模型 role 字段、JWT role claim、require_role 权限工厂函数、旧 JWT 兼容降级、登录/注册/profile 端点返回 role。

## Key Changes

### Task 1: UserRole 枚举 + User.role + JWT role claim
- `backend/app/models/user.py`: 添加 `UserRole(str, Enum)` 枚举和 `ROLE_HIERARCHY` 层级映射，User 模型新增 `role` CharEnumField（默认 patient）
- `backend/app/core/security.py`: `create_access_token` 新增 `role` 参数，JWT payload 包含 role claim，移除 `Union[str, Any]` 类型

### Task 2: require_role + 认证端点扩展
- `backend/app/deps.py`: 新增 `require_role()` 工厂函数（基于 ROLE_HIERARCHY 层级检查），`get_current_user` 添加旧 JWT 兼容（无 role claim 时从 DB 获取角色）
- `backend/app/routers/auth.py`: Token schema 添加 `role` 字段，注册/登录端点返回 role
- `backend/app/routers/user.py`: `/user/profile` 返回 role 字段

## Commits
- `feat(rbac): add UserRole enum, User.role field, and JWT role claim`
- `feat(rbac): add require_role factory, JWT compat, and role in auth endpoints`

## Self-Check: PASSED

key-files:
  created: []
  modified:
    - backend/app/models/user.py
    - backend/app/core/security.py
    - backend/app/deps.py
    - backend/app/routers/auth.py
    - backend/app/routers/user.py
