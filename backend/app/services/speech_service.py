import os
import dashscope
from dashscope.audio.asr import Recognition
from dotenv import load_dotenv

load_dotenv()

dashscope.api_key = os.getenv("DASHSCOPE_API_KEY")


def speech_to_text(audio_path: str) -> dict:
    """
    使用 DashScope paraformer 将音频文件转为文字
    """
    try:
        recognition = Recognition(
            model="paraformer-realtime-v2",
            format="wav",
            sample_rate=16000,
            callback=None,
        )
        result = recognition.call(audio_path)
        if result.status_code == 200:
            sentences = result.get_sentence()
            if sentences:
                text = "".join([s["text"] for s in sentences])
                return {"success": True, "text": text}
            return {"success": True, "text": ""}
        else:
            return {"success": False, "text": f"语音识别失败：{result.message}"}
    except Exception as e:
        return {"success": False, "text": f"语音识别异常：{str(e)}"}
