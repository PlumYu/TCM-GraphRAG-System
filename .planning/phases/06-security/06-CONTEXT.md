# Phase 6: 安全加固与依赖升级 - Context

**Gathered:** 2026-04-07
**Status:** Ready for planning

<domain>
## Phase Boundary

消除安全隐患并将关键依赖升级到受支持版本。覆盖 6 个需求：SEC-01（CORS 白名单）、SEC-02（密码强度）、SEC-03（端口绑定）、SEC-04（JWT 库替换）、SEC-05（硬编码密码移除）、DEP-01（MySQL 升级）。

不包含新的认证功能（如 Refresh Token）或新用户功能。

</domain>

<decisions>
## Implementation Decisions

### CORS 白名单 (SEC-01)
- **D-01:** `CORS_ORIGINS` 环境变量使用逗号分隔字符串格式（如 `CORS_ORIGINS=http://localhost:5173,http://localhost:3000`），config.py 中解析为 list。
- **D-02:** 未配置 `CORS_ORIGINS` 时默认值为 `http://localhost:5173`（开发开箱即用）。
- **D-03:** 保留 `allow_credentials=True`（当前 JWT 走 Authorization header，无实际影响但保留兼容性）。

### 密码强度校验 (SEC-02)
- **D-04:** 仅校验最小长度 8 位，不加复杂度规则（大小写/数字/特殊字符）。后端使用 Pydantic `Field(min_length=8)`。
- **D-05:** 前后端都加校验 — 后端 422 返回明确错误信息，前端注册页实时提示密码太短。

### 数据库端口绑定 (SEC-03)
- **D-06:** docker-compose.yml 所有数据库端口从 `PORT:PORT` 改为 `127.0.0.1:PORT:PORT`，外部网络无法直连。

### JWT 库迁移 (SEC-04)
- **D-07:** `python-jose` 替换为 `PyJWT`：修改 `security.py`（encode/decode）和 `deps.py`（decode + JWTError）。保持 HS256 算法不变。
- **D-08:** 同时将 token 过期时间从硬编码 24h 改为可配置的 `ACCESS_TOKEN_EXPIRE_HOURS` 环境变量（默认 24）。
- **D-09:** `python-jose[cryptography]` 从 pyproject.toml 移除，替换为 `PyJWT`。

### 硬编码密码移除 (SEC-05)
- **D-10:** `config.py` 中 `NEO4J_PASSWORD` 移除默认值 `"tcm_password_123"`，改为必填字段。缺失时 pydantic-settings 抛 `ValidationError`。
- **D-11:** docker-compose.yml 中的密码保持不变（示例文件，不是生产配置）。

### MySQL 升级 (DEP-01)
- **D-12:** docker-compose.yml 中 `image: mysql:5.7` 改为 `image: mysql:8.4`。
- **D-13:** 加 `--default-authentication-plugin=mysql_native_password` 到 MySQL command，确保 asyncmy 驱动兼容。
- **D-14:** 不写数据迁移文档，开发环境数据可通过 `init_db_data.py` 脚本重建。

### Claude's Discretion
- CORS 解析的具体实现方式（Settings 类中 validator 还是 property）
- 前端密码校验的 UI 交互细节（内联提示 vs Element Plus 表单规则）
- PyJWT encode/decode API 适配的具体代码写法
- pyproject.toml 中 PyJWT 的版本约束选择

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### 安全修复
- `.planning/codebase/CONCERNS.md` — Security Considerations 章节：CORS、密码、端口、JWT 问题详述
- `.planning/REQUIREMENTS.md` — SEC-01 ~ SEC-05、DEP-01 需求定义

### 核心文件
- `backend/app/main.py` — SEC-01 (CORS middleware, line 187-193)
- `backend/app/core/config.py` — SEC-01 (CORS_ORIGINS 新字段)、SEC-05 (NEO4J_PASSWORD 默认值 line 20)、D-08 (ACCESS_TOKEN_EXPIRE_HOURS 新字段)
- `backend/app/core/security.py` — SEC-04 (jose→PyJWT, line 7)、D-08 (token 过期时间 line 34-35)
- `backend/app/deps.py` — SEC-04 (jose→PyJWT, line 6)
- `backend/app/routers/auth.py` — SEC-02 (password Field, line 19)
- `docker-compose.yml` — SEC-03 (端口绑定 line 10, 25-26, 39-40, 50)、DEP-01 (MySQL 镜像 line 6)
- `backend/pyproject.toml` — SEC-04 (python-jose→PyJWT 依赖替换)

### 前端文件
- `frontend/src/views/Register.vue` 或相关注册组件 — SEC-02 (前端密码校验)

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `pydantic-settings` 的 `SettingsConfigDict` 已配置 `env_file=".env"` — 新增环境变量只需在 Settings 类加字段
- Element Plus 表单组件已在前端使用 — 密码校验可复用 el-form 的 rules 验证机制
- `bcrypt` 已独立使用（不依赖 passlib） — JWT 库替换不影响密码哈希

### Established Patterns
- config.py Settings 类：必填字段无默认值（如 `DB_HOST: str`），可选字段有默认值（如 `QDRANT_HOST: str = "localhost"`）
- FastAPI 依赖注入通过 `app.state` + `deps.py` 辅助函数 — JWT 修改只涉及 `deps.py` 中的 decode 调用
- docker-compose.yml 使用 `command:` 行传递 MySQL 启动参数

### Integration Points
- `security.py` 和 `deps.py` 是 JWT 修改的两个文件 — 都 import `jose`
- `main.py` 的 CORS middleware 是唯一的修改点
- docker-compose.yml 的 ports 和 image 字段修改不影响任何 Python 代码

</code_context>

<specifics>
## Specific Ideas

No specific requirements — open to standard approaches

</specifics>

<deferred>
## Deferred Ideas

- **Refresh Token 机制** — 用户提出但属于新认证能力，需要新端点、token 存储策略（Redis/DB）、前端刷新逻辑，建议独立 phase 实现

</deferred>

---

*Phase: 06-security*
*Context gathered: 2026-04-07*
