from typing import List, Optional, Any
from pydantic import BaseModel


class SettingsUpdate(BaseModel):
    """更新设置请求"""
    key: str
    value: Any


class SettingsResponse(BaseModel):
    """设置响应"""
    arxiv_categories: List[str]
    filter_keywords: List[str]
    ai_prompt_context: str


class SettingItem(BaseModel):
    """单个设置项"""
    key: str
    value: Any
