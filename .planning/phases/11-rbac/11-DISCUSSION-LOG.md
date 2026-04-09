# Phase 11: RBAC 角色权限体系 - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-04-09
**Phase:** 11-RBAC 角色权限体系
**Areas discussed:** 角色存储方案, 权限矩阵设计, 旧 JWT 兼容性, 前端角色感知

---

## 角色存储方案

### Q1: 角色如何存储？

| Option | Description | Selected |
|--------|-------------|----------|
| 字段枚举 (推荐) | User 模型加 role CharField(enum)，四值 admin/doctor/student/patient。简单直接，满足固定四角色需求 | ✓ |
| 独立角色表 | 单独建 Role 表 + UserRole 多对多关联，权限细到 action 级。灵活但当前只有4角色过度设计 | |

**User's choice:** 字段枚举
**Notes:** 四个固定角色，不需要额外的表

### Q2: JWT 是否嵌入 role claim？

| Option | Description | Selected |
|--------|-------------|----------|
| 嵌入 JWT (推荐) | 登录时将 role 写入 JWT payload，每次请求从 token 解析角色。省去 DB 查询，但角色变更后旧 token 仍有效（24h TTL 内） | ✓ |
| 不嵌入，查 DB | 保持现状，每次请求从 DB 查角色。角色变更即时生效但每次都查 DB | |

**User's choice:** 嵌入 JWT
**Notes:** 无

### Q3: is_superuser 字段迁移策略

| Option | Description | Selected |
|--------|-------------|----------|
| 平滑迁移 (推荐) | Aerich 加 role 字段默认 patient，data migration 把 is_superuser=True → admin。保留 is_superuser 字段但不再用于业务 | ✓ |
| 直接替换 | 直接删除 is_superuser 字段，用 role 完全替代。简洁但需确保无代码依赖 | |

**User's choice:** 平滑迁移
**Notes:** 无

---

## 权限矩阵设计

### Q4: 权限粒度

| Option | Description | Selected |
|--------|-------------|----------|
| 路由模块级 (推荐) | 每个路由模块整体分配角色，不区分单个端点。简单清晰 | ✓ |
| 单端点级 | 每个单独端点细化权限。灵活但配置多 | |

**User's choice:** 路由模块级
**Notes:** 无

### Q5: 角色关系模型

| Option | Description | Selected |
|--------|-------------|----------|
| 层级包含 (推荐) | admin ⊃ doctor ⊃ student ⊃ patient。高角色自动获得低角色所有权限 | ✓ |
| 独立定义 | 每个角色独立定义可访问路由，不假设层级关系 | |

**User's choice:** 层级包含
**Notes:** 无

### Q6: 各角色模块分配

| Option | Description | Selected |
|--------|-------------|----------|
| 方案 A (推荐) | patient: chat/drugs/graph/user/memories/multimodal; student: 同 patient; doctor: + documents; admin: + admin | ✓ |
| 自定义 | 用户自定义分配方案 | |

**User's choice:** 方案 A
**Notes:** student 与 patient 暂无差异，Phase 14 时加医案检索区分

---

## 旧 JWT 兼容性

### Q7: 旧 JWT 处理方式

| Option | Description | Selected |
|--------|-------------|----------|
| 静默降级 (推荐) | 解析 JWT 时若无 role claim，默认为 patient。旧 token 24h TTL 内自然过期，新 token 自动包含 role | ✓ |
| 强制重登 | 发现旧 JWT 时返回 401 强制重新登录。体验有中断但更干净 | |

**User's choice:** 静默降级
**Notes:** 无

### Q8: 旧 JWT 用户前端角色获取

| Option | Description | Selected |
|--------|-------------|----------|
| 透明处理 (推荐) | deps.py 从 DB 查 role 字段（迁移后默认 patient），前端通过 /user/profile 获取角色信息 | ✓ |
| 显示提示 | 在前端显示提示告知用户角色已更新，建议重新登录 | |

**User's choice:** 透明处理
**Notes:** 无

---

## 前端角色感知

### Q9: 角色状态存储

| Option | Description | Selected |
|--------|-------------|----------|
| 登录时存储 (推荐) | 登录响应返回 role，authStore 存储 role 到 localStorage。省去每个页面调 getProfile() | ✓ |
| 按需查询 | 保持现状，需要时调 getProfile() 获取角色 | |

**User's choice:** 登录时存储
**Notes:** 无

### Q10: 前端菜单调整

| Option | Description | Selected |
|--------|-------------|----------|
| 动态菜单 (推荐) | 侧边栏菜单根据角色层级动态显示/隐藏。patient 看不到"管理后台"和"文档管理" | ✓ |
| 全显示+拦截 | 所有菜单都显示，无权限时点击显示"无权限"提示 | |

**User's choice:** 动态菜单
**Notes:** 无

### Q11: 前端路由守卫

| Option | Description | Selected |
|--------|-------------|----------|
| meta + 守卫 (推荐) | 路由 meta 加 requiredRole 字段，router.beforeEach 守卫检查角色层级。与后端双重保护 | ✓ |
| 仅后端拦截 | 不做前端路由守卫，完全依赖后端 403 | |

**User's choice:** meta + 守卫
**Notes:** 无

---

## Claude's Discretion

- 权限检查依赖函数的具体实现方式（装饰器 vs 依赖注入工厂函数）
- 角色枚举值的 Python 实现形式（StrEnum vs 字符串常量）
- 前端角色层级比较函数的具体实现

## Deferred Ideas

None — discussion stayed within phase scope
