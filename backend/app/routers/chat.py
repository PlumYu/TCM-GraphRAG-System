"""Chat router for AI conversations and streaming responses."""

import json
import logging

import anyio
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from tortoise.functions import Max

from app.agent.graph import build_react_agent_graph
from app.agent.state import AgentState
from app.api.event_mapper import build_conflict_warning, map_astream_event
from app.api.sse_events import SSEEventType, error_code, sse_event
from app.deps import get_current_user
from app.models.history import ChatHistory
from app.models.user import User

logger = logging.getLogger(__name__)
react_agent = build_react_agent_graph()

router = APIRouter()


@router.post("/chat/stream")
async def chat_stream(
    request: Request,
    question: str,
    session_id: str = Query(..., min_length=1),
    current_user: User = Depends(get_current_user),
):
    """TCM streaming chat endpoint with Agent reasoning."""
    # --- 1. Save user message and AI placeholder ---
    user_msg = ChatHistory(
        user_id=current_user.id, session_id=session_id, role="user", content=question
    )
    await user_msg.save()

    ai_msg = ChatHistory(
        user_id=current_user.id, session_id=session_id, role="ai", content="正在思考..."
    )
    await ai_msg.save()

    # --- 2. Streaming response generator ---
    def extract_content_from_event(sse_str: str) -> str:
        """Extract text content from content SSE event."""
        try:
            data_json = sse_str.replace("data: ", "").strip()
            payload = json.loads(data_json)
            if payload.get("type") == "content":
                return payload.get("data", {}).get("text", "")
        except Exception:
            pass
        return ""

    async def event_generator():
        """SSE event generator with astream(version='v2') and terminal guarantee."""
        full_answer = ""

        # Emit agent_start
        yield sse_event(SSEEventType.AGENT_START, {"session_id": session_id})

        try:
            # Build initial state for ReAct agent
            initial_state: AgentState = {
                "messages": [{"role": "user", "content": question}],
                "question": question,
                "iterations": 0,
                "max_iterations": 5,
                "tool_call_history": [],
                "conflicts_checked": False,
                "is_chat": False,
                "entities": [],
                "user_id": current_user.id,
                "metrics": {"token_usage": [], "latency_ms": {}},
                "model_tier": "heavy",
            }

            # Stream from ReAct agent using astream(v2)
            # stream_mode as list -> yields (mode, data) tuples
            async for mode, data in react_agent.astream(
                initial_state, stream_mode=["messages", "tasks"]
            ):
                # Check for client disconnect
                if await request.is_disconnected():
                    logger.info("Client disconnected", extra={"session_id": session_id})
                    break

                # Reconstruct dict expected by map_astream_event
                part = {"type": mode, "data": data}

                # Map event to SSE
                mapped = map_astream_event(part)
                if mapped:
                    yield mapped
                    full_answer += extract_content_from_event(mapped)

                    # Emit conflict warning only for task results
                    if mode == "tasks":
                        conflict_warning = build_conflict_warning(part)
                        if conflict_warning:
                            yield conflict_warning

        except Exception as e:
            logger.error(
                "Stream error", extra={"error": str(e), "session_id": session_id}
            )
            yield sse_event(
                SSEEventType.ERROR,
                {"message": str(e), "code": error_code(e)},
            )
        else:
            # Success terminal event (D-04: always emit done)
            yield sse_event(
                SSEEventType.DONE,
                {"session_id": session_id, "max_steps_reached": False},
            )

        finally:
            # Shielded database save
            with anyio.CancelScope(shield=True):
                try:
                    ai_msg.content = full_answer or "生成失败"
                    await ai_msg.save()
                except Exception as e:
                    logger.error("Save failed", extra={"error": str(e)})

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.get("/chat/history")
async def get_chat_history(
    session_id: str,
    limit: int = 50,
    current_user: User = Depends(get_current_user),
):
    """Get chat history for a session."""
    records = (
        await ChatHistory.filter(user_id=current_user.id, session_id=session_id)
        .order_by("-created_at", "-id")
        .limit(limit)
        .all()
    )

    # Reverse to get chronological order
    records.reverse()

    return [{"role": r.role, "content": r.content} for r in records]


