"""Chat router for AI conversations and streaming responses."""

import json
import logging

import anyio
import jieba
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from tortoise.functions import Max

from app.agent.graph import build_react_agent_graph
from app.agent.prompts import build_system_prompt
from app.agent.state import AgentState
from app.api.event_mapper import build_conflict_warning, map_astream_event
from app.api.sse_events import SSEEventType, error_code, sse_event
from app.deps import get_current_user
from app.models.history import ChatHistory
from app.models.user import User
from app.services.llm import call_qwen_multi_turn
from app.tools.registry import get_service

logger = logging.getLogger(__name__)
react_agent = build_react_agent_graph()

router = APIRouter()

# Stop words for search filtering
STOP_WORDS = {
    "颗粒",
    "胶囊",
    "片",
    "丸",
    "口服液",
    "注射液",
    "糖浆",
    "软胶囊",
    "分散片",
    "有没有",
    "什么",
    "怎么",
    "办",
    "副作用",
    "不良反应",
    "症状",
    "功效",
    "作用",
    "主治",
    "有点",
    "感觉",
    "觉得",
    "可能",
    "是不是",
    "药",
    "中药",
    "吃",
    "用",
}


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
            }

            # Stream from ReAct agent using astream(v2)
            async for part in react_agent.astream(
                initial_state, version="v2", stream_mode=["messages", "tasks"]
            ):
                # Check for client disconnect
                if await request.is_disconnected():
                    logger.info("Client disconnected", extra={"session_id": session_id})
                    break

                # Map event to SSE
                mapped = map_astream_event(part)
                if mapped:
                    yield mapped
                    full_answer += extract_content_from_event(mapped)

                    # Emit conflict warning if check_drug_conflicts returned with conflicts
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


@router.post("/chat")
async def chat_with_tcm(
    question: str,
    session_id: str = Query(..., min_length=1),
    current_user: User = Depends(get_current_user),
):
    """Non-streaming chat endpoint."""
    # --- 1. Save user question ---
    user_msg = ChatHistory(
        user_id=current_user.id, session_id=session_id, role="user", content=question
    )
    await user_msg.save()

    # --- 2. Smart search logic ---
    cut_words = list(jieba.cut(question))
    keywords = [w for w in cut_words if w not in STOP_WORDS and len(w) > 1]

    logger.info(
        "搜索关键词分词",
        extra={"keywords": keywords, "cut_words": cut_words},
    )

    if not keywords:
        keywords = [question]

    graph_service = get_service("graph_service")
    graph_context = ""
    found_any_data = False

    for word in keywords:
        drugs = await graph_service.find_drugs_by_symptom(word)
        if drugs:
            found_any_data = True
            drug_names = ", ".join(d["drug_name"] for d in drugs)
            graph_context += (
                f"- 知识图谱显示，能治疗【{word}】的药物有：{drug_names}。\n"
            )

        details = await graph_service.get_drug_details(word)
        if details:
            found_any_data = True
            graph_context += f"- 知识图谱显示，【{details['drug']}】的成分包含: {', '.join(details['ingredients'])}；主要治疗: {', '.join(details['symptoms'])}。\n"

    # --- 3. Build RAG context ---
    if not found_any_data:
        context_str = "（本次提问未触发图谱知识库检索内容）"
    else:
        context_str = (
            "我从本草图谱中为您找到了以下精准关联信息（请严格基于此回答）：\n"
            + graph_context
        )

    # Risk control
    conflicts = await graph_service.detect_conflicts_in_text(question)
    warning_prompt = ""
    if conflicts:
        logger.warning(
            "触发风控拦截",
            extra={"conflicts": conflicts},
        )
        warning_prompt = "【🚨 严重风控警告（系统强制注入）】\n用户的提问中包含了以下严重的用药配伍禁忌：\n"
        for c in conflicts:
            warning_prompt += f"- {c['drugs'][0]} 与 {c['drugs'][1]} 属于【{c['type']}】。原因：{c['reason']}\n"

        warning_prompt += "\n作为专业AI，你必须在回答的最开头，用加粗和显眼的警告标识（如🔴、⚠️）严厉提醒用户该用药风险！然后再回答其他问题。\n\n"

    # --- 4. Fetch history using Tortoise ORM ---
    past_messages = (
        await ChatHistory.filter(user_id=current_user.id, session_id=session_id)
        .order_by("-created_at")
        .limit(6)
        .all()
    )
    past_messages = list(reversed(past_messages))

    messages = [
        {
            "role": "system",
            "content": build_system_prompt(include_disclaimer=False),
        }
    ]

    for msg in past_messages:
        if msg.id == user_msg.id:
            continue
        role = "assistant" if msg.role == "ai" else "user"
        messages.append({"role": role, "content": msg.content})

    user_constitutions = current_user.constitutions or ["未知"]
    constitution_str = "、".join(user_constitutions)
    current_round_prompt = f"""
    {warning_prompt}
    【知识图谱检索结果】：
    {context_str}
    【当前用户的专属中医体质档案】：
    该用户属于：【{constitution_str}】。
    【用户提问】：
    {question}

    【🚨 核心溯源指令（最高优先级，决定系统生死）】：
    1. 唯一事实来源：你必须、且只能把【知识图谱检索结果】作为你唯一的医学知识来源。
    2. 证据匹配原则：无论用户询问任何药物组合是否能治疗某疾病，你必须在检索结果中寻找"明确支持该组合整体疗效"的证据。如果检索结果中只有单味药的独立功效，而**没有任何一句话明确指出**它们合用能治这个病，你必须回答："抱歉，目前的本草图谱数据库中未查询到将上述药物组合用于治疗该病症的明确记录。"
    3. 绝对禁止脑补：严禁使用你预训练模型自带的中医知识来补全或推断疗效。即使你"认为"这个方子有效，只要图谱没写，就当作无效处理。
    4. 客观陈述边界：在声明图谱未收录该配方后，你可以仅基于检索结果，客观以表格形式列出被识别出的单味药材属性，但绝不能在总结中暗示它们具有协同治疗作用。
    5. 🌟 个性化体质拦截：在推荐图谱中的药物时，你必须审视该药物的属性是否与用户的【专属中医体质】发生严重冲突。如果是，你必须在回答中强烈警告用户该药物可能对其体质不利！如果体质是"未知"，则忽略此条规则。
    """

    logger.info(
        "正在询问 AI",
        extra={"context_count": len(messages), "has_conflicts": bool(conflicts)},
    )

    answer = call_qwen_multi_turn(messages)

    # --- 5. Save AI answer ---
    ai_msg = ChatHistory(
        user_id=current_user.id, session_id=session_id, role="ai", content=answer
    )
    await ai_msg.save()

    return {
        "user": current_user.username,
        "session_id": session_id,
        "question": question,
        "ai_answer": answer,
        "context_used": found_any_data,
        "keywords": keywords,
    }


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
