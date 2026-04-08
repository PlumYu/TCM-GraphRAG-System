# Phase 8: 测试补充 - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-04-08
**Phase:** 08-testing
**Areas discussed:** Agent 集成测试策略, 体质评分测试设计, 会话端点测试方案

---

## Agent 集成测试策略

### Q1: 测试文件组织

| Option | Description | Selected |
|--------|-------------|----------|
| 扩展现有文件 (推荐) | 扩展 test_react_integration.py，新增 SSE 事件流端到端测试用例 | ✓ |
| 新建独立文件 | 新建 test_agent_e2e.py 做完整 SSE 流测试 | |
| Claude 决定 | 你来决定组织方式 | |

**User's choice:** 扩展现有文件
**Notes:** 现有 test_react_integration.py 已覆盖 AGNT-01~04 节点级测试

### Q2: Mock 粒度

| Option | Description | Selected |
|--------|-------------|----------|
| 图级集成 (推荐) | mock LLM + mock 工具，让 LangGraph 图真正编译和执行 | ✓ |
| HTTP 端点级 | mock 到 FastAPI TestClient，验证 SSE 事件流 | |
| 节点函数级（已有） | 只测试单个节点函数的输入输出 | |

**User's choice:** 图级集成
**Notes:** 无

### Q3: Conflict guard 覆盖程度

| Option | Description | Selected |
|--------|-------------|----------|
| 触发检查路径 (推荐) | LLM 回答含药名 + conflicts_checked=False → 路由到 conflict_guard | ✓ |
| 触发 + 跳过两条路径 | 再加 conflicts_checked=True 跳过检查的路径 | |
| 完整冲突流程 | 还需验证实际冲突警告 SSE 事件内容 | |

**User's choice:** 触发检查路径
**Notes:** 跳过路径已在现有测试中覆盖（test_state_guard_allows_after_check）

---

## 体质评分测试设计

### Q1: 测试方式

| Option | Description | Selected |
|--------|-------------|----------|
| 抽取后测试 (推荐) | 将评分逻辑抽取为独立纯函数，再做单元测试 | ✓ |
| 端点级测试 | mock User.save() 和 Depends，测试完整端点 | |
| Claude 决定 | 你来决定 | |

**User's choice:** 抽取后测试
**Notes:** 体质评分逻辑嵌在路由函数内（user.py:28-98），抽取后测试不依赖 FastAPI/DB 且改善代码结构

### Q2: 覆盖范围

| Option | Description | Selected |
|--------|-------------|----------|
| 完整边界值 (推荐) | 9 种体质 × 确诊/倾向/无 + 平和质判定 + 简易模式全覆盖 + 边界值 | ✓ |
| 核心路径 + 关键边界 | 每种模式 2-3 个代表性用例 + 平和质/基本平和边界 | |
| Claude 决定 | 你来决定 | |

**User's choice:** 完整边界值
**Notes:** 无

---

## 会话端点测试方案

### Q1: 测试方式

| Option | Description | Selected |
|--------|-------------|----------|
| 纯 mock ORM (推荐) | mock Tortoise ORM 的 filter/count/delete/save | ✓ |
| 内存 DB 集成测试 | 用 Tortoise 内存数据库（SQLite）跑真实 ORM | |
| Claude 决定 | 你来决定 | |

**User's choice:** 纯 mock ORM
**Notes:** 轻量、快速、CI 友好

### Q2: 权限隔离

| Option | Description | Selected |
|--------|-------------|----------|
| 双用户隔离 (推荐) | 构造 user_A 和 user_B，验证跨用户访问返回 404 | ✓ |
| 单用户正向验证 | 只验证当前用户能访问自己的会话 | |
| Claude 决定 | 你来决定 | |

**User's choice:** 双用户隔离
**Notes:** 无

---

## Claude's Discretion

- SSE 事件序列验证的具体 mock 编排方式
- 体质纯函数的签名和返回值类型设计
- ORM mock 的具体 fixture 实现方式
- 测试用例的具体分数值选择

## Deferred Ideas

None — discussion stayed within phase scope
