# backend/app/services/llm.py
import os
from http import HTTPStatus
import dashscope
from dashscope import Generation
from app.core.config import settings
# 从环境变量读取 Key，防止硬编码泄露
dashscope.api_key = settings.DASHSCOPE_API_KEY

def call_qwen_multi_turn(messages: list) -> str:
    """
    🚀 升级版：调用通义千问 (多轮对话原生支持)
    接收标准的 messages 数组: [{"role": "system", "content": "..."}, {"role": "user", ...}]
    """
    try:
        response = Generation.call(
            model='qwen-turbo', 
            messages=messages,
            result_format='message'
        )
        
        if response.status_code == HTTPStatus.OK:
            return response.output.choices[0].message.content
        else:
            return f"❌ AI 调用失败: {response.code} - {response.message}"
            
    except Exception as e:
        return f"❌ 发生错误: {str(e)}"

def call_qwen_stream(messages: list):
    """
    🌊 真流式版：调用通义千问
    利用 generator 机制，模型蹦出几个字，就向外 yield 几个字
    """
    try:
        # 🚨 核心区别：加上 stream=True 和 incremental_output=True
        responses = Generation.call(
            model='qwen-turbo', 
            messages=messages,
            result_format='message',
            stream=True,             # 开启流式
            incremental_output=True  # 开启增量输出（每次只吐新字）
        )
        
        for response in responses:
            if response.status_code == HTTPStatus.OK:
                # 拿到最新的字，立刻 yield 交出去
                yield response.output.choices[0].message.content
            else:
                yield f"❌ AI 调用失败: {response.code} - {response.message}"
                
    except Exception as e:
        yield f"\n❌ 发生错误: {str(e)}"