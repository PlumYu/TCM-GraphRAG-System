import os
import tempfile
from fastapi import APIRouter, UploadFile, File, Depends
from app.deps import get_current_user
from app.models.user import User
from app.services.vision_service import analyze_tongue_image

router = APIRouter()


@router.post("/tongue/analyze")
async def analyze_tongue(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user)
):
    """
    接收舌象照片，调用 Qwen-VL 进行中医舌诊分析
    """
    suffix = os.path.splitext(file.filename)[1] or ".jpg"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = tmp.name

    try:
        result = analyze_tongue_image(tmp_path)
        return result
    finally:
        os.unlink(tmp_path)
