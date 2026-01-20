from datetime import datetime
from typing import Optional
from sqlmodel import SQLModel, Field


class SystemConfig(SQLModel, table=True):
    """系统配置表 - 键值存储"""
    __tablename__ = "system_config"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    key: str = Field(unique=True, index=True, description="配置键名")
    value: str = Field(default="", description="配置值 (JSON 字符串)")
    updated_at: datetime = Field(default_factory=datetime.now, description="更新时间")
