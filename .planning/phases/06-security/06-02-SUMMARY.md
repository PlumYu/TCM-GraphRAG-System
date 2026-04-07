---
phase: 06-security
plan: 02
subsystem: auth, infra
tags: [pydantic, password-validation, docker, mysql-8.4, port-binding]

requires:
  - phase: 05-ux-reliability
    provides: stable auth routes and frontend views
provides:
  - password min-length 8 validation (backend Pydantic + frontend Vue)
  - all database ports bound to 127.0.0.1
  - MySQL 8.4 with native password authentication
affects: [deployment, docker]

tech-stack:
  added: []
  patterns: [pydantic Field validators for request body constraints]

key-files:
  created: []
  modified:
    - backend/app/routers/auth.py
    - frontend/src/views/Register.vue
    - docker-compose.yml

key-decisions:
  - "Used Pydantic Field(min_length=8) for automatic 422 response on short passwords"
  - "Used --mysql-native-password=ON instead of deprecated --default-authentication-plugin for MySQL 8.4"
  - "Kept MYSQL_ROOT_PASSWORD=root unchanged (dev environment, not production)"

patterns-established:
  - "Pydantic Field constraints for input validation at API boundary"

requirements-completed: [SEC-02, SEC-03, DEP-01]

duration: 8min
completed: 2026-04-07
---

# Phase 06 Plan 02: Password Validation + Docker Security Hardening Summary

**Pydantic Field(min_length=8) 密码校验前后端同步，所有 DB 端口绑定 127.0.0.1，MySQL 5.7 升级到 8.4**

## Performance

- **Duration:** 8 min
- **Tasks:** 2
- **Files modified:** 3

## Accomplishments
- 注册接口通过 Pydantic Field(min_length=8) 自动拒绝短密码并返回 422
- 前端 Register.vue 密码长度阈值从 6 位同步到 8 位
- Docker Compose 所有 6 个端口映射绑定 127.0.0.1，防止外部直连
- MySQL 从 EOL 的 5.7 升级到 8.4，使用 --mysql-native-password=ON 确保驱动兼容

## Task Commits

1. **Task 1: 密码强度校验（后端 + 前端）** - `9df9aa1` (feat)
2. **Task 2: Docker 端口绑定 + MySQL 8.4 升级** - `8cf2d2e` (feat)

## Files Created/Modified
- `backend/app/routers/auth.py` - UserCreate.password 添加 Field(min_length=8)
- `frontend/src/views/Register.vue` - 密码长度阈值 6 -> 8，文案更新
- `docker-compose.yml` - 所有端口绑定 127.0.0.1，MySQL 8.4，--mysql-native-password=ON

## Decisions Made
- 使用 Pydantic Field(min_length=8) 而非手动校验 — 自动返回标准 422 错误
- MySQL 8.4 使用 --mysql-native-password=ON 替代已废弃的 --default-authentication-plugin
- 保留 MYSQL_ROOT_PASSWORD=root（开发环境配置，非生产）

## Deviations from Plan
None - plan executed exactly as written

## Issues Encountered
None

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- 密码校验和端口安全加固完成
- MySQL 升级后需要用户重建容器（`docker-compose down && docker-compose up -d`）

---
*Phase: 06-security*
*Completed: 2026-04-07*

## Self-Check: PASSED

- [x] backend/app/routers/auth.py exists
- [x] frontend/src/views/Register.vue exists
- [x] docker-compose.yml exists
- [x] Commit 9df9aa1 exists
- [x] Commit 8cf2d2e exists
