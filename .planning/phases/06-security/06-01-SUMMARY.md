---
phase: 06-security
plan: 01
subsystem: auth, infra
tags: [PyJWT, CORS, pydantic-settings, security-config]

requires:
  - phase: 05-ux-reliability
    provides: stable auth and config infrastructure
provides:
  - CORS whitelist via CORS_ORIGINS env var
  - JWT migration from python-jose to PyJWT
  - configurable token expiry via ACCESS_TOKEN_EXPIRE_HOURS
  - NEO4J_PASSWORD required (no default)
affects: [deployment, auth, config]

tech-stack:
  added: [PyJWT>=2.9.0]
  patterns: [env-driven CORS whitelist with property parser]

key-files:
  created: []
  modified:
    - backend/app/core/config.py
    - backend/app/core/security.py
    - backend/app/deps.py
    - backend/app/main.py
    - backend/pyproject.toml
    - backend/tests/test_config.py
    - backend/.env.example

key-decisions:
  - "Used CORS_ORIGINS as comma-separated string with cors_origins_list property for parsing"
  - "PyJWT>=2.9.0 replaces python-jose — actively maintained, smaller dependency tree"
  - "Removed passlib (unused) — bcrypt imported directly"
  - "Used _env_file=None in tests to isolate from .env file"

patterns-established:
  - "Environment-driven config with property parsers for complex types"

requirements-completed: [SEC-01, SEC-04, SEC-05]

duration: 12min
completed: 2026-04-07
---

# Phase 06 Plan 01: CORS + JWT Migration + Hardcoded Password Removal Summary

**CORS 白名单从环境变量配置、python-jose 迁移到 PyJWT、NEO4J_PASSWORD 硬编码默认值移除**

## Performance

- **Duration:** 12 min
- **Tasks:** 2
- **Files modified:** 7

## Accomplishments
- CORS middleware 从 allow_origins=["*"] 改为 settings.cors_origins_list 环境变量白名单
- JWT 编解码从 python-jose 迁移到 PyJWT，依赖树更小更安全
- NEO4J_PASSWORD 移除硬编码默认值，缺失时 pydantic-settings 自动抛 ValidationError
- Token 过期时间通过 ACCESS_TOKEN_EXPIRE_HOURS 环境变量可配置
- 移除 passlib 冗余依赖（代码直接使用 bcrypt）
- 8 个配置测试全部通过

## Task Commits

1. **Task 1: Config + CORS + JWT 迁移 + 密码移除** - `9150ee7` (feat)
2. **Task 2: 测试更新 + .env.example 同步** - `81f4563` (test)

## Files Created/Modified
- `backend/app/core/config.py` - 新增 CORS_ORIGINS, ACCESS_TOKEN_EXPIRE_HOURS, cors_origins_list; NEO4J_PASSWORD 无默认值
- `backend/app/core/security.py` - jose->PyJWT, 可配置 token 过期
- `backend/app/deps.py` - jose JWTError->jwt InvalidTokenError
- `backend/app/main.py` - CORS 使用 settings.cors_origins_list
- `backend/pyproject.toml` - python-jose->PyJWT, 移除 passlib, 添加 bcrypt
- `backend/tests/test_config.py` - 重写 NEO4j 测试, 新增 CORS/TTL 测试
- `backend/.env.example` - 新增 CORS_ORIGINS 和 ACCESS_TOKEN_EXPIRE_HOURS

## Decisions Made
- CORS_ORIGINS 使用逗号分隔字符串而非 JSON 列表 — 环境变量中更直观
- 测试使用 `_env_file=None` 隔离 .env 文件影响
- 移除 passlib — 代码中只有 `import bcrypt`，passlib 是冗余依赖

## Deviations from Plan
None - plan executed exactly as written

## Issues Encountered
- python-jose 仍可在全局 user site-packages 中导入（与项目 venv 无关，不影响）
- test_config.py 需要 `_env_file=None` 避免 .env 覆盖默认值

## User Setup Required
None - existing .env files already have NEO4J_PASSWORD set.

## Next Phase Readiness
- 安全基础设施配置完成
- 所有配置测试通过

---
*Phase: 06-security*
*Completed: 2026-04-07*
