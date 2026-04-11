import os
import re
import tempfile
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from app.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.services.vision_service import analyze_tongue_image, describe_image

router = APIRouter()

# 九种标准中医体质
CONSTITUTION_TYPES = [
    "气虚质", "阳虚质", "阴虚质", "痰湿质",
    "湿热质", "血瘀质", "气郁质", "特禀质", "平和质"
]


def extract_constitutions(analysis_text: str) -> list[str]:
    """从舌诊分析 Markdown 文本中提取体质类型"""
    found = []
    for c in CONSTITUTION_TYPES:
        if c in analysis_text:
            found.append(c)
    if not found:
        # 尝试匹配"X质"模式
        matches = re.findall(r"([\u4e00-\u9fa5]{1,3}质)", analysis_text)
        for m in matches:
            if m in CONSTITUTION_TYPES:
                found.append(m)
    return found if found else ["体质特征不明显"]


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


@router.post("/tongue/describe")
async def describe_image_endpoint(
    file: UploadFile = File(...),
    prompt: str = "",
    current_user: User = Depends(get_current_user)
):
    """通用图片描述：用于聊天中上传非舌诊图片的场景"""
    suffix = os.path.splitext(file.filename)[1] or ".jpg"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = tmp.name
    try:
        result = describe_image(tmp_path, prompt)
        return result
    finally:
        os.unlink(tmp_path)


INVALID_TONGUE_KEYWORDS = ["不是舌头", "不是舌象", "非舌", "无法识别", "重新拍摄", "重新上传", "不清晰", "无法判断", "请上传"]


@router.post("/tongue/constitution-test")
async def tongue_constitution_test(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user)
):
    """
    舌诊测体质（仅分析，不写库）：上传舌头照片 → Qwen-VL 分析 → 提取体质类型 → 返回结果供前端确认
    """
    suffix = os.path.splitext(file.filename)[1] or ".jpg"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = tmp.name

    try:
        result = analyze_tongue_image(tmp_path, concise=True)
    finally:
        os.unlink(tmp_path)

    if not result.get("success"):
        raise HTTPException(status_code=500, detail=result.get("analysis", "舌象分析失败"))

    analysis_text = result["analysis"]
    is_valid = not any(kw in analysis_text for kw in INVALID_TONGUE_KEYWORDS)
    constitutions = extract_constitutions(analysis_text) if is_valid else []

    return {
        "code": 200,
        "msg": "舌诊分析完成",
        "data": {
            "valid": is_valid,
            "constitutions": constitutions,
            "analysis": analysis_text
        }
    }


class ConstitutionSavePayload(BaseModel):
    constitutions: list[str]


@router.post("/tongue/constitution-save")
async def tongue_constitution_save(
    payload: ConstitutionSavePayload,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    用户确认后，将舌诊体质结果写入档案
    """
    try:
        current_user.constitutions = payload.constitutions
        await db.commit()
        await db.refresh(current_user)
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=f"体质档案更新失败: {str(e)}")

    return {
        "code": 200,
        "msg": "体质档案已更新",
        "data": payload.constitutions
    }
