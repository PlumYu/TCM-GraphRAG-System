# Phase 11: RBAC 角色权限体系 - Context

**Gathered:** 2026-04-09
**Status:** Ready for planning

<domain>
## Phase Boundary

建立管理员/医师/学生/患者四角色权限体系，为后续所有角色限定功能（问诊、医案录入、管理后台）奠定基础。

涵盖：角色存储、JWT 角色声明、权限矩阵、前端角色感知（菜单+路由守卫）、旧数据迁移。
不涵盖：用户管理 CRUD（Phase 14）、使用统计（Phase 14）、医案权限细分（Phase 14）。

</domain>

<decisions>
## Implementation Decisions

### 角色存储
- **D-01:** User 模型新增 `role` CharField，枚举四值：`admin` / `doctor` / `student` / `patient`，默认 `patient`
- **D-02:** JWT payload 嵌入 `role` claim，`create_access_token` 增加 role 参数。每次请求从 token 解析角色，不再查 DB 获取角色
- **D-03:** 平滑迁移 — Aerich 加 role 字段默认 patient，data migration 将 `is_superuser=True` 的用户设为 admin。保留 `is_superuser` 字段但不再用于业务逻辑

### 权限矩阵
- **D-04:** 权限粒度为路由模块级（每个 router 整体分配角色要求）
- **D-05:** 四角色层级包含关系：`admin ⊃ doctor ⊃ student ⊃ patient`。高角色自动获得低角色的所有权限
- **D-06:** 权限分配：
  - `patient`: chat / drugs / graph / user / memories / multimodal
  - `student`: 同 patient（Phase 14 时加医案检索权限）
  - `doctor`: + documents（文档管理）
  - `admin`: + admin（后台管理）

### 旧 JWT 兼容
- **D-07:** 旧 JWT（无 role claim）静默降级为 patient 角色，24h TTL 自然过期后新 token 含 role。不强制重新登录
- **D-08:** 旧 JWT 用户首次访问时，deps.py 从 DB 查 role 字段（迁移后默认 patient），前端通过 /user/profile 获取角色信息，透明处理

### 前端角色感知
- **D-09:** 登录响应返回 role 字段，authStore 存储 role 到 localStorage，提供 `userRole` getter
- **D-10:** MainLayout 侧边栏菜单根据角色层级动态显示/隐藏菜单项（v-if 判断角色层级）
- **D-11:** 路由 meta 加 `requiredRole` 字段，`router.beforeEach` 守卫检查用户角色是否满足层级要求。无权限时重定向首页

### Claude's Discretion
- 权限检查依赖函数的具体实现方式（装饰器 vs 依赖注入工厂函数）
- 角色枚举值的 Python 实现形式（StrEnum vs 字符串常量）
- 前端角色层级比较函数的具体实现

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### 后端认证
- `backend/app/core/security.py` — JWT 生成逻辑，需扩展加入 role claim
- `backend/app/deps.py` — `get_current_user` + `get_superuser` 依赖链，需扩展为 `require_role()` 工厂
- `backend/app/routers/auth.py` — 注册/登录端点，需修改登录响应包含 role
- `backend/app/models/user.py` — User 模型，需加 role 字段

### 后端路由守卫
- `backend/app/routers/admin.py` — 现有 get_superuser 用法，需迁移到 require_role("admin")
- `backend/app/routers/documents.py` — 需加 require_role("doctor") 守卫
- `backend/app/main.py` — 路由注册入口

### 前端认证
- `frontend/src/stores/authStore.ts` — 需加 role 状态和 getter
- `frontend/src/router/index.js` — 需加 meta.requiredRole + beforeEach 角色检查
- `frontend/src/layout/` — MainLayout 侧边栏菜单需按角色过滤

### 需求定义
- `.planning/REQUIREMENTS.md` §AUTH-01, AUTH-02 — RBAC 需求定义
- `.planning/ROADMAP.md` §Phase 11 — Success Criteria 定义

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `deps.py::get_current_user` — JWT 解析 + DB 查用户基础链，保持不变
- `deps.py::get_superuser` — 权限检查模板，扩展为通用 `require_role()` 工厂函数
- `security.py::create_access_token` — JWT 生成，扩展 payload 加 role
- `models/mixins.py::TimestampMixin, SoftDeleteMixin` — 模型 mixin（如果需要新表）
- `authStore.ts` 的 localStorage 持久化模式 — 扩展存储 role

### Established Patterns
- 依赖注入模式：`Depends(get_current_user)` → `Depends(get_superuser)` 链式依赖
- 服务注册表：`register_services()` / `get_service()` DI 模式
- Aerich 数据库迁移：`backend/migrations/` 下管理
- 前端路由守卫：`router.beforeEach` 检查 token

### Integration Points
- `main.py` 路由注册处 — 各 router 的 `dependencies` 参数可全局注入角色检查
- `Token` schema（auth.py 登录响应）— 扩展加 role 字段
- `/api/user/profile` 端点 — 返回值需包含 role
- MainLayout 侧边栏导航配置 — 菜单项需加角色要求标记

</code_context>

<specifics>
## Specific Ideas

- 层级包含用数字比较最简单：patient=0, student=1, doctor=2, admin=3，`user_level >= required_level` 即可
- `require_role()` 工厂函数返回 FastAPI Depends，类似现有 `get_superuser` 但参数化
- 前端侧边栏菜单项配置加 `minRole` 字段，统一用角色层级比较函数过滤

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 11-rbac*
*Context gathered: 2026-04-09*
