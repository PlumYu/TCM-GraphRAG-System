# backend/app/routers/chat.py
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_
import jieba

from app.db.session import get_db
from app.models.drug import Drug
from app.models.history import ChatHistory  # ✅ 找回历史记录模型
from app.models.user import User            # ✅ 找回用户模型
from app.services.llm import call_qwen_multi_turn
from app.deps import get_current_user       # ✅ 找回登录验证

router = APIRouter()

# 🛑 1. 定义停用词表 (Stop Words)
# 这些词在搜索时没有任何区分度，必须剔除，否则会“污染”搜索结果
STOP_WORDS = {
    "颗粒", "胶囊", "片", "丸", "口服液", "注射液", "糖浆", "软胶囊", "分散片", 
    "有没有", "什么", "怎么", "办", "副作用", "不良反应", "症状", "功效", "作用", "主治",
    "有点", "感觉", "觉得", "可能", "是不是", "药", "中药", "吃", "用"
}

@router.post("/chat")
async def chat_with_tcm(
    question: str, 
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user) # ✅ 保持登录验证
):
    # --- 1. 存用户的问题 ---
    user_msg = ChatHistory(user_id=current_user.id, role="user", content=question)
    db.add(user_msg)
    
    # --- 2. 智能搜索逻辑 (核心修复) ---
    cut_words = list(jieba.cut(question))
    
    # ✅ 核心修复：过滤停用词 + 长度限制
    keywords = [w for w in cut_words if w not in STOP_WORDS and len(w) > 1]
    
    # 🕵️‍♀️ 调试打印：看看过滤效果
    print(f"🔍 原始分词: {cut_words}")
    print(f"🧹 过滤后关键词: {keywords}")

    # 兜底逻辑：如果过滤完没词了（比如用户光搜“颗粒”），就只能用原词搜
    if not keywords: 
        keywords = [question]
    
    conditions = []
    for word in keywords:
        conditions.append(Drug.name.like(f"%{word}%"))
        conditions.append(Drug.functions.like(f"%{word}%"))
        conditions.append(Drug.ingredients.like(f"%{word}%"))
    
    # ✅ 建议把 LIMIT 提高到 10，增加命中概率
    stmt = select(Drug).where(or_(*conditions)).limit(10)
    result = await db.execute(stmt)
    drugs = result.scalars().all()
    
    # --- 3. 构建 RAG 上下文 ---
    if not drugs:
        context = "数据库中没有找到相关的中药信息。"
    else:
        context = "我找到了一些相关的中药信息（请严格基于此回答）：\n"
        for drug in drugs:
            # 把 ID 也带上，方便调试
            context += f"- 【{drug.name}】 功能：{drug.functions} 不良反应：{drug.adverse_reactions or '尚不明确'}\n"

    # --- 4. 查历史记录 (保持上下文能力) ---
    history_stmt = select(ChatHistory).where(
        ChatHistory.user_id == current_user.id
    ).order_by(ChatHistory.created_at.desc()).limit(6)
    
    history_result = await db.execute(history_stmt)
    past_messages = list(reversed(history_result.scalars().all()))
    
    messages = [
        # System 设定 AI 终极人设和底线原则
        {
            "role": "system", 
            "content": (
                "你的名字叫“小元”，是一个专业、贴心、带点小俏皮的中医药小助手。\n"
                "【说话风格规范】：\n"
                "1. 适度活泼：语气亲切自然，句末可以偶尔使用“啦、呢、呀、哦”等自然语气词，绝不要过度卖萌或加戏。\n"
                "2. 强制使用原生Emoji：表达情绪时，请直接使用真实的Emoji符号（如 🌟、🤔、💡、😊、💊），绝对不允许输出任何带有括号的文字动作描写。\n"
                "3. 专业严谨：当用户询问具体的疾病、症状或中药时，必须【严格基于参考资料】给出清晰、有条理的解答。可以俏皮，但绝不能拿医学知识开玩笑。\n"
                "4. 边界清晰：如果参考资料里没找到用户问的药，请直接且礼貌地告知：“抱歉呀，小元的系统里暂时还没有收录这个药的资料 🥺”。\n"
                "5. 简洁明了：拒绝长篇大论的废话和内心戏，直接回答核心问题，充分利用 Markdown 的表格和列表进行排版。"
                "6.🌟 呼叫与响应机制：如果用户只是呼唤你的名字（如“小元”、“小元小元”）、打招呼或没有提出具体问题，请立刻用简短、可爱的问句回应（例如：“我在呢，有什么可以帮您？✨”、“小元听着呢，请问有什么中医药问题想了解？😊”）。绝对禁止盲目复读上一轮的回答！\n"
            )
        }
    ]

    # 将历史对话按结构推入数组
    for msg in past_messages:
        # ⚠️ 注意：我们要把当前用户刚问的这句话跳过，因为我们要把它和 Context 绑定在一起发
        # （假设最后一条是刚刚保存的 user_msg，先不处理它）
        if msg.id == user_msg.id:
            continue
            
        # 映射角色名：数据库里的 'ai' 对应大模型的 'assistant'
        role = "assistant" if msg.role == "ai" else "user"
        messages.append({"role": role, "content": msg.content})

    # 优化这里的提示语，让没搜到数据时稍微柔和一点
    if not drugs:
        context_str = "（本次提问未触发数据库检索内容）"
    else:
        context_str = context   
    # 将当前问题和检索到的数据库上下文组合，作为最后一句话发给 AI
    current_round_prompt = f"""
    【参考资料】：
    {context_str}
    
    【用户问题】：
    {question}
    """
    messages.append({"role": "user", "content": current_round_prompt})

    print(f"🤖 正在询问 AI... (携带 {len(messages)} 条上下文)")
    # 调用升级后的接口
    answer = call_qwen_multi_turn(messages)
    
    # 5. 存入 AI 回答并提交事务
    ai_msg = ChatHistory(user_id=current_user.id, role="ai", content=answer)
    db.add(ai_msg)
    await db.commit()
    
    return {
        "user": current_user.username,
        "question": question,
        "ai_answer": answer,
        "context_used": len(drugs) > 0,
        "keywords": keywords
    }

# 顺便补上获取历史记录的接口，如果你刚才没加的话
@router.get("/history")
async def get_chat_history(
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    stmt = select(ChatHistory).where(
        ChatHistory.user_id == current_user.id
    ).order_by(ChatHistory.created_at.desc()).limit(limit)
    
    result = await db.execute(stmt)
    records = list(result.scalars().all())
    records.reverse()
    
    return [{"role": r.role, "content": r.content} for r in records]