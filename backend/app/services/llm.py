# backend/app/services/llm.py
import os
from http import HTTPStatus
import dashscope
from dashscope import Generation
from app.core.config import settings
# 从环境变量读取 Key，防止硬编码泄露
dashscope.api_key = settings.DASHSCOPE_API_KEY

def call_qwen(prompt: str):
    """
    调用阿里云通义千问 (Qwen-Turbo)
    """
    try:
        # 1. 发起请求
        response = Generation.call(
            model='qwen-turbo', # 免费额度通常在这个模型，也可以换 qwen-plus
            messages=[
                {'role': 'system', 'content': '你是一个专业的中医助手。请根据用户提供的中药信息回答问题。如果信息里没有提到的，就说不知道，不要瞎编。'},
                {'role': 'user', 'content': prompt}
            ],
            result_format='message'  # 设置返回格式为消息格式
        )
        
        # 2. 检查结果
        if response.status_code == HTTPStatus.OK:
            return response.output.choices[0].message.content
        else:
            return f"AI 调用失败: {response.code} - {response.message}"
            
    except Exception as e:
        return f"发生错误: {str(e)}"