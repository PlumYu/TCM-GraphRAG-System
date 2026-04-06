"""Chat router for AI conversations and streaming responses."""

import json
import logging
import uuid

import anyio
import jieba
from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app.agent.graph import build_react_agent_graph
from app.agent.state import AgentState
from app.api.event_mapper import build_conflict_warning, map_astream_event
from app.api.sse_events import SSEEventType, error_code, sse_event
from app.deps import get_current_user, get_graph_service
from app.models.history import ChatHistory
from app.models.user import User
from app.services.graph_service import TCMGraphService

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
    session_id: str = "default",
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
        nonlocal session_id
        session_id = session_id or str(uuid.uuid4())[:8]
        full_answer = ""
        collected_citations: list[dict] = []
        final_state_metrics: dict | None = None

        # Emit agent_start
        yield sse_event(SSEEventType.AGENT_START, {"session_id": session_id})

        done_sent = False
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
                "metrics": {"token_usage": [], "latency_ms": {}},
            }

            # Stream from ReAct agent using astream(v2)
            # D-16: Include "values" mode to capture final state metrics
            async for part in react_agent.astream(
                initial_state,
                version="v2",
                stream_mode=["messages", "tasks", "values"],
            ):
                # Check for client disconnect
                if await request.is_disconnected():
                    logger.info("Client disconnected", extra={"session_id": session_id})
                    break

                # D-16: Capture state values events for metrics
                # In astream v2 with multiple stream_modes, part is
                # a tuple (stream_type, data).
                if isinstance(part, tuple) and len(part) == 2:
                    stream_type, data = part
                    if stream_type == "values" and isinstance(data, dict):
                        state_metrics = data.get("metrics")
                        if state_metrics:
                            final_state_metrics = state_metrics
                        continue  # Don't pass values events to SSE mapper

                # Map event to SSE
                mapped = map_astream_event(part)
                if mapped:
                    yield mapped
                    full_answer += extract_content_from_event(mapped)

                    # Collect citations from tool_result events
                    try:
                        data_json = mapped.replace("data: ", "").strip()
                        payload = json.loads(data_json)
                        if payload.get("type") == "tool_result":
                            result_data = payload.get("data", {})
                            result_obj = result_data.get("result", {})
                            if (
                                isinstance(result_obj, dict)
                                and "citations" in result_obj
                            ):
                                collected_citations.extend(result_obj["citations"])
                    except Exception:
                        pass

                    # Emit conflict warning if needed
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
            yield sse_event(
                SSEEventType.DONE,
                {
                    "session_id": session_id,
                    "max_steps_reached": False,
                    "error": True,
                },
            )
            done_sent = True

        finally:
            if not done_sent:
                # Emit collected source citations before DONE (STAB-01)
                if collected_citations:
                    yield sse_event(
                        SSEEventType.SOURCES, {"citations": collected_citations}
                    )
                # D-16: Include metrics in done event when available
                done_data: dict = {
                    "session_id": session_id,
                    "max_steps_reached": False,
                }
                if final_state_metrics:
                    done_data["metrics"] = final_state_metrics
                yield sse_event(SSEEventType.DONE, done_data)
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
    session_id: str = "default",
    current_user: User = Depends(get_current_user),
    graph_service: TCMGraphService = Depends(get_graph_service),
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

    graph_context = ""
    found_any_data = False

    for word in keywords:
        drug_results = graph_service.find_drugs_by_symptom(word)
        if drug_results:
            found_any_data = True
            drug_names = [item["drug_name"] for item in drug_results]
            graph_context += (
                f"- 知识图谱显示，能治疗【{word}】的药物有：{', '.join(drug_names)}。\n"
            )

        details = graph_service.get_drug_details(word)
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
    conflicts = graph_service.detect_conflicts_in_text(question)
    warning_prompt = ""
    if conflicts:
        logger.warning(
            "触发风控拦截",
            extra={"conflicts": conflicts},
        )
        warning_prompt = "【严重风控警告（系统强制注入）】\n用户的提问中包含了以下严重的用药配伍禁忌：\n"
        for c in conflicts:
            warning_prompt += f"- {c['drugs'][0]} 与 {c['drugs'][1]} 属于【{c['type']}】。原因：{c['reason']}\n"

        warning_prompt += "\n作为专业AI，你必须在回答的最开头，用加粗和显眼的警告标识严厉提醒用户该用药风险！然后再回答其他问题。\n\n"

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
            "content": (
                '你的名字叫"小元"，是一个专业、贴心、带点小俏皮的中医药小助手。\n'
                "【说话风格规范】：\n"
                '1. 适度活泼：语气亲切自然，句末可以偶尔使用"啦、呢、呀、哦"等自然语气词，绝不要过度卖萌或加戏。\n'
                "2. 专业严谨：当用户询问具体的疾病、症状或中药时，必须【严格基于参考资料】给出清晰、有条理的解答。可以俏皮，但绝不能拿医学知识开玩笑。\n"
                '3. 边界清晰：如果参考资料里没找到用户问的药，请直接且礼貌地告知："抱歉呀，小元的系统里暂时还没有收录这个药的资料"。\n'
                "4. 简洁明了：拒绝长篇大论的废话和内心戏，直接回答核心问题，充分利用 Markdown 的表格和列表进行排版。\n"
                '5. 呼叫与响应机制：如果用户只是呼唤你的名字（如"小元"、"小元小元"）、打招呼或没有提出具体问题，请立刻用简短、可爱的问句回应（例如："我在呢，有什么可以帮您？"）。\n'
            ),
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

    【核心溯源指令（最高优先级）】：
    1. 唯一事实来源：你必须、且只能把【知识图谱检索结果】作为你唯一的医学知识来源。
    2. 证据匹配原则：无论用户询问任何药物组合是否能治疗某疾病，你必须在检索结果中寻找"明确支持该组合整体疗效"的证据。
    3. 绝对禁止脑补：严禁使用你预训练模型自带的中医知识来补全或推断疗效。
    4. 客观陈述边界：在声明图谱未收录该配方后，你可以仅基于检索结果，客观以表格形式列出被识别出的单味药材属性。
    5. 个性化体质拦截：在推荐图谱中的药物时，你必须审视该药物的属性是否与用户的【专属中医体质】发生严重冲突。
    """

    messages.append({"role": "user", "content": current_round_prompt})

    logger.info(
        "正在询问 AI",
        extra={"context_count": len(messages), "has_conflicts": bool(conflicts)},
    )

    # Use LLM service via DI registry for non-streaming call
    from app.tools.registry import get_service

    llm_service = get_service("llm_service")
    answer = await llm_service.call(messages)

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
    """Get all session IDs for the user with first message as title."""
    all_user_msgs = (
        await ChatHistory.filter(user_id=current_user.id, role="user")
        .order_by("-created_at")
        .all()
    )

    sessions = []
    seen_ids = set()
    for msg in all_user_msgs:
        if msg.session_id not in seen_ids:
            seen_ids.add(msg.session_id)
            # Truncate to 15 characters as title
            title = msg.content[:15] + "..." if len(msg.content) > 15 else msg.content
            sessions.append(
                {"id": msg.session_id, "title": title, "updated_at": msg.created_at}
            )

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
    """Rename a session by updating its first user message content."""
    from fastapi import HTTPException

    first_msg = (
        await ChatHistory.filter(
            user_id=current_user.id, session_id=session_id, role="user"
        )
        .order_by("created_at")
        .first()
    )

    if not first_msg:
        raise HTTPException(status_code=404, detail="Session not found")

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
    """Delete all messages in a session."""
    from fastapi import HTTPException

    count = await ChatHistory.filter(
        user_id=current_user.id, session_id=session_id
    ).count()

    if count == 0:
        raise HTTPException(status_code=404, detail="Session not found")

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
