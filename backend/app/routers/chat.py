# backend/app/routers/chat.py
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_
import jieba

from app.db.session import get_db
from app.models.drug import Drug
from app.services.llm import call_qwen  # 导入刚才写的 AI 模块

router = APIRouter()

@router.post("/chat")
async def chat_with_tcm(
    question: str, 
    db: AsyncSession = Depends(get_db)
):
    """
    💊 RAG 核心接口：检索 + 生成
    """
    # 1. 智能分词：从“我要治疗风热感冒”中提取出 ["治疗", "风热", "感冒"]
    # 过滤掉短词，保留核心词（比如长度大于1的词）
    keywords = [word for word in jieba.cut(question) if len(word) > 1]
    
    # 如果没提取到（比如用户只输了一个字），就退化成用原句搜
    if not keywords:
        keywords = [question]

    print(f"🔍 提取关键词: {keywords}")

    # 2. 动态构造查询：只要包含任意一个关键词就算匹配
    # 这里逻辑比较简单，只要名字或功能里包含任意一个关键词即可
    conditions = []
    for word in keywords:
        conditions.append(Drug.name.like(f"%{word}%"))
        conditions.append(Drug.functions.like(f"%{word}%"))
        conditions.append(Drug.ingredients.like(f"%{word}%"))
    
    # 组合所有条件 (OR)
    stmt = select(Drug).where(or_(*conditions)).limit(5)
    
    result = await db.execute(stmt)
    drugs = result.scalars().all()
    
    result = await db.execute(stmt)
    drugs = result.scalars().all()
    
    # 2. 构建提示词 (Prompt Engineering)
    if not drugs:
        # 如果数据库里没找到药，直接让 AI 用它自己的知识库回答，或者老实说不知道
        context = "数据库里没有找到相关中药信息。"
    else:
        # 把找到的药拼接成字符串
        context = "我找到了一些相关的中药信息：\n"
        for drug in drugs:
            context += f"- 【{drug.name}】 功能主治：{drug.functions}，成分：{drug.ingredients}\n"

    final_prompt = f"""
    【参考资料】：
    {context}
    
    【用户问题】：
    {question}
    
    请根据上述【参考资料】回答用户的问题。如果资料里有药，请推荐并解释；如果没有，请礼貌告知。
    """

    # 3. 生成阶段 (Generation)
    print(f"🤖 正在询问通义千问...")
    answer = call_qwen(final_prompt)
    
    return {
        "question": question,
        "keywords": keywords, # 告诉前端我们提取了啥
        "found_drugs": [d.name for d in drugs], 
        "ai_answer": answer
    }