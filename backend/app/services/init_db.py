import json
from sqlmodel import Session, select
from ..database import engine
from ..models import SystemConfig


DEFAULT_CONFIGS = {
    "arxiv_categories": ["cs.CV", "cs.LG", "cs.AI"],
    "filter_keywords": ["diffusion", "transformer", "3D generation"],
    "ai_prompt_context": "我关注的研究方向：计算机视觉、深度学习、生成模型。请评估论文与这些方向的相关性。"
}


def init_default_config():
    """初始化默认配置"""
    with Session(engine) as session:
        for key, value in DEFAULT_CONFIGS.items():
            # 检查是否已存在
            statement = select(SystemConfig).where(SystemConfig.key == key)
            existing = session.exec(statement).first()
            
            if not existing:
                config = SystemConfig(
                    key=key,
                    value=json.dumps(value, ensure_ascii=False) if not isinstance(value, str) else value
                )
                session.add(config)
        
        session.commit()
