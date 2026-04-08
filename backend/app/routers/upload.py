import os
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File

from app.deps import get_current_admin_user
from app.models.user import User

router = APIRouter()

# 上传根目录
UPLOAD_DIR = Path("/app/uploads")
ALLOWED_IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".gif", ".webp"}
ALLOWED_VIDEO_EXTS = {".mp4", ".webm", ".mov"}
MAX_IMAGE_SIZE = 10 * 1024 * 1024   # 10MB
MAX_VIDEO_SIZE = 100 * 1024 * 1024  # 100MB


@router.post("/admin/upload")
async def upload_file(
    file: UploadFile = File(...),
    admin: User = Depends(get_current_admin_user),
):
    """上传图片或视频文件，返回访问 URL"""
    if not file.filename:
        raise HTTPException(status_code=400, detail="文件名为空")

    ext = os.path.splitext(file.filename)[1].lower()

    if ext in ALLOWED_IMAGE_EXTS:
        subdir = "images"
        max_size = MAX_IMAGE_SIZE
    elif ext in ALLOWED_VIDEO_EXTS:
        subdir = "videos"
        max_size = MAX_VIDEO_SIZE
    else:
        raise HTTPException(
            status_code=400,
            detail=f"不支持的文件格式: {ext}，允许: {ALLOWED_IMAGE_EXTS | ALLOWED_VIDEO_EXTS}",
        )

    # 读取文件内容
    content = await file.read()
    if len(content) > max_size:
        raise HTTPException(
            status_code=400,
            detail=f"文件过大，限制 {max_size // (1024*1024)}MB",
        )

    # 生成唯一文件名
    filename = f"{uuid.uuid4().hex}{ext}"
    save_dir = UPLOAD_DIR / subdir
    save_dir.mkdir(parents=True, exist_ok=True)
    save_path = save_dir / filename

    # 写入文件
    with open(save_path, "wb") as f:
        f.write(content)

    url = f"/uploads/{subdir}/{filename}"
    return {"code": 200, "data": {"url": url}, "message": "上传成功"}
