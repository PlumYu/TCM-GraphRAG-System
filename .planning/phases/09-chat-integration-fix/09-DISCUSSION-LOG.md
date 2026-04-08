# Phase 9: chat.py 集成修复与非流式端点清理 - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-04-08
**Phase:** 09-chat-integration-fix
**Areas discussed:** initial_state 字段补齐策略, 非流式端点移除范围, ORM 默认值迁移方式, ruff F841 清理范围

---

## initial_state 字段补齐策略

### Q1: user_id 如何填充到 initial_state？

| Option | Description | Selected |
|--------|-------------|----------|
| 用 current_user.id 填充 | chat_stream 已有 current_user，直接用 current_user.id 填充 initial_state["user_id"] | ✓ |
| 节点内部获取 | 让 triage_node 或 agent_node 自己从上下文获取 user_id | |

**User's choice:** 用 current_user.id 填充
**Notes:** 直接在 chat_stream 函数中构造 initial_state 时填入

### Q2: metrics 字段的初始值

| Option | Description | Selected |
|--------|-------------|----------|
| 空 MetricsAccumulator 初始化 | metrics: {"token_usage": [], "latency_ms": {}} — 空累加器 | ✓ |
| You decide | Claude 决定具体初始结构 | |

**User's choice:** You decide → Claude 选择空 MetricsAccumulator 初始化
**Notes:** 无额外要求

### Q3: model_tier 默认值

| Option | Description | Selected |
|--------|-------------|----------|
| 默认 "heavy"，triage 可降级 | 初始给 "heavy"，triage_node 根据意图分流可能降级为 "light" | ✓ |
| 空字符串，triage 必填 | 初始给空字符串，triage_node 必须赋值 | |

**User's choice:** 默认 "heavy"，triage 可降级
**Notes:** 无

---

## 非流式端点移除范围

### Q1: 非流式端点 POST /api/chat 的移除方式

| Option | Description | Selected |
|--------|-------------|----------|
| 直接删除，不保留兼容 | chat.py:160-287 整个函数 + call_qwen_multi_turn 导入全部删除 | ✓ |
| 保留为 410 废弃接口 | 保留端点但返回 410 Gone，提示客户端迁移到 /chat/stream | |

**User's choice:** 直接删除，不保留兼容
**Notes:** 前端已全部使用 /chat/stream，无调用方

### Q2: 移除范围

| Option | Description | Selected |
|--------|-------------|----------|
| 仅 GAP-02 范围 | 仅移除 chat.py 内部的函数、导入、变量 | |
| GAP-02 + 全局引用清理 | 连带检查前端 API 封装、测试文件中是否有对此端点的引用 | ✓ |

**User's choice:** GAP-02 + 全局引用清理
**Notes:** 确保无残留引用

---

## ORM 默认值迁移方式

### Q1: session_id default="default" 移除后的迁移策略

| Option | Description | Selected |
|--------|-------------|----------|
| 仅改代码，不做数据库迁移 | 直接改 history.py，旧数据不动 | |
| 代码 + Aerich 数据库迁移 | 改代码 + 生成 Aerich 迁移脚本 ALTER TABLE | ✓ |
| 代码 + 数据清洗 + 迁移 | 改代码 + 更新旧数据 + 迁移 | |

**User's choice:** 代码 + Aerich 数据库迁移
**Notes:** 用户明确覆盖 REQUIREMENTS.md 中 Aerich v3.0 Out of Scope 限制。经确认后执行。

---

## ruff F841 清理范围

### Q1: F841 未使用变量清理范围

| Option | Description | Selected |
|--------|-------------|----------|
| 仅 GAP-02 相关的 F841 | 仅清理非流式端点移除后残留的警告 | |
| 整个 chat.py 全量清理 | 对 chat.py 跑 ruff check | |
| 全局 backend/ F841 清理 | 对整个 backend/ 目录跑 ruff check，确保全局无 F841 | ✓ |

**User's choice:** 全局 backend/ F841 清理
**Notes:** 成功标准要求 "ruff check 无 F841 未使用变量警告"

---

## Claude's Discretion

- Aerich 迁移脚本的具体配置和执行步骤
- 全局引用清理时发现的额外死代码处理方式
- F841 清理中涉及非 chat.py 文件的具体修复方式

## Deferred Ideas

None — discussion stayed within phase scope
