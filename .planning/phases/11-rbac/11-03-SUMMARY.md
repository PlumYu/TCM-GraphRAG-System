---
phase: 11-rbac
plan: 03
status: complete
started: 2026-04-09
completed: 2026-04-09
---

## Summary

前端角色感知：authStore 存储角色状态（role ref + userRole getter + hasRole 工具函数），登录/注册统一使用 authStore.login 管理认证，路由 meta 声明 documents 需要 doctor、admin 需要 admin，beforeEach 守卫检查角色层级，侧边栏菜单按角色动态显示/隐藏。

## Key Changes

### Task 1: authStore 角色状态 + 登录/注册页保存角色
- `frontend/src/stores/authStore.ts`: 添加 `role` ref、`userRole` getter、`ROLE_LEVELS` 常量、`hasRole()` 导出函数；`login` 增加 `newRole` 参数；`logout`/`$reset` 清除 role
- `frontend/src/views/Login.vue`: 使用 `authStore.login()` 替代直接 localStorage 操作
- `frontend/src/views/Register.vue`: 同上

### Task 2: 路由 meta 角色守卫 + 侧边栏菜单角色过滤
- `frontend/src/router/index.js`: documents 路由添加 `meta: { requiredRole: "doctor" }`，admin 添加 `meta: { requiredRole: "admin" }`；`beforeEach` 增加角色层级检查
- `frontend/src/layout/MainLayout.vue`: 用 `hasRole(authStore.userRole, ...)` 替代 `isSuperuser`；登出使用 `authStore.logout()`；挂载时从 profile API 同步角色

### Checkpoint: 前端角色感知验证
- 需要用户手动验证菜单可见性和路由守卫行为

## Commits
- `feat(rbac): add role state to authStore, update login/register to store role`
- `feat(rbac): add route meta role guards and role-aware sidebar menu`

## Self-Check: PASSED

key-files:
  created: []
  modified:
    - frontend/src/stores/authStore.ts
    - frontend/src/router/index.js
    - frontend/src/layout/MainLayout.vue
    - frontend/src/views/Login.vue
    - frontend/src/views/Register.vue
