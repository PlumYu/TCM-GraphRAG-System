import os
import base64
import mimetypes
from dashscope import MultiModalConversation
from dotenv import load_dotenv

load_dotenv()


def _image_to_data_uri(image_path: str) -> str:
    """将本地图片转为 data URI（base64），避免 file:// 在容器内的兼容性问题"""
    mime_type, _ = mimetypes.guess_type(image_path)
    if not mime_type:
        mime_type = "image/jpeg"
    with open(image_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("utf-8")
    return f"data:{mime_type};base64,{b64}"


def describe_image(image_path: str, user_prompt: str = "") -> dict:
    """
    通用图片描述：根据用户的提问上下文描述图片内容。
    用于聊天场景中用户上传非舌诊图片时的图片理解。
    """
    system_text = (
        "你是一个有视觉能力的AI助手。用户上传了一张图片并附带了问题。\n"
        "请根据图片内容和用户的问题，给出简洁的图片内容描述（2-3句话即可）。\n"
        "不要假设这是舌诊图片，也不要进行任何医学分析，除非用户明确要求。"
    )
    user_text = user_prompt if user_prompt else "请描述这张图片的内容。"

    image_data_uri = _image_to_data_uri(image_path)

    messages = [
        {"role": "system", "content": [{"text": system_text}]},
        {
            "role": "user",
            "content": [
                {"image": image_data_uri},
                {"text": user_text}
            ]
        }
    ]

    try:
        response = MultiModalConversation.call(
            model="qwen-vl-max",
            messages=messages,
            api_key=os.getenv("DASHSCOPE_API_KEY"),
        )
    except Exception as e:
        return {"success": False, "analysis": f"图片识别异常：{e}"}

    if response.status_code == 200:
        result_text = response.output.choices[0].message.content[0]["text"]
        return {"success": True, "analysis": result_text}
    else:
        return {"success": False, "analysis": f"图片识别失败（{response.code}）：{response.message}"}


def analyze_tongue_image(image_path: str, concise: bool = False) -> dict:
    """
    使用 Qwen-VL 分析舌象照片，返回中医舌诊结果。
    concise=True 时输出精简版（用于体质测试卡片）
    """
    if concise:
        system_text = (
            "你是一位资深中医舌诊专家。用户将上传一张舌头照片，请简明扼要地分析：\n"
            "1. **舌象特征**：用一句话概括舌色、苔质、舌形、润燥\n"
            "2. **体质判断**：判断最可能的中医体质类型（九种体质：气虚质/阳虚质/阴虚质/痰湿质/湿热质/血瘀质/气郁质/特禀质/平和质）\n\n"
            "要求：总字数控制在100字以内，不要输出调理建议。"
            "如果照片不是舌头图片或不清晰，请直接说明并建议重新拍摄。"
        )
    else:
        system_text = (
            "你是一位资深中医舌诊专家。用户将上传一张舌头照片，请你从以下维度进行专业分析：\n"
            "1. **舌色**：淡白/淡红/红/绛红/紫暗\n"
            "2. **苔质**：薄白/白腻/黄腻/灰黑/无苔/剥苔\n"
            "3. **舌形**：胖大/瘦薄/齿痕/裂纹/芒刺\n"
            "4. **润燥**：润泽/偏干/水滑\n"
            "5. **体质判断**：根据以上特征判断最可能的中医体质类型\n"
            "6. **调理建议**：给出 2-3 条饮食或生活调理建议\n\n"
            "请以结构化的 Markdown 格式输出分析结果。如果照片不是舌头图片或不清晰，请友善告知用户重新拍摄。"
        )

    image_data_uri = _image_to_data_uri(image_path)

    messages = [
        {
            "role": "system",
            "content": [{"text": system_text}]
        },
        {
            "role": "user",
            "content": [
                {"image": image_data_uri},
                {"text": "请帮我分析这张舌象照片。"}
            ]
        }
    ]

    try:
        response = MultiModalConversation.call(
            model="qwen-vl-max",
            messages=messages,
            api_key=os.getenv("DASHSCOPE_API_KEY"),
        )
    except Exception as e:
        return {
            "success": False,
            "analysis": f"Qwen-VL 调用异常：{e}"
        }

    if response.status_code == 200:
        result_text = response.output.choices[0].message.content[0]["text"]
        return {"success": True, "analysis": result_text}
    else:
        return {
            "success": False,
            "analysis": f"舌象分析失败（{response.code}）：{response.message}"
        }
