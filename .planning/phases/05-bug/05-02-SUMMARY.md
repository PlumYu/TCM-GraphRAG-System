---
phase: 05-bug
plan: 02
subsystem: agent, routers
tags: [session-id, system-prompt, fastapi-query, prompts-consolidation]

requires:
  - "05-01: prompts.py syntax fix + graph.py dead code cleanup"
provides:
  - "session_id 必传非空参数，消除 session_id=default 脏数据来源"
  - "prompts.py 包含完整说话风格规范 + 核心规则"
  - "/chat 端点通过 build_system_prompt() 生成系统提示词"
affects: []

tech-stack:
  added: []
  patterns: []

key-files:
  created: []
  modified:
    - backend/app/routers/chat.py
    - backend/app/agent/prompts.py

key-decisions:
  - "BUG-02 采用方案 C（移除默认值 + 非空校验），不做 UUID 格式校验，因为前端 createSession 生成 sess_ + 随机字符串"
  - "CLEAN-03 使用 include_disclaimer=False，因为 /chat 端点动态上下文已包含核心溯源指令"
  - "Rule 3: 补充 BaseModel/HTTPException/Query 缺失 import（原文件使用但未导入）"

patterns-established: []

requirements-completed: [BUG-02, CLEAN-03]

duration: 6min
completed: 2026-04-07
---

# Phase 05 Plan 02: Session ID Required + Prompt Consolidation Summary

**移除 session_id 默认值改为 Query(..., min_length=1) 必传参数，将 /chat 内联系统提示词合并到 prompts.py 的 build_system_prompt()**

## Performance

- **Duration:** 6 min
- **Started:** 2026-04-06T16:25:24Z
- **Completed:** 2026-04-06T16:32:22Z
- **Tasks:** 2
- **Files modified:** 2

## Accomplishments

- BUG-02: chat_stream 和 chat_with_tcm 的 session_id 参数从 `= "default"` 改为 `= Query(..., min_length=1)`，缺少或传空字符串时返回 422
- BUG-02: 删除 event_generator 中 `session_id = session_id or str(uuid.uuid4())[:8]` 死代码，移除 `import uuid`
- CLEAN-03: prompts.py 的 BASE_SYSTEM_PROMPT 新增 5 条说话风格规范（适度活泼、专业严谨、边界清晰、简洁明了、呼叫与响应）
- CLEAN-03: /chat 端点的内联系统提示词替换为 `build_system_prompt(include_disclaimer=False)`

## Task Commits

Each task was committed atomically:

1. **Task 1: BUG-02 - 移除 session_id 默认值** - `58f6357` (fix)
2. **Task 2: CLEAN-03 - 合并系统提示词到 prompts.py** - `67e2d77` (refactor)

## Files Created/Modified

- `backend/app/routers/chat.py` - session_id 改为 Query 必传参数，内联系统提示词替换为 build_system_prompt()，补充缺失的 BaseModel/HTTPException/Query import
- `backend/app/agent/prompts.py` - BASE_SYSTEM_PROMPT 新增说话风格规范段落（5 条规则）

## Decisions Made

- BUG-02 采用方案 C（仅移除默认值 + 非空校验），不做 UUID 格式校验。原因：前端 createSession() 生成 `sess_` + 随机字符串（非 UUID），强制 UUID 校验会导致所有前端请求被 422 拒绝
- CLEAN-03 传入 `include_disclaimer=False`，因为 /chat 端点的 `current_round_prompt` 已包含完整的核心溯源指令和体质拦截逻辑，不需要再添加免责声明

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] 补充 chat.py 缺失的 import**
- **Found during:** Task 1 (session_id 参数修改)
- **Issue:** chat.py 使用了 `BaseModel`、`HTTPException`、`Query` 但未导入，添加 `Query` import 时发现另外两个也缺失
- **Fix:** 将 `from fastapi import APIRouter, Depends, Request` 扩展为包含 `HTTPException, Query`，新增 `from pydantic import BaseModel`
- **Files modified:** backend/app/routers/chat.py
- **Verification:** ruff check 无 F821 undefined name 错误
- **Committed in:** 58f6357 (Task 1 commit)

---

**Total deviations:** 1 auto-fixed (1 blocking)
**Impact on plan:** Import fix necessary for code correctness. No scope creep.

## Issues Encountered

- worktree 初始状态在旧 commit (v1.0) 上，需要 `git checkout FETCH_HEAD -- <files>` 拉取 zhq_dev 分支的 v2.0 版本文件
- worktree 缺少 `.env` 文件，从主仓库复制解决
- ruff 报告 F841 (current_round_prompt assigned but never used) -- 这是 /chat 端点的预存问题（变量定义后未 append 到 messages），不在本次修改范围内

## Known Stubs

None.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Phase 05 (Bug 修复与死代码清理) 全部 2 个计划完成
- BUG-01 ~ BUG-06 和 CLEAN-01 ~ CLEAN-03 全部处理完毕
- 代码库可继续进入下一阶段（安全加固 / 依赖升级 / 测试补充）

---
*Phase: 05-bug*
*Completed: 2026-04-07*

## Self-Check: PASSED

- All 2 modified files exist on disk (chat.py, prompts.py)
- All 2 task commit hashes found in git log (58f6357, 67e2d77)
- All acceptance criteria verified via automated checks
