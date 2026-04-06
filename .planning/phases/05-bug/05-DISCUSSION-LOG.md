# Phase 5: Bug 修复与死代码清理 - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-04-06
**Phase:** 05-Bug 修复与死代码清理
**Areas discussed:** 已修复需求处理, session_id 修复策略, 测试修复方案, 提示词统一策略

---

## 已修复需求处理

| Option | Description | Selected |
|--------|-------------|----------|
| 标记完成 + 清理残留 | 直接标记 BUG-01/CLEAN-01/CLEAN-02 完成，顺带清理 route_triage_react 残留 | ✓ |
| 完全跳过 | 不做任何额外工作，route_triage_react 留着 | |
| 补写回归测试 | 为这三项写专门的回归测试 | |

**User's choice:** 标记完成 + 清理残留（推荐）
**Notes:** 代码探查确认三项在 v2.0 已实际解决。route_triage_react 是无用一行函数，顺带清理无风险。

---

## session_id 修复策略

### 处理方式

| Option | Description | Selected |
|--------|-------------|----------|
| 强制 UUID + 422 拒绝 | 后端不提供默认值，非 UUID 返回 422 | ✓ |
| 后端自动生成 UUID | 保留可选，后端自动生成并通过 SSE 返回 | |

**User's choice:** 强制 UUID + 422 拒绝（推荐）

### 修复范围

| Option | Description | Selected |
|--------|-------------|----------|
| 只修后端 | 前端已有 UUID 生成逻辑，只改后端 | ✓ |
| 前后端一起改 | 同时检查前端所有调用路径 | |

**User's choice:** 只修后端（推荐）
**Notes:** 前端 chatStore.ts 已有 UUID 生成逻辑，假设行为正确。

---

## 测试修复方案

### 修复方法

| Option | Description | Selected |
|--------|-------------|----------|
| 先跑测试再修 | 先跑 pytest 看实际失败，根据错误信息修复 | ✓ |
| 直接修复已知问题 | 根据代码分析直接修复已知问题点 | |

**User's choice:** 先跑测试再修（推荐）

### BUG-06 验证方式

| Option | Description | Selected |
|--------|-------------|----------|
| 修 bug + 语法验证 | 修复后只验证 import 不报错，不写测试文件 | ✓ |
| 修 bug + 写基础测试 | 同时创建 test_prompts.py | |

**User's choice:** 修 bug + 语法验证（推荐）
**Notes:** test_prompts.py 属于 Phase 8 (测试补充) 范畴。

---

## 提示词统一策略

### 统一程度

| Option | Description | Selected |
|--------|-------------|----------|
| 统一到 prompts.py | 所有端点调用共享函数，/chat/stream 也注入 | ✓ |
| 只提取不统一 | 只把 /chat 内联提示词提取，/chat/stream 保持无提示词 | |

**User's choice:** 统一到 prompts.py（推荐）

### 人设基准

| Option | Description | Selected |
|--------|-------------|----------|
| 以 prompts.py 现有人设为准 | 「16岁中医世家小师妹」人设，/chat 简略版规则合并进去 | ✓ |
| Claude 决定融合方式 | 两个版本掺选融合，planner 决定 | |

**User's choice:** 以 prompts.py 现有人设为准（推荐）

---

## Claude's Discretion

- CLEAN-01 残留清理的具体方式
- BUG-03~06 修复的具体技术细节
- prompts.py 规则合并的具体措辞

## Deferred Ideas

None — discussion stayed within phase scope
