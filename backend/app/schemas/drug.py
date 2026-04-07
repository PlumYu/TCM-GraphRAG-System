# backend/app/schemas/drug.py
from pydantic import BaseModel
from typing import Optional
from datetime import datetime

# 基础模型：无论读还是写，这些字段都通用
class DrugBase(BaseModel):
    name: str
    ingredients: Optional[str] = None
    functions: Optional[str] = None
    
# 返回给前端的模型：包含数据库里的 ID 和创建时间
class DrugOut(DrugBase):
    id: int
    specification: Optional[str] = None
    character: Optional[str] = None
    adverse_reactions: Optional[str] = None
    precautions: Optional[str] = None
    pregnancy_warning: bool = False
    children_warning: bool = False
    elderly_warning: bool = False
    lactation_warning: bool = False

    class Config:
        # 允许从 ORM 对象 (SQLAlchemy) 直接读取数据
        from_attributes = True