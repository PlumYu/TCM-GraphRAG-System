# Phase 4: ReAct Agent + Memory - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in 04-CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-04-02
**Phase:** 04-react-agent-memory
**Areas discussed:** Agent架构、冲突守卫、记忆注入时机、循环防护、Triage处理、max_steps、重复检测粒度、免责声明、Mem0部署、记忆内容

---

## Agent 架构设计

| Option | Description | Selected |
|--------|-------------|----------|
| create_react_agent | LangGraph官方ReAct模板，代码量少，与ALL_TOOLS直接对接 | |
| 自定义 StateGraph | 自定义节点流转，精细控制状态守卫 | ✓ |
| 混合模式 | triage_node前置分流 + ReAct处理医疗意图 | |

**User's choice:** 自定义 StateGraph
**Notes:** 用户选择精细控制节点流转和状态守卫，而非简化模板

---

## 冲突检测守卫

| Option | Description | Selected |
|--------|-------------|----------|
| State Guard 强制拦截 | conflicts_checked bool字段，药物回答未检查无法到达END | ✓ |
| Tool层自动注入 | check_drug_conflicts工具内部注入警告 | |
| 双重机制 | 系统自动调用 + Agent感知 | |

**User's choice:** State Guard 强制拦截
**Notes:** 强制性最高，药物回答必须经过检查

---

## 记忆注入时机

| Option | Description | Selected |
|--------|-------------|----------|
| 会话启动时注入 | 首条消息system prompt注入，后续无需重复 | ✓ |
| 每轮动态加载 | 每轮对话前查询Mem0，支持实时变更 | |
| 按需加载 | 仅查询体质意图时加载 | |

**User's choice:** 会话启动时注入
**Notes:** 与免责声明注入时机一致，减少上下文膨胀

---

## 循环防护机制

| Option | Description | Selected |
|--------|-------------|----------|
| max_steps限制 | ReAct循环最大步数 | ✓ |
| 重复工具调用检测 | 记录已调用工具名和参数，重复时跳过 | ✓ |
| 自纠错graph→vector fallback | 图谱检索空时自动触发vector检索 | ✓ |
| 优雅降级返回部分结果 | 达到max_steps时返回已收集结果 | ✓ |

**User's choice:** 全选（max_steps + 重复检测 + fallback + 优雅降级）
**Notes:** 四重防护确保Agent不会无限循环

---

## Triage_node处理

| Option | Description | Selected |
|--------|-------------|----------|
| 保留triage_node作为前置分流 | 闲聊END，医疗进入ReAct循环 | ✓ |
| 移除triage，Agent自主判断 | Agent自行决定闲聊或工具调用 | |
| 混合triage+Agent内部追问 | triage大分类，Agent内部追问 | |

**User's choice:** Claude discretion — 保留作为前置分流
**Notes:** 用户委托Claude决定，选择保留triage降低Agent复杂度

---

## max_steps数值

| Option | Description | Selected |
|--------|-------------|----------|
| 5步 | 大多数场景足够 | |
| 8步 | 留更多空间给多实体查询 | |
| 可配置 | 通过Settings或请求参数设置 | ✓ |

**User's choice:** 可配置
**Notes:** 默认值5，用户可调整

---

## 重复工具调用检测粒度

| Option | Description | Selected |
|--------|-------------|----------|
| 工具名+参数（精确） | 相同工具名和参数视为重复 | ✓ |
| 仅工具名（宽松） | 相同工具名即视为重复 | |

**User's choice:** 工具名 + 参数（精确）
**Notes:** 防止相同查询重复消耗token

---

## 医疗免责声明注入

| Option | Description | Selected |
|--------|-------------|----------|
| 会话启动注入 | 首条消息system prompt注入 | ✓ |
| 回答末尾附加 | 每次药物建议末尾附加免责文案 | |
| 独立SSE event | Phase5独立推送 | |

**User's choice:** Claude discretion — 会话启动注入
**Notes:** 与记忆注入时机一致，最符合SAFE-02要求

---

## Mem0部署模式

| Option | Description | Selected |
|--------|-------------|----------|
| Mem0 self-hosted (Qdrant) | 复用Phase2 Qdrant容器 | ✓ |
| Mem0 Cloud | 需网络和API Key | |
| MySQL临时存储 | Phase5再迁移 | |

**User's choice:** Mem0 self-hosted + Qdrant backend
**Notes:** "mem0服务能本地部署嘛不然走本地mem0" — 与Phase2基础设施一致

---

## 记忆存储内容

| Option | Description | Selected |
|--------|-------------|----------|
| 体质档案 | 用户体质类型 | ✓ |
| 过敏史 | 过敏和不良反应 | ✓ |
| 用药偏好 | 偏好药材或方剂 | ✓ |
| 历史咨询记录 | 已咨询症状和方案 | ✓ |

**User's choice:** 全选
**Notes:** 四类记忆全部存储

---

## Claude's Discretion Summary

以下决策由Claude根据最佳实践决定：

1. **triage_node** — 保留作为前置分流，降低Agent复杂度，闲聊意图直接END
2. **免责声明** — 会话启动时注入，与记忆注入时机一致
3. **max_steps默认值** — 5步，大多数场景足够

---

*Discussion completed: 2026-04-02*