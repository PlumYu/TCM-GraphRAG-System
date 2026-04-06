---
phase: 03-knowledge-management-pipeline
plan: 03
subsystem: api
tags: [fastapi, admin, crud, neo4j, qdrant, tortoise-orm, superuser]

# Dependency graph
requires:
  - phase: 03-01
    provides: Drug model, VectorService, GraphService
provides:
  - Drug CRUD admin API at /api/admin
  - DrugManagementService with three-database sync
  - Superuser access control via get_superuser dependency
affects: [03-04, 03-05]

# Tech tracking
tech-stack:
  added: []
  patterns: [Three-database sync with sync_status tracking, superuser-only access guard]

key-files:
  created:
    - backend/app/routers/admin.py
    - backend/app/services/drug_management_service.py
    - backend/app/schemas/admin.py
    - backend/tests/test_admin_router.py
  modified:
    - backend/app/deps.py
    - backend/app/main.py

key-decisions:
  - "Qdrant 删除优先于 MySQL 删除，防止孤立向量"
  - "sync_status 追踪部分失败（neo4j_failed / qdrant_failed / partial）"
  - "DrugManagementService 通过构造函数注入依赖，在 lifespan 中初始化"

patterns-established:
  - "三库同步模式：MySQL -> Neo4j -> Qdrant，每步 try/except 独立追踪"
  - "超级用户守卫：get_superuser 依赖注入，非管理员返回 403"

requirements-completed: [KNOW-04]

# Metrics
duration: ~15min
completed: 2026-04-05
---

# Phase 3 Plan 3: Drug CRUD Admin API Summary

**超级用户专属中药 CRUD API，支持 MySQL + Neo4j + Qdrant 三库同步，含同步状态追踪**

## Performance

- **Duration:** ~15 min
- **Completed:** 2026-04-05
- **Tasks:** 2
- **Files modified:** 6

## Accomplishments
- DrugManagementService：三库同步的 create/update/delete，sync_status 暴露部分失败
- Admin 路由：POST/PUT/DELETE/GET /api/admin/drugs，全部需要超级用户权限
- DrugCreateRequest/DrugUpdateRequest/DrugAdminOut Pydantic 模型
- get_drug_management_service + get_superuser 依赖注入辅助函数
- DrugManagementService 在 main.py lifespan 中初始化并注册到 service registry
- 9 个单元测试全部通过

## Files Created/Modified
- `backend/app/services/drug_management_service.py` — 三库中药 CRUD 服务
- `backend/app/schemas/admin.py` — 管理后台请求/响应模型
- `backend/app/routers/admin.py` — 管理后台路由（4 个端点）
- `backend/app/deps.py` — 新增 get_drug_management_service + get_superuser
- `backend/app/main.py` — 注册 DrugManagementService + admin 路由
- `backend/tests/test_admin_router.py` — 9 个测试覆盖权限校验、CRUD、分页

## Decisions Made
- 删除顺序：Qdrant -> Neo4j -> MySQL，防止孤立向量
- Neo4j 使用 MERGE 而非 CREATE，支持幂等操作
- 更新时只修改非 None 字段，支持部分更新
- sync_status 区分 synced/neo4j_failed/qdrant_failed/partial 四种状态

## Deviations from Plan

无 — 按计划执行。

## Issues Encountered
- ruff formatter 会删除顶层未使用的 import，DrugManagementService 改为在函数内部延迟导入解决

## Next Phase Readiness
- Admin API 可供前端 Admin.vue 页面集成（Plan 04）
- 所有端点遵循现有认证模式（JWT + 超级用户校验）

---
*Phase: 03-knowledge-management-pipeline*
*Completed: 2026-04-05*
