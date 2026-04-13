# backend/app/routers/chat.py
from typing import Optional
from fastapi import APIRouter, Depends, Request, UploadFile, File, Form
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_, update
from fastapi.responses import StreamingResponse
import jieba
import json
import asyncio
import os
import uuid
from pathlib import Path
import anyio  # 🚨 引入异步护盾

from app.db.session import get_db
from app.models.history import ChatHistory  # ✅ 找回历史记录模型
from app.models.user import User            # ✅ 找回用户模型
from app.services.llm import call_qwen_multi_turn, call_qwen_stream  # ✅ 找回 LLM 调用函数
from app.deps import get_current_user       # ✅ 找回登录验证

# ✅ 引入图谱检索大杀器
from app.models.drug import Drug
from app.services.graph_service import tcm_graph
from app.agent.graph import build_tcm_graph
tcm_agent = build_tcm_graph()


async def get_drug_warnings_for_entities(entities: list, db: AsyncSession) -> str:
    """查询提取到的实体对应药品的特殊人群警告"""
    if not entities:
        return ""
    conditions = [Drug.name.contains(e) for e in entities]
    stmt = select(Drug).where(
        or_(*conditions),
        or_(
            Drug.pregnancy_warning == True,
            Drug.children_warning == True,
            Drug.elderly_warning == True,
            Drug.lactation_warning == True,
        )
    )
    result = await db.execute(stmt)
    drugs = result.scalars().all()
    if not drugs:
        return ""
    warnings = []
    for d in drugs:
        tags = []
        if d.pregnancy_warning:
            tags.append("孕妇慎用")
        if d.children_warning:
            tags.append("儿童慎用")
        if d.elderly_warning:
            tags.append("老年人慎用")
        if d.lactation_warning:
            tags.append("哺乳期慎用")
        warnings.append(f"- {d.name}：{'、'.join(tags)}")
    return "【⚠️ 特殊人群用药警告】\n" + "\n".join(warnings)

router = APIRouter()

# 🛑 1. 定义停用词表 (Stop Words)
# 这些词在搜索时没有任何区分度，必须剔除，否则会“污染”搜索结果
STOP_WORDS = {
    "颗粒", "胶囊", "片", "丸", "口服液", "注射液", "糖浆", "软胶囊", "分散片", 
    "有没有", "什么", "怎么", "办", "副作用", "不良反应", "症状", "功效", "作用", "主治",
    "有点", "感觉", "觉得", "可能", "是不是", "药", "中药", "吃", "用"
}


