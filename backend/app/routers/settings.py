import json
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from ..database import get_session
from ..models import SystemConfig
from ..schemas import SettingsUpdate, SettingsResponse

router = APIRouter()


@router.get("", response_model=SettingsResponse)
async def get_settings(session: Session = Depends(get_session)):
    """获取所有设置"""
    result = {
        "arxiv_categories": [],
        "filter_keywords": [],
        "ai_prompt_context": ""
    }
    
    statement = select(SystemConfig)
    configs = session.exec(statement).all()
    
    for config in configs:
        if config.key in result:
            try:
                value = json.loads(config.value)
            except json.JSONDecodeError:
                value = config.value
            result[config.key] = value
    
    return SettingsResponse(**result)


@router.patch("")
async def update_settings(
    data: SettingsUpdate,
    session: Session = Depends(get_session)
):
    """更新设置"""
    valid_keys = ["arxiv_categories", "filter_keywords", "ai_prompt_context"]
    if data.key not in valid_keys:
        raise HTTPException(status_code=400, detail=f"无效的配置键: {data.key}")
    
    statement = select(SystemConfig).where(SystemConfig.key == data.key)
    config = session.exec(statement).first()
    
    # 序列化值
    if isinstance(data.value, (list, dict)):
        value_str = json.dumps(data.value, ensure_ascii=False)
    else:
        value_str = str(data.value)
    
    if config:
        config.value = value_str
        config.updated_at = datetime.now()
    else:
        config = SystemConfig(key=data.key, value=value_str)
        session.add(config)
    
    session.commit()
    
    return {"success": True, "message": "设置已更新"}
