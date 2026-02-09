# backend/app/routers/chat.py
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_
import jieba

from app.db.session import get_db
from app.models.drug import Drug
from app.models.history import ChatHistory  # ✅ 找回历史记录模型
from app.models.user import User            # ✅ 找回用户模型
from app.services.llm import call_qwen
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
            context += f"- [ID:{drug.id}] 【{drug.name}】 功能：{drug.functions} 不良反应：{drug.adverse_reactions or '尚不明确'}\n"

    # --- 4. 查历史记录 (保持上下文能力) ---
    history_stmt = select(ChatHistory).where(
        ChatHistory.user_id == current_user.id
    ).order_by(ChatHistory.created_at.desc()).limit(5)
    
    history_result = await db.execute(history_stmt)
    past_messages = list(reversed(history_result.scalars().all()))
    
    history_text = ""
    for msg in past_messages:
        role_label = "用户" if msg.role == "user" else "AI"
        history_text += f"{role_label}: {msg.content}\n"

    # --- 5. 严格 Prompt ---
    final_prompt = f"""
    你是一个专业的中医助手。请基于【参考资料】回答用户的提问。

    🛑 **严格要求：**
    1. 必须优先使用【参考资料】中的信息（特别是不良反应、禁忌等安全信息）。
    2. 如果用户问的药物在【参考资料】里有，请根据资料回答。
    3. 如果用户问的药物 **完全不在** 【参考资料】列表中，请明确告知“数据库未收录该药物”，不要编造。

    【参考资料】：
    {context}
    
    【历史对话】：
    {history_text}
    
    【用户当前问题】：
    {question}
    """

    print(f"🤖 正在询问 AI...")
    answer = call_qwen(final_prompt)
    
    # --- 6. 存 AI 的回答并提交事务 ---
    ai_msg = ChatHistory(user_id=current_user.id, role="ai", content=answer)
    db.add(ai_msg)
    
    await db.commit() # ✅ 关键：必须提交事务，否则历史记录存不进去！
    
    return {
        "user": current_user.username,
        "question": question,
        "ai_answer": answer,
        "context_used": len(drugs) > 0,
        "keywords": keywords # 返回关键词方便调试
    }