@router.get("/chat/sessions")
async def get_chat_sessions(current_user: User = Depends(get_current_user)):
    """Get all session IDs for the user with session_title or first message as title."""
    # D-05: Single aggregation query instead of N+1
    sessions_raw = (
        await ChatHistory.filter(user_id=current_user.id, role="user")
        .annotate(latest=Max("created_at"))
        .group_by("session_id", "session_title")
        .order_by("-latest")
        .values("session_id", "session_title", "latest")
    )

    # D-06: session_title first, fallback to first message truncated to 15 chars
    sessions: list[dict] = []
    needs_title_ids: list[str] = []

    for s in sessions_raw:
        if s["session_title"]:
            sessions.append(
                {
                    "id": s["session_id"],
                    "title": s["session_title"],
                    "updated_at": s["latest"],
                }
            )
        else:
            needs_title_ids.append(s["session_id"])
            sessions.append(
                {
                    "id": s["session_id"],
                    "title": None,  # Placeholder, filled below
                    "updated_at": s["latest"],
                }
            )

    # Batch fetch first messages for sessions without explicit titles
    if needs_title_ids:
        first_msgs = (
            await ChatHistory.filter(
                user_id=current_user.id,
                session_id__in=needs_title_ids,
                role="user",
            )
            .order_by("created_at")
            .values("session_id", "content")
        )
        # Build title map: first message per session
        title_map: dict[str, str] = {}
        for msg in first_msgs:
            sid = msg["session_id"]
            if sid not in title_map:
                content = msg["content"]
                title_map[sid] = (
                    (content[:15] + "...") if len(content) > 15 else content
                )

        # Fill in placeholder titles
        for session in sessions:
            if session["title"] is None:
                session["title"] = title_map.get(session["id"], "未命名会话")

    return sessions


class RenameSessionRequest(BaseModel):
    """Request body for session rename."""

    title: str


@router.patch("/chat/sessions/{session_id}")
async def rename_session(
    session_id: str,
    request: RenameSessionRequest,
    current_user: User = Depends(get_current_user),
):
    """Rename a session by updating its first user message content.

    The session title is derived from the first user message content,
    truncated to 15 characters. This endpoint updates that message.
    """
    # Find the first user message in this session for this user
    first_msg = (
        await ChatHistory.filter(
            user_id=current_user.id, session_id=session_id, role="user"
        )
        .order_by("created_at")
        .first()
    )

    if not first_msg:
        raise HTTPException(status_code=404, detail="Session not found")

    # Update the message content (which serves as title source)
    # Truncate to 50 chars for reasonable title length
    new_title = request.title[:50] if len(request.title) > 50 else request.title
    first_msg.content = new_title
    await first_msg.save()

    logger.info(
        "Session renamed",
        extra={
            "user_id": current_user.id,
            "session_id": session_id,
            "title": new_title,
        },
    )

    display_title = new_title + "..." if len(new_title) >= 15 else new_title
    return {"id": session_id, "title": display_title}


@router.delete("/chat/sessions/{session_id}")
async def delete_session(
    session_id: str,
    current_user: User = Depends(get_current_user),
):
    """Delete all messages in a session.

    Removes all chat history records for the given session_id belonging to the user.
    """
    # Verify session belongs to user
    count = await ChatHistory.filter(
        user_id=current_user.id, session_id=session_id
    ).count()

    if count == 0:
        raise HTTPException(status_code=404, detail="Session not found")

    # Delete all messages in this session
    deleted_count = await ChatHistory.filter(
        user_id=current_user.id, session_id=session_id
    ).delete()

    logger.info(
        "Session deleted",
        extra={
            "user_id": current_user.id,
            "session_id": session_id,
            "messages_deleted": deleted_count,
        },
    )

    return {"id": session_id, "deleted": True, "messages_count": deleted_count}
