from sqlalchemy.orm import DeclarativeBase

class Base(DeclarativeBase):
    """
    SQLAlchemy 2.0 的声明式基类。
    
    作用：
    1. 所有的数据库模型（User, History等）都要继承这个类。
    2. 它会自动收集所有继承者的信息，用于生成数据库表结构。
    3. 相当于以前版本的 declarative_base()。
    """
    pass
