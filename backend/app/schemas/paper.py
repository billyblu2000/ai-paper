from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel


class CodeAssets(BaseModel):
    """代码资产详情"""
    has_weights: bool = False
    has_training_script: bool = False
    has_inference_script: bool = False
    has_dataset: bool = False
    framework: str = "unknown"


class PaperCreate(BaseModel):
    """创建论文请求"""
    arxiv_url: str


class PaperResponse(BaseModel):
    """论文响应"""
    id: int
    arxiv_id: str
    title: str
    authors: List[str]
    summary: str
    pdf_url: str
    arxiv_url: str
    published_at: Optional[datetime]
    
    # AI 审计结果
    ai_score: float
    ai_report: str
    ai_model: str  # 使用的 AI 模型
    tags: List[str]
    
    # 兼容旧字段
    relevance_score: float
    relevance_reason: str
    
    # 链接
    github_url: Optional[str]
    huggingface_url: Optional[str]
    demo_url: Optional[str]
    project_page_url: Optional[str]  # 兼容
    
    code_assets: CodeAssets
    ai_audit_status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class PaperListResponse(BaseModel):
    """论文列表响应"""
    items: List[PaperResponse]
    total: int
    page: int
    page_size: int


class PaperSubmitResponse(BaseModel):
    """提交论文响应"""
    success: bool
    message: str
    paper: Optional[PaperResponse] = None
