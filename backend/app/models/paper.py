from datetime import datetime
from typing import Optional
from sqlmodel import SQLModel, Field


class Paper(SQLModel, table=True):
    """论文表"""
    __tablename__ = "paper"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    arxiv_id: str = Field(unique=True, index=True, description="ArXiv ID")
    title: str = Field(description="论文标题")
    authors: str = Field(default="[]", description="作者列表 (JSON)")
    summary: str = Field(default="", description="摘要")
    pdf_url: str = Field(default="", description="PDF 链接")
    arxiv_url: str = Field(default="", description="ArXiv 页面链接")
    published_at: Optional[datetime] = Field(default=None, description="发布时间")
    
    # AI 审计结果
    ai_score: float = Field(default=0.0, description="AI 综合评分 (0-100)")
    ai_report: str = Field(default="", description="AI 详细分析报告 (Markdown)")
    ai_model: str = Field(default="", description="生成报告使用的 AI 模型")
    tags: str = Field(default="[]", description="标签 (JSON 数组)")
    
    # 兼容旧字段（保留用于渐进迁移）
    relevance_score: float = Field(default=0.0, description="[废弃] 相关性分数")
    relevance_reason: str = Field(default="", description="[废弃] 相关性理由")
    
    # 代码资源链接（支持多个）
    github_url: Optional[str] = Field(default=None, description="主 GitHub 仓库链接")
    huggingface_url: Optional[str] = Field(default=None, description="HuggingFace 链接")
    demo_url: Optional[str] = Field(default=None, description="Demo 演示链接")
    project_page_url: Optional[str] = Field(default=None, description="[废弃] 项目主页链接")
    
    # 代码资产
    code_assets: str = Field(default="{}", description="代码资产详情 (JSON)")
    
    # 状态
    ai_audit_status: str = Field(default="pending", description="AI 审计状态: pending/completed/failed")
    
    # 时间戳
    created_at: datetime = Field(default_factory=datetime.now, description="入库时间")
    updated_at: datetime = Field(default_factory=datetime.now, description="更新时间")
