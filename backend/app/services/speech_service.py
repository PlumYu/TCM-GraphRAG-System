import os
import subprocess
import tempfile
import dashscope
from dashscope.audio.asr import Recognition
from dotenv import load_dotenv

load_dotenv()

dashscope.api_key = os.getenv("DASHSCOPE_API_KEY")


def _convert_to_wav(input_path: str) -> str:
    """将非 wav 音频文件（如 webm/ogg）通过 ffmpeg 转为 16kHz mono wav"""
    wav_path = input_path.rsplit(".", 1)[0] + "_converted.wav"
    try:
        subprocess.run(
            ["ffmpeg", "-y", "-i", input_path, "-ar", "16000", "-ac", "1", "-f", "wav", wav_path],
            capture_output=True, timeout=30, check=True,
        )
        return wav_path
    except (subprocess.CalledProcessError, FileNotFoundError) as e:
        raise RuntimeError(f"ffmpeg 转换失败: {e}")


def speech_to_text(audio_path: str) -> dict:
    """
    使用 DashScope paraformer 将音频文件转为文字。
    自动检测格式，非 wav 文件会先用 ffmpeg 转换。
    """
    converted_path = None
    try:
        ext = os.path.splitext(audio_path)[1].lower()
        if ext not in (".wav",):
            converted_path = _convert_to_wav(audio_path)
            audio_path = converted_path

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
    except RuntimeError as e:
        return {"success": False, "text": str(e)}
    except Exception as e:
        return {"success": False, "text": f"语音识别异常：{str(e)}"}
    finally:
        if converted_path and os.path.exists(converted_path):
            os.unlink(converted_path)
