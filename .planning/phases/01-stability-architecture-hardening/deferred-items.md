# Deferred Items - Phase 01

## Pre-existing Test Failures (found during 01-02 execution)

### 1. conflict_guard tests use English drug names that don't match Chinese DRUG_LIST
- **Files:** `tests/test_conflict_guard.py`, `tests/test_react_integration.py`
- **Tests:** `test_conflict_guard_blocks_drug_answer_without_check`, `test_state_guard_integration`, `test_state_guard_blocks_without_conflict_check`, `test_multi_entity_query_resolves_via_react`
- **Issue:** Tests use English text ("Ren shen and Huang qi") but DRUG_LIST contains Chinese characters ("人参", "黄芪"). Drug detection always returns False.
- **Fix:** Use Chinese drug names in test messages.

### 2. update_state_after_tools always returns tool_call_history
- **File:** `tests/test_conflict_guard.py`
- **Tests:** `test_update_state_marks_conflicts_checked`, `test_update_state_no_change_for_other_tools`
- **Issue:** Tests expect `{}` or partial dict but function always returns `{"tool_call_history": [...]}`.
- **Fix:** Update assertions to expect `tool_call_history` in result.

### 3. memory_service add_memory TTL tests check wrong call_args
- **File:** `tests/test_memory_service.py`
- **Tests:** `test_add_memory_constitution_forever`, `test_add_memory_symptom_30_days`
- **Issue:** Tests check `call_args.kwargs.get("expires_at")` but `add_memory` passes `expires_at` inside `metadata`, not as a top-level kwarg.
- **Fix:** Check `metadata["expires_at"]` instead.

### 4. prompts.py has syntax error
- **File:** `app/agent/prompts.py` (line 125)
- **Issue:** Escaped quotes `\"、\"` should be regular quotes.
- **Impact:** `tests/test_safety_constraints.py` cannot import this module.