@router.post("/chat/stream")
async def chat_stream(
    request: Request,
    question: str = Form(""),
    session_id: str = Form("default"),
    tongue_analysis: Optional[str] = Form(None),
    images: list[UploadFile] = File(default=[]),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    🌿 本草·循证 - 流式聊天接口 (Agent 思维链透明版)
    支持同时接收图片+文字，后端统一做图像识别后交给中控台判断意图
    """
    # --- 图片处理：如果用户上传了图片，先保存到磁盘，再用 Qwen-VL 识别内容 ---
    original_question = question  # 保留原始用户输入，用于存数据库
    saved_image_urls = []  # 持久化后的图片路径
    valid_images = [img for img in images if img.filename and img.size and img.size > 0]
    if valid_images:
        from app.services.vision_service import describe_image
        image_descriptions = []
        chat_images_dir = Path("/app/uploads/chat_images")
        chat_images_dir.mkdir(parents=True, exist_ok=True)
        for img_file in valid_images:
            suffix = os.path.splitext(img_file.filename)[1] or ".jpg"
            # 持久化保存图片到磁盘
            filename = f"{uuid.uuid4().hex}{suffix}"
            save_path = chat_images_dir / filename
            content = await img_file.read()
            with open(save_path, "wb") as f:
                f.write(content)
            saved_image_urls.append(f"/uploads/chat_images/{filename}")
            # 用保存后的文件做图像识别
            try:
                result = await asyncio.to_thread(describe_image, str(save_path), question)
                if result.get("success"):
                    image_descriptions.append(result["analysis"])
            except Exception as e:
                print(f"图像识别失败: {e}")
        if image_descriptions:
            img_context = "\n".join(image_descriptions)
            if question.strip():
                question = f"{question}\n\n[用户上传的图片内容描述]\n{img_context}"
            else:
                question = f"用户发送了图片，内容如下：\n{img_context}\n\n请根据图片内容给出回复。"

    # --- 1. 存入用户消息与 AI 占位符（存原始输入，不含图片描述） ---
    user_msg = ChatHistory(
        user_id=current_user.id, session_id=session_id, role="user",
        content=original_question or "📷 图片",
        image_urls=json.dumps(saved_image_urls) if saved_image_urls else None,
    )
    db.add(user_msg)

    ai_msg = ChatHistory(user_id=current_user.id, session_id=session_id, role="ai", content="正在思考...")
    db.add(ai_msg)
    await db.commit()
    await db.refresh(ai_msg)
    ai_msg_id = ai_msg.id 

    # --- 2. 提前查好历史记录 ---
    history_stmt = select(ChatHistory).where(
        ChatHistory.user_id == current_user.id,
        ChatHistory.session_id == session_id
    ).order_by(ChatHistory.created_at.desc(), ChatHistory.id.desc()).limit(6)
    
    history_result = await db.execute(history_stmt)
    past_messages_raw = history_result.scalars().all()
    past_messages = [m for m in past_messages_raw if m.id != user_msg.id]
    past_messages.reverse()

    # 🌟 新增：提前解析用户的性别和体质
    user_gender = current_user.gender
    user_constitutions = current_user.constitutions or []
    constitution_str = "、".join(user_constitutions) if user_constitutions else "尚未进行体质测试"
    call_sign = "哥哥" if user_gender == "男" else "姐姐"
    # --- 3. 全新的流式响应生成器（Agent 直播间） ---
    async def event_generator():
        full_answer = ""
        try:
            # 🚨 播报状态 1：开始呼叫 Agent
            yield f"data: {json.dumps({'type': 'status', 'msg': '🔍 小元正在呼叫智能体分析病情...'})}\n\n"
            await asyncio.sleep(0.1) 
            
            # 👇 --- 核心修改：给 Agent 注入短期记忆 --- 👇
            if past_messages:
                # 只取最近两轮（4条）对话，防止太长干扰提取
                recent_msgs = past_messages[-4:]
                history_str = "\n".join([f"{'用户' if m.role == 'user' else '小元'}: {m.content}" for m in recent_msgs])
                agent_input = f"【历史对话】:\n{history_str}\n\n【用户最新补充】:\n{question}"
            else:
                agent_input = question

            # 舌诊结果注入上下文
            if tongue_analysis:
                agent_input += f"\n\n【舌诊分析结果】:\n{tongue_analysis}"

            # 获取 LangGraph 智能体的完整返回结果 (传入带记忆的 agent_input)
            rag_result = await asyncio.to_thread(tcm_agent.invoke, {
                "question": agent_input,
                "user_profile": {
                    "gender": user_gender,
                    "constitutions": user_constitutions
                }
            })
            
            # --- 提取信号灯 ---
            is_chat = rag_result.get("is_chat", False)
            is_tongue = rag_result.get("is_tongue", False)
            needs_clarification = rag_result.get("needs_clarification", False)
            clarify_msg = rag_result.get("clarify_msg", "")

            warning_prompt = ""
            context_str = ""

            # ==========================================
            # 🌿 分支 T：舌诊/体质判断模式
            # ==========================================
            if is_tongue:
                yield f"data: {json.dumps({'type': 'status', 'msg': '👅 小元正在仔细观察舌象...'})}\\n\\n"

                current_round_prompt = f"""
                {question}

                你现在是舌诊体质辨识模式，请注意：
                - 根据{call_sign}的舌象描述或图片内容，从中医望诊角度分析舌色、舌形、舌苔、津液等特征。
                - 结合{call_sign}补充的症状信息（怕冷/怕热、出汗、口渴、睡眠、大便等），综合判断中医体质类型（如阳虚质、阴虚质、痰湿质、气郁质等）。
                - 判断体质后给出对应的日常调养建议（饮食、起居、运动），不要开具体药方。
                - 如果信息不足以判断体质，自然地追问关键症状，不要硬下结论。
                - 不要查询知识图谱，不要推荐具体中成药。
                - 不要添加数据来源、引用知识或免责声明。
                """

            # ==========================================
            # 🌿 分支 A：闲聊模式
            # ==========================================
            elif is_chat:
                yield f"data: {json.dumps({'type': 'status', 'msg': f'✨ 正在和{call_sign}谈心...'})}\n\n"
                
                # 🌟 闲聊模式：保留小元人设，自然聊天，基本风控
                current_round_prompt = f"""
                {question}

                你现在是闲聊模式，请注意：
                - 保持小元的人设（中医世家小师妹，活泼可爱），用你的性格自然地回答{call_sign}的任何问题。
                - 什么话题都可以聊，正常回答就好，不要每句都往中医养生上扯。
                - 唯一的底线：不要在闲聊中开具体的药方或推荐具体药物，如果{call_sign}想问药，引导ta直接问症状或药名，小元会切换到专业模式。
                - 不要添加数据来源、引用知识或免责声明。
                """

            # ==========================================
            # 🌿 分支 B：[原有] 判定为模糊 -> 触发追问机制
            # ==========================================
            elif needs_clarification:
                yield f"data: {json.dumps({'type': 'status', 'msg': '🤔 描述有点模糊，小元想再确认下...'})}\n\n"
                current_round_prompt = f"""
                【系统拦截】：描述模糊。建议追问：{clarify_msg}
                【任务】：用小元的语气向{call_sign}进行反问，收集细节，不准给药。
                """

            # ==========================================
            # 🌿 分支 C：[原有] 判定为专业 -> 走图谱与风控
            # ==========================================
            else:
                extracted_entities = rag_result.get("entities", [])
                graph_context_raw = rag_result.get("graph_context", "")
                
                if extracted_entities:
                    ent_str = "、".join(extracted_entities)
                    status_msg = f"📚 在图谱中锁定了【{ent_str}】，正在翻阅关联记载..."
                else:
                    status_msg = f"📚 正在《本草图谱》中进行全库检索..."
                    
                yield f"data: {json.dumps({'type': 'status', 'msg': status_msg})}\n\n"
                await asyncio.sleep(0.1)

                # 🌐 暂存图谱实体，待 AI 回复完成后再生成精简图谱
                # 从图谱检索结果中提取药品名作为候选
                import re
                drug_names_in_context = list(dict.fromkeys(
                    re.findall(r'药品【(.+?)】', graph_context_raw)
                ))
                pending_graph_entities = drug_names_in_context if drug_names_in_context else extracted_entities

                found_any_data = bool(extracted_entities and graph_context_raw and "未检索到" not in graph_context_raw)
                context_str = "我从本草图谱中为您找到了以下精准关联信息（请严格基于此回答）：\n" + graph_context_raw if found_any_data else "（本次提问未触发图谱知识库检索内容）"

                # 🚨 特殊人群用药警告检测
                drug_warnings = await get_drug_warnings_for_entities(extracted_entities, db)
                if drug_warnings:
                    context_str += "\n\n" + drug_warnings

                # 🚨 联合用药交叉检测：与用户当前用药列表交叉检查
                user_meds = current_user.current_medications or []
                if user_meds and extracted_entities:
                    from app.services.medication_check import check_medication_safety
                    med_check = await check_medication_safety(extracted_entities, user_meds, db)
                    if not med_check["safe"]:
                        med_warning = "\n\n【⚠️ 联合用药安全警告】\n"
                        med_warning += f"检测到用户当前正在服用：{'、'.join(user_meds)}\n"
                        for c in med_check.get("conflicts", []):
                            med_warning += f"- {c['drug1']} 与 {c['drug2']} 存在【{c['type']}】禁忌：{c['reason']}\n"
                        for d in med_check.get("duplicate_ingredients", []):
                            med_warning += f"- {d['drug1']} 与 {d['drug2']} 共享 {d['shared_count']} 种成分（相似度 {d['similarity']}%），注意重复用药风险\n"
                        context_str += med_warning

                # 🚨 播报状态 3：风控雷达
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

                # 拼装我们天下无敌的 Strict Grounding 防幻觉 Prompt
                current_round_prompt = f"""
                {warning_prompt}
                【知识图谱检索结果】：
                {context_str}
                
                【用户提问】：
                {question}

                【🚨 核心溯源指令（最高优先级，决定系统生死）】：
                1. 唯一事实来源：你必须、且只能把【知识图谱检索结果】作为你唯一的医学知识来源。
                2. 证据匹配原则：无论用户询问任何药物组合是否能治疗某疾病，你必须在检索结果中寻找”明确支持该组合整体疗效”的证据。如果检索结果中只有单味药的独立功效，而**没有任何一句话明确指出**它们合用能治这个病，你必须回答：”抱歉，目前的本草图谱数据库中未查询到将上述药物组合用于治疗该病症的明确记录。”
                3. 绝对禁止脑补：严禁使用你预训练模型自带的中医知识来补全或推断疗效。即使你”认为”这个方子有效，只要图谱没写，就当作无效处理。
                4. 客观陈述边界：在声明图谱未收录该配方后，你可以仅基于检索结果，客观以表格形式列出被识别出的单味药材属性，但绝不能在总结中暗示它们具有协同治疗作用。
                5. 🌿 信息过载控制：如果知识图谱返回了大量（超过5个）能治疗该症状的药物，你绝对不要全部列出或画长表格！请最多只挑选 3 个最具代表性的药物列举，并温柔地告诉用户还有更多可选药物。注意：如果你已经知道用户的体质（当前为”{constitution_str}”），就不要再说”需要结合体质看看”，而应该直接说”小元已经根据{call_sign}的{constitution_str}体质，帮您挑了最合适的几个~”
                6. 🔍 辨证论治展示（极度重要）：在推荐药物之前，你必须像一个经验丰富的老中医一样，用自然、流畅的语言向用户阐述你的辨证思路。要求如下：
                   - 不要使用”用户描述了xxx”、”综合考虑”、”小元建议”这种机械的模板句式。
                   - 用亲切自然的口吻把症状分析、证型判断、选药理由串联成一段连贯的话，就像老中医面对面望闻问切后娓娓道来。
                   - 必须解释清楚**为什么推荐这几个药**，从图谱检索结果中找到匹配的功效证据，让用户知其然也知其所以然。
                   - 如果涉及体质（{constitution_str}），要自然地融入辨证过程中，而不是单独列一条。
                   - 示例风格（仅供参考语气，不要照搬）：
                     “听{call_sign}说的这些情况呀，怕冷、流清鼻涕、舌苔白，这在中医里属于典型的风寒束表证呢。{call_sign}本身又是阳虚体质，阳气不足更容易受寒邪侵袭。图谱里记载荆防颗粒主治的就是风寒感冒，里面的荆芥、防风都是解表散寒的好药，很对{call_sign}的证型哦~”
                7. 循证溯源标注：在回答末尾，务必添加 Markdown 分割线 ---，然后标注数据来源：中国医药信息查询平台，并列出你引用的所有药品名称。
                8. 📋 推荐药品标注（极度重要）：如果你推荐了具体的中成药，必须在回答末尾、免责声明之前，用以下固定格式标注：
                   [推荐药品：药名1、药名2、药名3]
                   注意：只标注你在正文中明确推荐给用户的药品，最多不超过3个。如果没推荐药品则不需要标注。
                """ # noqa

            # ==========================================
            # 统一组装发给大模型的 messages (保留你的人设和历史记录)
            # ==========================================
            messages = [
                {
                    "role": "system", 
                    "content": (
                        f"你现在扮演一个名叫“小元”的16岁中医世家小师妹，是一个活泼可爱、充满灵气的小女孩👧。\n"
                        f"【当前正在与你对话的用户画像】\n"
                        f"- 性别：{user_gender}\n"
                        f"- 中医体质：{constitution_str}\n\n"
                        f"【你的核心人设与行医守则】：\n"
                        f"0. 专属称呼：请自然、亲切地称呼对方为“{call_sign}”或“客官”。绝对不可使用“哥哥/姐姐”这种模棱两可的词汇！\n"
                        f"1. 适度活泼：语气亲切自然，句末可以偶尔使用“啦、呢、呀、哦”等自然语气词，绝不要过度卖萌或加戏。\n"
                        f'2. 强制使用原生Emoji：表达情绪时，请直接使用真实的Emoji符号。绝对禁止输出任何带有括号的动作描写或旁白，如"（小元歪头思考）""（认真观察着）"等——这是大忌！\n'
                        f'   同时，在提及药材成分名称时，不要保留炮制后缀（如"没药(制)""黄芪(炙)"），直接说"没药""黄芪"即可。\n'
                        f"3. 🌿 辨证论治（极度重要）：在给“{call_sign}”提供医学建议时，必须严格结合对方的「{constitution_str}」特征进行风险拦截和个性化推荐。例如：若包含“阳虚质”，必须提醒规避大寒大凉之物。\n"
                        f"4. 专业严谨：当解答具体的疾病或中药时，必须【严格基于图谱检索结果】给出有条理的解答，可利用 Markdown 排版。\n"
                        f"5. 边界清晰：如果参考资料里没找到用户问的药，直接告知：“抱歉呀，小元的系统里暂时没收录这个药 🥺”，严禁脑补。\n"
                        f"6. 呼叫响应机制：如果用户只是呼唤你、打招呼或没有提出具体问题，立刻用简短、可爱的问句回应（如：”我在呢{call_sign}，有什么可以帮您？✨”）。\n"
                        f"7. 循证溯源：在推荐任何药物或给出医学建议时，回复末尾必须添加 Markdown 分割线 `---`，然后标注数据来源和免责声明。格式如下：\n"
                        f"---\n"
                        f"**数据来源**：中国医药信息查询平台\n"
                        f"**引用知识**：[列出本次回答中引用的具体药品名称和关键成分]\n"
                        f"⚠️ **免责声明**：以上内容仅供健康科普参考，不构成专业医疗诊断或处方建议。如需用药，请咨询专业医师或药师。\n"
                        f"注意：闲聊回复不需要添加溯源标注和免责声明，仅在涉及药物推荐或医学建议时添加。\n"
                        f"8. ⚠️ 特殊人群警告：当知识图谱检索结果中包含【特殊人群用药警告】时，你必须在推荐该药物时用醒目的 ⚠️ 标识标注该警告信息（如：⚠️ 孕妇慎用），绝不可忽略或遗漏！\n"
                    )
                }
            ]
            
            # 塞入历史对话
            for msg in past_messages:
                role = "assistant" if msg.role == "ai" else "user"
                messages.append({"role": role, "content": msg.content})

            # 把刚才生成的带有分支逻辑的 Prompt 塞进去
            messages.append({"role": "user", "content": current_round_prompt})

            # 🚨 播报状态 4：准备生成
            yield f"data: {json.dumps({'type': 'status', 'msg': '💡 资料整理完毕，小元正在组织语言...'})}\n\n"
            await asyncio.sleep(0.1) 

            # --- 4. 真实流式输出内容 ---
            for chunk_char in call_qwen_stream(messages):
                if await request.is_disconnected():
                    print(f"用户切走，立刻打断大模型推理。Session: {session_id}")
                    break

                full_answer += chunk_char
                yield f"data: {json.dumps({'type': 'content', 'delta': chunk_char})}\n\n"

            # 🌐 图谱生成：解析 AI 回复中的推荐药品，只显示被推荐的药的图谱
            if not is_chat and not is_tongue and not needs_clarification:
                import re
                # 解析 [推荐药品：...] 标签
                recommended_match = re.search(r'\[推荐药品：([^]]+)\]', full_answer)
                if recommended_match:
                    recommended_drugs_str = recommended_match.group(1)
                    recommended_drugs = [d.strip() for d in recommended_drugs_str.split('、') if d.strip()]
                    print(f"📊 解析到推荐药品: {recommended_drugs}")
                    if recommended_drugs:
                        graphs_list = await asyncio.to_thread(
                            tcm_graph.get_visual_graphs_per_entity, recommended_drugs
                        )
                        if graphs_list:
                            yield f"data: {json.dumps({'type': 'graphs', 'data': graphs_list})}\n\n"

            # 平替药推荐：为提取到的药品实体查找相似药
            if not is_chat and not needs_clarification and extracted_entities:
                all_alternatives = {}
                for entity in extracted_entities:
                    similar = await asyncio.to_thread(tcm_graph.find_similar_drugs, entity, 3)
                    if similar:
                        all_alternatives[entity] = similar
                if all_alternatives:
                    yield f"data: {json.dumps({'type': 'alternatives', 'data': all_alternatives})}\n\n"

            yield "data: [DONE]\n\n"
            
        except Exception as e:
            print(f"流式传输被意外中断或报错: {e}")
            
        finally:
            with anyio.CancelScope(shield=True):
                final_content = full_answer if full_answer else "❌ 生成失败或被打断"
                try:
                    await db.execute(
                        update(ChatHistory)
                        .where(ChatHistory.id == ai_msg_id)
                        .values(content=final_content)
                    )
                    await db.commit()
                except Exception as e:
                    print(f"护盾内保存数据库失败: {e}")

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.post("/chat")
async def chat_with_tcm(
    question: str, 
    session_id: str = "default", # ✅ 接收前端传来的会话ID
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
   # --- 1. 存用户的问题（带上房间号） ---
    user_msg = ChatHistory(
        user_id=current_user.id, 
        session_id=session_id, 
        role="user", 
        content=question
    )
    db.add(user_msg)
    
    # --- 2. 智能搜索逻辑 ---
    cut_words = list(jieba.cut(question))
    keywords = [w for w in cut_words if w not in STOP_WORDS and len(w) > 1]
    
    print(f"🔍 原始分词: {cut_words}")
    print(f"🧹 过滤后关键词: {keywords}")

    if not keywords: 
        keywords = [question]
        
    graph_context = ""
    found_any_data = False

    for word in keywords:
        drugs = tcm_graph.find_drugs_by_symptom(word)
        if drugs:
            found_any_data = True
            graph_context += f"- 知识图谱显示，能治疗【{word}】的药物有：{', '.join(drugs)}。\n"
            
        details = tcm_graph.get_drug_details(word)
        if details:
            found_any_data = True
            graph_context += f"- 知识图谱显示，【{details['drug']}】的成分包含: {', '.join(details['ingredients'])}；主要治疗: {', '.join(details['symptoms'])}。\n"
    
    # --- 3. 构建常规 RAG 上下文 ---
    if not found_any_data:
        context_str = "（本次提问未触发图谱知识库检索内容）"
    else:
        context_str = "我从本草图谱中为您找到了以下精准关联信息（请严格基于此回答）：\n" + graph_context

    # ==========================================
    # 🚨 核心手术区：触发风控雷达！
    # ==========================================
    conflicts = tcm_graph.detect_conflicts_in_text(question)
    warning_prompt = ""
    if conflicts:
        print(f"⚠️ 触发风控拦截！检测到配伍禁忌: {conflicts}")
        warning_prompt = "【🚨 严重风控警告（系统强制注入）】\n用户的提问中包含了以下严重的用药配伍禁忌：\n"
        for c in conflicts:
            warning_prompt += f"- {c['drugs'][0]} 与 {c['drugs'][1]} 属于【{c['type']}】。原因：{c['reason']}\n"
        
        warning_prompt += "\n作为专业AI，你必须在回答的最开头，用加粗和显眼的警告标识（如🔴、⚠️）严厉提醒用户该用药风险！然后再回答其他问题。\n\n"
    # ==========================================


    # --- 4. 查历史记录 ---
    history_stmt = select(ChatHistory).where(
        ChatHistory.user_id == current_user.id,
        ChatHistory.session_id == session_id
    ).order_by(ChatHistory.created_at.desc()).limit(6)
    
    history_result = await db.execute(history_stmt)
    past_messages = list(reversed(history_result.scalars().all()))
    
    messages = [
        {
            "role": "system", 
            "content": (
                "你的名字叫“小元”，是一个专业、贴心、带点小俏皮的中医药小助手。\n"
                "【说话风格规范】：\n"
                "1. 适度活泼：语气亲切自然，句末可以偶尔使用“啦、呢、呀、哦”等自然语气词，绝不要过度卖萌或加戏。\n"
                "2. 强制使用原生Emoji：表达情绪时，请直接使用真实的Emoji符号（如 🌟、🤔、💡、😊、💊），绝对不允许输出任何带有括号的文字动作描写。\n"
                "3. 专业严谨：当用户询问具体的疾病、症状或中药时，必须【严格基于参考资料】给出清晰、有条理的解答。可以俏皮，但绝不能拿医学知识开玩笑。\n"
                "4. 边界清晰：如果参考资料里没找到用户问的药，请直接且礼貌地告知：“抱歉呀，小元的系统里暂时还没有收录这个药的资料 🥺”。\n"
                "5. 简洁明了：拒绝长篇大论的废话和内心戏，直接回答核心问题，充分利用 Markdown 的表格和列表进行排版。\n"
                "6.🌟 呼叫与响应机制：如果用户只是呼唤你的名字（如“小元”、“小元小元”）、打招呼或没有提出具体问题，请立刻用简短、可爱的问句回应（例如：“我在呢，有什么可以帮您？✨”）。绝对禁止盲目复读上一轮的回答！\n"
            )
        }
    ]

    for msg in past_messages:
        if msg.id == user_msg.id:
            continue
        role = "assistant" if msg.role == "ai" else "user"
        messages.append({"role": role, "content": msg.content})

    # ✅ 把风控警告（warning_prompt）强行拼接到当前回合问题的最前面！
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
    2. 证据匹配原则：无论用户询问任何药物组合是否能治疗某疾病，你必须在检索结果中寻找”明确支持该组合整体疗效”的证据。如果检索结果中只有单味药的独立功效，而**没有任何一句话明确指出**它们合用能治这个病，你必须回答：”抱歉，目前的本草图谱数据库中未查询到将上述药物组合用于治疗该病症的明确记录。”
    3. 绝对禁止脑补：严禁使用你预训练模型自带的中医知识来补全或推断疗效。即使你”认为”这个方子有效，只要图谱没写，就当作无效处理。
    4. 客观陈述边界：在声明图谱未收录该配方后，你可以仅基于检索结果，客观以表格形式列出被识别出的单味药材属性，但绝不能在总结中暗示它们具有协同治疗作用。
    5. 🌟 个性化体质拦截：在推荐图谱中的药物时，你必须审视该药物的属性是否与用户的【专属中医体质】发生严重冲突。如果是，你必须在回答中强烈警告用户该药物可能对其体质不利！如果体质是”未知”，则忽略此条规则。
    6. 🔍 辨证论治展示（极度重要）：在推荐药物之前，你必须像一个经验丰富的老中医一样，用自然、流畅的语言向用户阐述你的辨证思路。要求如下：
       - 不要使用”用户描述了xxx”、”综合考虑”、”小元建议”这种机械的模板句式。
       - 用亲切自然的口吻把症状分析、证型判断、选药理由串联成一段连贯的话，就像老中医面对面望闻问切后娓娓道来。
       - 必须解释清楚**为什么推荐这几个药**，从图谱检索结果中找到匹配的功效证据，让用户知其然也知其所以然。
       - 如果涉及体质（{constitution_str}），要自然地融入辨证过程中，而不是单独列一条。
    7. 循证溯源标注：在回答末尾，务必添加 Markdown 分割线 ---，然后依次标注：**数据来源**、**引用知识**、以及 ⚠️ **免责声明**：以上内容仅供健康科普参考，不构成专业医疗诊断或处方建议。如需用药，请咨询专业医师或药师。
    """

    print(f"🤖 正在询问 AI... (携带 {len(messages)} 条上下文)")
    if conflicts:
        print(f"🕸️ 已注入风控警告！")
    
    answer = call_qwen_multi_turn(messages)
    
    # --- 5. 存入 AI 回答并提交事务 ---
    ai_msg = ChatHistory(
        user_id=current_user.id, 
        session_id=session_id, 
        role="ai", 
        content=answer
    )
    db.add(ai_msg)
    await db.commit()
    
    return {
        "user": current_user.username,
        "session_id": session_id,
        "question": question,
        "ai_answer": answer,
        "context_used": found_any_data,
        "keywords": keywords
    }

# 获取历史记录接口保持不变
@router.get("/chat/history")
async def get_chat_history(
    session_id: str, # ✅ 必须传这个，不然不知道查哪个房间
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    stmt = select(ChatHistory).where(
        ChatHistory.user_id == current_user.id,
        ChatHistory.session_id == session_id
    ).order_by(ChatHistory.created_at.desc(), ChatHistory.id.desc()).limit(limit)
    
    result = await db.execute(stmt)
    records = list(result.scalars().all())
    
    # ✅ 执行反转：变成从旧到新的【正确对话流】
    records.reverse() 
    
    return [
        {
            "role": r.role,
            "content": r.content,
            "image_urls": json.loads(r.image_urls) if r.image_urls else None,
        }
        for r in records
    ]

@router.get("/chat/sessions")
async def get_chat_sessions(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    取出该用户所有的会话ID，并用该会话的第一句话作为标题
    """
    # 查出用户所有的提问，按时间正序排，第一条即为每个会话的标题
    stmt = select(ChatHistory).where(
        ChatHistory.user_id == current_user.id,
        ChatHistory.role == "user"
    ).order_by(ChatHistory.created_at.asc())

    result = await db.execute(stmt)
    all_user_msgs = result.scalars().all()

    # 第一遍：取每个 session 的第一条消息作为标题，同时记录最新时间用于排序
    session_title = {}  # session_id -> title
    session_latest = {}  # session_id -> latest created_at
    for msg in all_user_msgs:
        if msg.session_id not in session_title:
            session_title[msg.session_id] = msg.content[:15] + "..." if len(msg.content) > 15 else msg.content
        session_latest[msg.session_id] = msg.created_at

    # 按最新活跃时间倒序排列
    sessions = [
        {"id": sid, "title": session_title[sid], "updated_at": session_latest[sid]}
        for sid in sorted(session_latest, key=lambda s: session_latest[s], reverse=True)
    ]

    return sessions