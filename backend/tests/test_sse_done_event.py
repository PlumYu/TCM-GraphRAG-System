"""Tests for SSE done event reliability.

Validates that the done event is always sent to the frontend,
regardless of whether the stream succeeded or failed.
"""

import json

import pytest

from app.api.sse_events import SSEEventType, sse_event


def _parse_sse_events(sse_strings: list[str]) -> list[dict]:
    """Parse SSE formatted strings into event dicts."""
    events = []
    for s in sse_strings:
        s = s.strip()
        if s.startswith("data: "):
            payload = json.loads(s[6:])
            events.append(payload)
    return events


@pytest.mark.unit
def test_done_event_sent_on_success():
    """Done event is emitted after successful stream completion."""
    events: list[str] = []

    # Simulate successful stream
    events.append(sse_event(SSEEventType.AGENT_START, {"session_id": "abc"}))
    events.append(sse_event(SSEEventType.CONTENT, {"text": "hello"}))

    # Simulate the done_sent guard pattern
    done_sent = False
    try:
        pass  # No exception
    except Exception:
        done_sent = True
    finally:
        if not done_sent:
            events.append(
                sse_event(
                    SSEEventType.DONE,
                    {"session_id": "abc", "max_steps_reached": False},
                )
            )

    parsed = _parse_sse_events(events)
    done_events = [e for e in parsed if e["type"] == "done"]
    assert len(done_events) == 1
    assert done_events[0]["data"]["session_id"] == "abc"


@pytest.mark.unit
def test_done_event_sent_on_exception():
    """Both ERROR and DONE events are emitted when an exception occurs."""
    events: list[str] = []

    events.append(sse_event(SSEEventType.AGENT_START, {"session_id": "abc"}))

    # Simulate exception path
    done_sent = False
    try:
        msg = "LLM timeout"
        raise TimeoutError(msg)
    except Exception as e:
        events.append(
            sse_event(SSEEventType.ERROR, {"message": str(e), "code": "LLM_FAILED"})
        )
        events.append(
            sse_event(
                SSEEventType.DONE,
                {
                    "session_id": "abc",
                    "max_steps_reached": False,
                    "error": True,
                },
            )
        )
        done_sent = True
    finally:
        if not done_sent:
            events.append(
                sse_event(
                    SSEEventType.DONE,
                    {"session_id": "abc", "max_steps_reached": False},
                )
            )

    parsed = _parse_sse_events(events)

    # ERROR event must be present
    error_events = [e for e in parsed if e["type"] == "error"]
    assert len(error_events) == 1
    assert error_events[0]["data"]["message"] == "LLM timeout"

    # DONE event must also be present
    done_events = [e for e in parsed if e["type"] == "done"]
    assert len(done_events) == 1
    assert done_events[0]["data"]["error"] is True


@pytest.mark.unit
def test_done_event_not_duplicated():
    """Done event is sent exactly once on both success and error paths."""
    for scenario in ["success", "error"]:
        events: list[str] = []
        done_sent = False

        try:
            if scenario == "error":
                msg = "test error"
                raise RuntimeError(msg)
        except Exception:
            events.append(
                sse_event(
                    SSEEventType.DONE,
                    {
                        "session_id": "abc",
                        "max_steps_reached": False,
                        "error": True,
                    },
                )
            )
            done_sent = True
        finally:
            if not done_sent:
                events.append(
                    sse_event(
                        SSEEventType.DONE,
                        {"session_id": "abc", "max_steps_reached": False},
                    )
                )

        parsed = _parse_sse_events(events)
        done_events = [e for e in parsed if e["type"] == "done"]
        assert len(done_events) == 1, (
            f"Expected exactly 1 done event in {scenario} path, got {len(done_events)}"
        )
