# Phase 6: 安全加固与依赖升级 - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-04-07
**Phase:** 06-安全加固与依赖升级
**Areas discussed:** CORS 白名单策略, 密码策略范围, JWT 库迁移细节, MySQL 5.7→8.4 升级

---

## CORS 白名单策略

| Option | Description | Selected |
|--------|-------------|----------|
| 逗号分隔字符串 | CORS_ORIGINS=http://localhost:5173,http://localhost:3000 — 简单直观 | ✓ |
| JSON 数组 | CORS_ORIGINS=["http://localhost:5173"] — 支持更复杂的值 | |
| You decide | 只写 CORS_ORIGINS，不指定格式 | |

**User's choice:** 逗号分隔字符串
**Notes:** 无

| Option | Description | Selected |
|--------|-------------|----------|
| 开发默认值 | 不设 CORS_ORIGINS 时默认允许 http://localhost:5173 | ✓ |
| 必填无默认 | 不设时 pydantic-settings 报 ValidationError | |

**User's choice:** 开发默认值
**Notes:** 无

| Option | Description | Selected |
|--------|-------------|----------|
| 保留 | 保留 allow_credentials=True — JWT 走 header 无实际影响 | ✓ |
| 关闭 | 改为 False — 当前没用 cookie 认证 | |

**User's choice:** 保留
**Notes:** 无

---

## 密码策略范围

| Option | Description | Selected |
|--------|-------------|----------|
| 仅最小长度 8 位 | Pydantic Field(min_length=8) — 符合 SEC-02 要求 | ✓ |
| 长度 + 基础复杂度 | 8 位 + 至少包含大写/小写/数字其中两种 | |
| 完整复杂度规则 | 8 位 + 必须包含大写/小写/数字/特殊字符 | |

**User's choice:** 仅最小长度 8 位
**Notes:** 无

| Option | Description | Selected |
|--------|-------------|----------|
| 仅后端 | 后端校验，前端显示后端错误信息 | |
| 前后端都加 | 后端 422 + 前端实时提示密码太短 | ✓ |

**User's choice:** 前后端都加
**Notes:** 无

---

## JWT 库迁移细节

| Option | Description | Selected |
|--------|-------------|----------|
| 纯替换不加功能 | 只替换 jose→PyJWT，保持 HS256 + 24h 不变 | |
| 替换 + 可配置过期时间 | 替换库 + 加 ACCESS_TOKEN_EXPIRE_HOURS 环境变量 | ✓ |
| 替换 + Refresh Token | 替换库 + 加 Refresh Token 机制 | (deferred) |

**User's choice:** 替换 + 可配置过期时间
**Notes:** 用户最初选择了"替换 + Refresh Token"，经讨论确认 Refresh Token 是新能力（需要新端点、存储策略、前端逻辑），属于独立 phase 范畴。用户同意先做替换 + 可配置过期，Refresh Token 记入 Deferred Ideas。

---

## MySQL 5.7→8.4 升级

| Option | Description | Selected |
|--------|-------------|----------|
| 直接升级镜像 | 改 docker-compose.yml 镜像版本即可 | ✓ |
| 包含迁移文档 | 写详细的备份→升级→验证→回滚步骤 | |

**User's choice:** 直接升级镜像
**Notes:** 开发环境数据可重建

| Option | Description | Selected |
|--------|-------------|----------|
| 保留 mysql_native_password | 加 --default-authentication-plugin 兼容 asyncmy | ✓ |
| 用 caching_sha2_password | MySQL 8.4 默认，更安全但可能需要调整连接配置 | |

**User's choice:** 保留 mysql_native_password
**Notes:** 确保 Tortoise ORM (asyncmy) 驱动兼容性

---

## Claude's Discretion

- CORS 解析的具体实现方式（Settings 类中 validator 还是 property）
- 前端密码校验的 UI 交互细节
- PyJWT encode/decode API 适配的具体代码写法
- pyproject.toml 中 PyJWT 的版本约束选择

## Deferred Ideas

- **Refresh Token 机制** — 用户提出但属于新认证能力，需要新端点、token 存储策略、前端刷新逻辑
