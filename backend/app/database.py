from sqlmodel import SQLModel, create_engine, Session
from .config import get_settings

settings = get_settings()

# SQLite 需要 check_same_thread=False 以支持多线程
connect_args = {"check_same_thread": False}
engine = create_engine(
    settings.database_url,
    echo=False,
    connect_args=connect_args
)


def create_db_and_tables():
    """创建数据库和所有表"""
    SQLModel.metadata.create_all(engine)


def get_session():
    """获取数据库会话的依赖注入"""
    with Session(engine) as session:
        yield session
