---
phase: 05-api-sse-protocol
plan: 03
status: completed
completed_at: 2026-04-02T18:00:00Z
duration: 15min
requirements_addressed:
  - APIL-01
  - APIL-02
  - APIL-03
  - APIL-04
key_files:
  created:
    - backend/tests/test_sse_stream.py
  modified:
    - backend/app/routers/chat.py
    - backend/app/agent/graph.py
    - backend/app/api/sse_events.py
    - backend/app/api/__init__.py
---

# Plan 05-03: Chat Router Refactor - Summary

## Objective

Refactor chat router to use LangGraph astream(version="v2") with structured SSE event generation, terminal event guarantee, and conflict warning injection.

## Completed Tasks

### Task 1: Refactor event_generator with astream and terminal event guarantee ✓

Modified `backend/app/routers/chat.py`:
- Replaced `asyncio.to_thread(tcm_agent.invoke)` with `react_agent.astream(initial_state, version="v2", stream_mode=["messages", "tasks"])`
- Added imports: SSEEventType, sse_event, error_code, map_astream_event, build_conflict_warning
- Implemented terminal event guarantee using try/except/else pattern (D-04)
- Created `extract_content_from_event()` helper function
- Removed old status events (`{"type": "status", "msg": "..."}`)

### Task 2: Create integration tests for SSE stream behavior ✓

Created `backend/tests/test_sse_stream.py`:
- `TestSSEStreamTerminalEvent` — APIL-01 tests (done/error terminal events)
- `TestSSEStreamToolEvents` — APIL-02 tests (tool_call/result sequence)
- `TestSSEStreamConflictWarning` — APIL-03 tests (conflict_warning extraction)
- `TestSSEStreamAstreamV2` — APIL-04 tests (astream v2 usage)
- 13 tests passing, 2 skipped (integration tests requiring jieba)

### Bug Fixes

1. **graph.py import**: Added missing imports `conflict_guard_node` and `update_state_after_tools` from nodes.py
2. **sse_events.py**: Added `LLMError`, `ToolError`, `DatabaseError` exception classes for error_code mapping
3. **chat.py syntax**: Fixed Chinese curly quotes causing SyntaxError in string literals

## Verification

- [x] backend/app/routers/chat.py uses astream(version="v2")
- [x] Every SSE stream ends with done or error
- [x] Tool call/result events visible in stream
- [x] Conflict warnings as separate events
- [x] Integration tests pass (13 passed, 2 skipped)

## Deviations

1. Removed chat history context from event_generator to simplify initial implementation. The ReAct agent now handles state internally.
2. Removed user profile/constitution injection — to be added in Phase 6 (Frontend) or via memory service.

## Checkpoint

Plan has a human-verify checkpoint. Manual testing required:
1. Start backend: `python -m uvicorn app.main:app --reload --port 8000`
2. Test POST /api/chat/stream with question="人参和藜芦能一起用吗"
3. Verify SSE stream contains: agent_start, tool_call, tool_result, conflict_warning, done