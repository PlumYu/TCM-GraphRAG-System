"""Chat router for AI conversations and streaming responses."""

import asyncio
import json
import logging

import anyio
import jieba
from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse

from app.agent.graph import build_tcm_graph
from app.deps import get_current_user
from app.models.history import ChatHistory
from app.models.user import User
from app.services.graph_service import tcm_graph
from app.services.llm import call_qwen_multi_turn, call_qwen_stream

logger = logging.getLogger(__name__)
tcm_agent = build_tcm_graph()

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
    ai_msg_id = ai_msg.id

    # --- 2. Fetch history records using Tortoise ORM ---
    past_messages_raw = (
        await ChatHistory.filter(user_id=current_user.id, session_id=session_id)
        .order_by("-created_at", "-id")
        .limit(6)
        .all()
    )
    past_messages = [m for m in past_messages_raw if m.id != user_msg.id]
    past_messages.reverse()

    # Parse user gender and constitution
    user_gender = current_user.gender
    user_constitutions = current_user.constitutions or []
    constitution_str = (
        "、".join(user_constitutions) if user_constitutions else "尚未进行体质测试"
    )
    call_sign = "哥哥" if user_gender == "男" else "姐姐"

    # --- 3. Streaming response generator ---
    async def event_generator():
        full_answer = ""
        try:
            # Status 1: Calling Agent
            yield f"data: {json.dumps({'type': 'status', 'msg': '🔍 小元正在呼叫智能体分析病情...'})}\n\n"
            await asyncio.sleep(0.1)

            # Inject short-term memory into Agent
            if past_messages:
                recent_msgs = past_messages[-4:]
                history_str = "\n".join(
                    [
                        f"{'用户' if m.role == 'user' else '小元'}: {m.content}"
                        for m in recent_msgs
                    ]
                )
                agent_input = (
                    f"【历史对话】:\n{history_str}\n\n【用户最新补充】:\n{question}"
                )
            else:
                agent_input = question

            # Get LangGraph agent result
            rag_result = await asyncio.to_thread(
                tcm_agent.invoke,
                {
                    "question": agent_input,
                    "user_profile": {
                        "gender": user_gender,
                        "constitutions": user_constitutions,
                    },
                },
            )

            # Extract signals
            is_chat = rag_result.get("is_chat", False)
            needs_clarification = rag_result.get("needs_clarification", False)
            clarify_msg = rag_result.get("clarify_msg", "")

            warning_prompt = ""
            context_str = ""

            # Branch A: Chat mode
            if is_chat:
                yield f"data: {json.dumps({'type': 'status', 'msg': f'✨ 正在和{call_sign}谈心...'})}\n\n"

                current_round_prompt = f"""
                【用户正在跟你分享心情/闲聊】：
                "{question}"

                【你的身份】：中医小师妹"小元"。
                【你的任务】：
                1. 针对用户上面这句话，给出极高情绪价值的回复。被骂了要抱抱，委屈了要安慰。
                2. 绝对严禁推荐药物！
                3. 顺带提一句体质关怀（当前用户是 {constitution_str}）。例如："哥哥别难过啦，气郁了对身体不好，记得喝点玫瑰花茶疏肝解郁呀~"
                """

            # Branch B: Clarification needed
            elif needs_clarification:
                yield f"data: {json.dumps({'type': 'status', 'msg': '🤔 描述有点模糊，小元想再确认下...'})}\n\n"
                current_round_prompt = f"""
                【系统拦截】：描述模糊。建议追问：{clarify_msg}
                【任务】：用小元的语气向{call_sign}进行反问，收集细节，不准给药。
                """

            # Branch C: Professional query with graph retrieval
            else:
                extracted_entities = rag_result.get("entities", [])
                graph_context_raw = rag_result.get("graph_context", "")

                if extracted_entities:
                    ent_str = "、".join(extracted_entities)
                    status_msg = f"📚 在图谱中锁定了【{ent_str}】，正在翻阅关联记载..."
                else:
                    status_msg = "📚 正在《本草图谱》中进行全库检索..."

                yield f"data: {json.dumps({'type': 'status', 'msg': status_msg})}\n\n"
                await asyncio.sleep(0.1)

                found_any_data = bool(
                    extracted_entities
                    and graph_context_raw
                    and "未检索到" not in graph_context_raw
                )
                context_str = (
                    "我从本草图谱中为您找到了以下精准关联信息（请严格基于此回答）：\n"
                    + graph_context_raw
                    if found_any_data
                    else "（本次提问未触发图谱知识库检索内容）"
                )

                # Risk control radar
                conflicts = tcm_graph.detect_conflicts_in_text(question)
                if conflicts:
                    yield f"data: {json.dumps({'type': 'status', 'msg': '⚠️ 警报！检测到潜在配伍禁忌，正在启动风控拦截引擎...'})}\n\n"
                    await asyncio.sleep(0.1)
                    warning_prompt = "【🚨 严重风控警告（系统强制注入）】\n用户的提问中包含了以下严重的用药配伍禁忌：\n"
                    for c in conflicts:
                        warning_prompt += f"- {c['drugs'][0]} 与 {c['drugs'][1]} 属于【{c['type']}】。原因：{c['reason']}\n"
                    warning_prompt += "\n作为专业AI，你必须在回答的最开头，用加粗和显眼的警告标识提醒用户该风险！\n\n"
                else:
                    yield f"data: {json.dumps({'type': 'status', 'msg': '✅ 用药安全性初步核验通过。'})}\n\n"
                    await asyncio.sleep(0.1)

                current_round_prompt = f"""
                {warning_prompt}
                【知识图谱检索结果】：
                {context_str}

                【用户提问】：
                {question}

                【🚨 核心溯源指令（最高优先级，决定系统生死）】：
                1. 唯一事实来源：你必须、且只能把【知识图谱检索结果】作为你唯一的医学知识来源。
                2. 证据匹配原则：无论用户询问任何药物组合是否能治疗某疾病，你必须在检索结果中寻找"明确支持该组合整体疗效"的证据。如果检索结果中只有单味药的独立功效，而**没有任何一句话明确指出**它们合用能治这个病，你必须回答："抱歉，目前的本草图谱数据库中未查询到将上述药物组合用于治疗该病症的明确记录。"
                3. 绝对禁止脑补：严禁使用你预训练模型自带的中医知识来补全或推断疗效。即使你"认为"这个方子有效，只要图谱没写，就当作无效处理。
                4. 客观陈述边界：在声明图谱未收录该配方后，你可以仅基于检索结果，客观以表格形式列出被识别出的单味药材属性，但绝不能在总结中暗示它们具有协同治疗作用。
                5. 🌿 信息过载控制：如果知识图谱返回了大量（超过5个）能治疗该症状的药物，你绝对不要全部列出或画长表格！请最多只挑选 3 个最具代表性的药物列举，并直接温柔地告诉用户："能治疗该症状的药物有很多哦，但为了更对症下药，小元需要再结合您具体的体质来看看~"
                """

            # Build messages for LLM
            messages = [
                {
                    "role": "system",
                    "content": (
                        f"你现在扮演一个名叫"小元"的16岁中医世家小师妹，是一个活泼可爱、充满灵气的小女孩👧。\n"
                        f"【当前正在与你对话的用户画像】\n"
                        f"- 性别：{user_gender}\n"
                        f"- 中医体质：{constitution_str}\n\n"
                        f"【你的核心人设与行医守则】：\n"
                        f"0. 专属称呼：请自然、亲切地称呼对方为"{call_sign}"或"客官"。绝对不可使用"哥哥/姐姐"这种模棱两可的词汇！\n"
                        f"1. 适度活泼：语气亲切自然，句末可以偶尔使用"啦、呢、呀、哦"等自然语气词，绝不要过度卖萌或加戏。\n"
                        f"2. 强制使用原生Emoji：表达情绪时，请直接使用真实的Emoji符号，绝对不允许输出带有括号的文字动作描写。\n"
                        f"3. 🌿 辨证论治（极度重要）：在给"{call_sign}"提供医学建议时，必须严格结合对方的「{constitution_str}」特征进行风险拦截和个性化推荐。例如：若包含"阳虚质"，必须提醒规避大寒大凉之物。\n"
                        f"4. 专业严谨：当解答具体的疾病或中药时，必须【严格基于图谱检索结果】给出有条理的解答，可利用 Markdown 排版。\n"
                        f"5. 边界清晰：如果参考资料里没找到用户问的药，直接告知："抱歉呀，小元的系统里暂时没收录这个药 🥺"，严禁脑补。\n"
                        f"6. 呼叫响应机制：如果用户只是呼唤你、打招呼或没有提出具体问题，立刻用简短、可爱的问句回应（如："我在呢{call_sign}，有什么可以帮您？✨"）。\n"
                    ),
                }
            ]

            # Add history messages
            for msg in past_messages:
                role = "assistant" if msg.role == "ai" else "user"
                messages.append({"role": role, "content": msg.content})

            messages.append({"role": "user", "content": current_round_prompt})

            # Status 4: Ready to generate
            yield f"data: {json.dumps({'type': 'status', 'msg': '💡 资料整理完毕，小元正在组织语言...'})}\n\n"
            await asyncio.sleep(0.1)

            # Stream output
            for chunk_char in call_qwen_stream(messages):
                if await request.is_disconnected():
                    logger.info(
                        "用户断开连接，中断生成",
                        extra={"session_id": session_id},
                    )
                    break

                full_answer += chunk_char
                yield f"data: {json.dumps({'type': 'content', 'delta': chunk_char})}\n\n"

            yield "data: [DONE]\n\n"

        except Exception as e:
            logger.error("流式传输中断", extra={"error": str(e)})

        finally:
            with anyio.CancelScope(shield=True):
                final_content = full_answer if full_answer else "❌ 生成失败或被打断"
                try:
                    ai_msg.content = final_content
                    await ai_msg.save()
                except Exception as e:
                    logger.error("护盾内保存数据库失败", extra={"error": str(e)})

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.post("/chat")
async def chat_with_tcm(
    question: str,
    session_id: str = "default",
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

    graph_context = ""
    found_any_data = False

    for word in keywords:
        drugs = tcm_graph.find_drugs_by_symptom(word)
        if drugs:
            found_any_data = True
            graph_context += (
                f"- 知识图谱显示，能治疗【{word}】的药物有：{', '.join(drugs)}。\n"
            )

        details = tcm_graph.get_drug_details(word)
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
    conflicts = tcm_graph.detect_conflicts_in_text(question)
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
            "content": (
                "你的名字叫"小元"，是一个专业、贴心、带点小俏皮的中医药小助手。\n"
                "【说话风格规范】：\n"
                "1. 适度活泼：语气亲切自然，句末可以偶尔使用"啦、呢、呀、哦"等自然语气词，绝不要过度卖萌或加戏。\n"
                "2. 强制使用原生Emoji：表达情绪时，请直接使用真实的Emoji符号（如 🌟、🤔、💡、😊、💊），绝对不允许输出任何带有括号的文字动作描写。\n"
                "3. 专业严谨：当用户询问具体的疾病、症状或中药时，必须【严格基于参考资料】给出清晰、有条理的解答。可以俏皮，但绝不能拿医学知识开玩笑。\n"
                "4. 边界清晰：如果参考资料里没找到用户问的药，请直接且礼貌地告知："抱歉呀，小元的系统里暂时还没有收录这个药的资料 🥺"。\n"
                "5. 简洁明了：拒绝长篇大论的废话和内心戏，直接回答核心问题，充分利用 Markdown 的表格和列表进行排版。\n"
                "6.🌟 呼叫与响应机制：如果用户只是呼唤你的名字（如"小元"、"小元小元"）、打招呼或没有提出具体问题，请立刻用简短、可爱的问句回应（例如："我在呢，有什么可以帮您？✨"）。绝对禁止盲目复读上一轮的回答！\n"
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