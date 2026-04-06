---
phase: 05-bug
plan: 01
subsystem: agent, testing
tags: [prompts, graph, conflict-guard, memory-service, syntax-fix, dead-code]

requires: []
provides:
  - "prompts.py 模块可正常导入（format_memory_notification 语法修复）"
  - "graph.py 无死代码（route_triage_react 已删除）"
  - "test_conflict_guard.py 12 个测试全部通过"
  - "test_memory_service.py 13 个测试全部通过"
affects: [05-02]

tech-stack:
  added: []
  patterns: []

key-files:
  created: []
  modified:
    - backend/app/agent/prompts.py
    - backend/app/agent/graph.py
    - backend/tests/test_conflict_guard.py
    - backend/tests/test_memory_service.py

key-decisions:
  - "BUG-01 (SSE done 事件) 和 CLEAN-02 (VectorService 双重实例化) 在 v2.0 已修复，无需代码修改，仅需验证确认"

patterns-established: []

requirements-completed: [BUG-01, BUG-03, BUG-04, BUG-05, BUG-06, CLEAN-01, CLEAN-02]

duration: 4min
completed: 2026-04-07
---

# Phase 05 Plan 01: Bug Fix and Dead Code Cleanup Summary

**修复 prompts.py 转义引号语法错误、清理 graph.py 死函数 route_triage_react、修正 6 个测试断言使全部 25 个测试通过**

## Performance

- **Duration:** 4 min
- **Started:** 2026-04-06T16:15:35Z
- **Completed:** 2026-04-06T16:19:43Z
- **Tasks:** 3
- **Files modified:** 4

## Accomplishments

- BUG-06: prompts.py L125 转义引号语法错误修复，模块可正常导入
- CLEAN-01: graph.py 中未被调用的 route_triage_react 死函数已删除
- BUG-03: test_conflict_guard.py 中 2 个测试的英文药名改为中文（人参和黄芪）
- BUG-04: test_conflict_guard.py 中 2 个测试的严格相等断言改为字段级检查
- BUG-05: test_memory_service.py 中 2 个测试的 call_args 路径修正（从 kwargs 顶层改为 metadata 字典内）
- BUG-01/CLEAN-02: 确认 v2.0 已修复，无需额外代码修改

## Task Commits

Each task was committed atomically:

1. **Task 1: 修复 prompts.py 语法错误 + 清理 graph.py 死函数** - `14ab8ec` (fix)
2. **Task 2: 修复 test_conflict_guard.py 中 4 个失败测试** - `1923ddd` (fix)
3. **Task 3: 修复 test_memory_service.py 中 2 个失败测试** - `e669ac4` (fix)

## Files Created/Modified

- `backend/app/agent/prompts.py` - 修复 format_memory_notification 中 L125 的转义引号语法错误
- `backend/app/agent/graph.py` - 删除 route_triage_react 死函数（3 行）
- `backend/tests/test_conflict_guard.py` - 英文药名改中文 + 断言改为字段级检查
- `backend/tests/test_memory_service.py` - expires_at 断言路径从 kwargs 顶层改为 metadata 字典内

## Decisions Made

- BUG-01 (SSE done 事件) 和 CLEAN-02 (VectorService 双重实例化) 在 v2.0 D-01 中已修复，验证确认后直接标记完成，无需代码修改

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

- worktree 初始状态在旧 commit 上，需要 `git checkout zhq_dev -- .` 拉取最新文件
- worktree 缺少 `.env` 文件导致 pytest conftest 加载失败，从主仓库复制 `.env` 解决
- ruff check 报告 prompts.py 中 2 个 E501 行过长错误，但均为预存问题（docstring 中的中文内容），不在本次修改范围

## Known Stubs

None.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- 代码库基线测试状态已恢复，所有 25 个相关测试通过
- 05-02 计划（session_id 修复、Legacy 死代码清理等）可以继续执行

---
*Phase: 05-bug*
*Completed: 2026-04-07*

## Self-Check: PASSED

- All 4 modified files exist on disk
- All 3 task commit hashes found in git log (14ab8ec, 1923ddd, e669ac4)
- All 25 tests pass (12 conflict_guard + 13 memory_service)
