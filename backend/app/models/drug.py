from sqlalchemy import String, Text, Boolean
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.mixins import TimestampMixin

class Drug(Base, TimestampMixin):
    """
    中药模型
    """
    __tablename__ = "drugs"
    id: Mapped[int] = mapped_column(primary_key=True, index=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), index=True, nullable=False, comment="药品名称")
    ingredients: Mapped[str] = mapped_column(Text, nullable=False, comment="主要成分")
    character: Mapped[str] = mapped_column(Text, nullable=True, comment="性状")
    specification: Mapped[str] = mapped_column(String(255), nullable=True, comment="规格")
    functions: Mapped[str] = mapped_column(Text, nullable=False, comment="主治功能")
    adverse_reactions: Mapped[str] = mapped_column(Text, nullable=True, comment="不良反应")
    precautions: Mapped[str] = mapped_column(Text, nullable=True, comment="注意事项")
    pregnancy_warning: Mapped[bool] = mapped_column(Boolean, default=False, comment="孕妇警告")
    children_warning: Mapped[bool] = mapped_column(Boolean, default=False, comment="儿童警告")
    elderly_warning: Mapped[bool] = mapped_column(Boolean, default=False, comment="老年人警告")
    lactation_warning: Mapped[bool] = mapped_column(Boolean, default=False, comment="哺乳期警告")
    def __repr__(self):
        return f"<Drug(name={self.name})>"