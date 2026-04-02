# Phase 1: Foundation - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-04-02
**Phase:** 01-foundation
**Areas discussed:** ORM 迁移策略, LLM 抽象层设计, 结构化日志方案, 配置统一范围

---

## ORM 迁移策略

### 迁移工具选择

| Option | Description | Selected |
|--------|-------------|----------|
| Aerich | Tortoise 官方迁移工具，类似 Alembic，支持自动生成迁移文件、回滚、历史版本管理 | ✓ |
| 手动 SQL + init_db | 不用迁移工具，用 Tortoise 的 generate_schemas() 自动建表 | |
| 你来决定 | 根据项目复杂度自行判断 | |

**User's choice:** Aerich（推荐）
**Notes:** —

### 现有数据处理

| Option | Description | Selected |
|--------|-------------|----------|
| 原地映射 | 旧表保留，Tortoise 模型直接指向现有表名和字段名，数据零丢失风险 | ✓ |
| 重建 + 数据迁移 | 重新建表 + 写数据迁移脚本把旧数据搬过去 | |
| 你来决定 | 根据情况自行判断 | |

**User's choice:** 原地映射（推荐）
**Notes:** —

### 切换节奏

| Option | Description | Selected |
|--------|-------------|----------|
| 一次性替换 | 先写完所有 Tortoise 模型，再一次性把所有 router/service 切换过去 | ✓ |
| 逐模型替换 | 按模型逐个切换，风险分散但过程中两套 ORM 共存 | |
| 你来决定 | 根据情况自行判断 | |

**User's choice:** 一次性替换
**Notes:** —

---

## LLM 抽象层设计

### 多模型切换方案

| Option | Description | Selected |
|--------|-------------|----------|
| ChatOpenAI 统一 | 所有模型都通过 OpenAI 兼容接口调用，用 langchain-openai 的 ChatOpenAI 统一封装 | ✓ |
| LiteLLM 代理 | 用 LiteLLM 作中间层，自动处理不同提供商的 API 差异 | |
| 自建 Protocol 抽象 | 自定义 LLMProvider Protocol，每个供应商写一个实现类 | |

**User's choice:** ChatOpenAI 统一（推荐）
**Notes:** Qwen/GLM/DeepSeek 都支持 OpenAI 兼容 API

### Provider 切换粒度

| Option | Description | Selected |
|--------|-------------|----------|
| .env 环境变量 | LLM_PROVIDER=qwen，对应的 base_url/api_key/model_name 在 .env 中 | ✓ |
| 多 Provider 注册表 | 多套 Provider 配置同时存在，API 接口支持指定使用哪个 | |
| 你来决定 | 根据情况自行判断 | |

**User's choice:** .env 环境变量（推荐）
**Notes:** 全局级别，重启服务生效

### 现有 dashscope 调用处理

| Option | Description | Selected |
|--------|-------------|----------|
| 渐进式 | 保留 dashscope 的流式调用，用 langchain-openai 重写非流式调用 | |
| 一次性统一 | 一次性把所有 LLM 调用统一到 ChatOpenAI，清理 dashscope 直接调用 | ✓ |
| 你来决定 | 根据情况自行判断 | |

**User's choice:** 一次性统一（推荐）
**Notes:** —

---

## 结构化日志方案

### 日志库选择

| Option | Description | Selected |
|--------|-------------|----------|
| stdlib logging | Python 标准库，零依赖，用 extra 字段 + JsonFormatter 实现结构化 | ✓ |
| loguru | 第三方库，开箱即用的结构化日志、彩色输出 | |
| structlog | 专为结构化日志设计，支持 Processor 链和 context 绑定 | |

**User's choice:** stdlib logging（推荐）
**Notes:** 符合用户 CLAUDE.md 规范（logger.error("msg", extra={...})）

### 输出格式

| Option | Description | Selected |
|--------|-------------|----------|
| 双模式 | 开发环境 console 输出可读文本，生产环境输出 JSON 行 | ✓ |
| 统一 JSON | 始终输出 JSON，开发时用 jq 等工具解析 | |
| 你来决定 | 根据情况自行判断 | |

**User's choice:** 双模式（推荐）
**Notes:** LOG_FORMAT=json|text 环境变量控制

### print 迁移范围

| Option | Description | Selected |
|--------|-------------|----------|
| 全量替换 | 把所有 print 语句都替换为对应级别的 logger 调用 | ✓ |
| 按文件渐进 | 只替换 Phase 1 改动的文件中的 print | |
| 你来决定 | 根据情况自行判断 | |

**User's choice:** 全量替换（推荐）
**Notes:** 约 20+ 处 emoji print 语句

---

## 配置统一范围

### 配置组织方式

| Option | Description | Selected |
|--------|-------------|----------|
| 单 Settings 类 | 所有配置集中到一个 Settings 类，用嵌套分组 | ✓ |
| 多 Settings 类组合 | 按服务拆分：DatabaseSettings, Neo4jSettings, LLMSettings | |
| 你来决定 | 根据情况自行判断 | |

**User's choice:** 单 Settings 类（推荐）
**Notes:** —

### 前后端范围

| Option | Description | Selected |
|--------|-------------|----------|
| 仅后端 | 只管后端 .env 变量名规范和 Settings 类结构 | ✓ |
| 前后端都管 | 同时规范前后端的配置方式 | |
| 你来决定 | 根据情况自行判断 | |

**User's choice:** 仅后端（推荐）
**Notes:** 前端配置属于 Phase 6 范围

---

## Claude's Discretion

以下细节由 planner/researcher 决定：
- Aerich 初始化和首次迁移的具体命令流程
- ChatOpenAI 流式/非流式调用的统一封装方式
- logging JsonFormatter 的具体实现
- .env 变量命名规范

## Deferred Ideas

None — 讨论保持在 Phase 范围内。

---
*Discussion log generated: 2026-04-02*