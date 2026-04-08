"""SSE 测试用 LangGraph 流事件 mock。

提供 mock StreamPart 事件，用于事件映射函数的单元测试。
"""

from unittest.mock import MagicMock

# Mock TaskPayload (tool start)
MOCK_TOOL_CALL_EVENT = {
    "type": "tasks",
    "data": {
        "id": "call_123",
        "name": "search_drug_by_name",
        "input": {"drug_name": "人参"},
        "triggers": [],
    },
}

# Mock TaskResultPayload (tool result - no conflicts)
MOCK_TOOL_RESULT_NO_CONFLICT = {
    "type": "tasks",
    "data": {
        "id": "call_123",
        "name": "search_drug_by_name",
        "error": None,
        "result": {"neo4j_id": 123, "name": "人参"},
    },
}

# Mock check_drug_conflicts result with conflicts
MOCK_CHECK_CONFLICTS_WITH_CONFLICTS = {
    "type": "tasks",
    "data": {
        "id": "call_456",
        "name": "check_drug_conflicts",
        "error": None,
        "result": {
            "output": '{"has_conflicts": true, "conflicts": [{"drugs": ["人参", "藜芦"], "severity": "CRITICAL", "reason": "十八反：人参反藜芦"}], "checked_drugs": ["人参", "藜芦"]}',
        },
    },
}

# Mock check_drug_conflicts result without conflicts
MOCK_CHECK_CONFLICTS_NO_CONFLICTS = {
    "type": "tasks",
    "data": {
        "id": "call_456",
        "name": "check_drug_conflicts",
        "error": None,
        "result": {
            "output": '{"has_conflicts": false, "conflicts": [], "checked_drugs": ["人参"]}',
        },
    },
}

# Mock messages stream part (messages mode yields (message, metadata) tuple)
MOCK_CONTENT_EVENT = {
    "type": "messages",
    "data": (
        MagicMock(content="这是回复内容"),
        {"langgraph_node": "agent"},
    ),
}

# Mock empty content event
MOCK_EMPTY_CONTENT_EVENT = {
    "type": "messages",
    "data": (
        MagicMock(content=""),
        {"langgraph_node": "agent"},
    ),
}

# Mock unknown type event
MOCK_UNKNOWN_TYPE_EVENT = {
    "type": "unknown",
    "data": {},
}

# Mock malformed tool output (invalid JSON)
MOCK_MALFORMED_OUTPUT_EVENT = {
    "type": "tasks",
    "data": {
        "name": "check_drug_conflicts",
        "result": {"output": "not valid json"},
    },
}
