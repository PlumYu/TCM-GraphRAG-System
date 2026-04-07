import os
import tempfile
from fastapi import APIRouter, UploadFile, File, Depends
from app.deps import get_current_user
from app.models.user import User
from app.services.speech_service import speech_to_text

router = APIRouter()


@router.post("/speech/recognize")
async def recognize_speech(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user)
):
    """
    接收音频文件，调用 DashScope 语音识别返回文本
    """
    suffix = os.path.splitext(file.filename)[1] or ".wav"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = tmp.name

    try:
        result = speech_to_text(tmp_path)
        return result
    finally:
        os.unlink(tmp_path)
