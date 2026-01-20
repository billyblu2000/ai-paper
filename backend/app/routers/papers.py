import json
import asyncio
import logging
from typing import Optional, AsyncGenerator, List
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlmodel import Session, select, func

from ..database import get_session
from ..models import Paper, SystemConfig
from ..schemas import PaperCreate, PaperResponse, PaperListResponse, PaperSubmitResponse
from ..services.arxiv import extract_arxiv_id, fetch_paper_metadata
from ..services.pdf import download_and_extract_text
from ..services.ai_service import extract_links, audit_paper_full
from ..services.scraper import fetch_resource, classify_url

logger = logging.getLogger(__name__)

router = APIRouter()


def paper_to_response(paper: Paper) -> PaperResponse:
    """将 Paper 模型转换为响应格式"""
    code_assets = json.loads(paper.code_assets) if paper.code_assets else {}
    
    return PaperResponse(
        id=paper.id,
        arxiv_id=paper.arxiv_id,
        title=paper.title,
        authors=json.loads(paper.authors) if paper.authors else [],
        summary=paper.summary,
        pdf_url=paper.pdf_url,
        arxiv_url=paper.arxiv_url,
        published_at=paper.published_at,
        # AI 审计结果
        ai_score=getattr(paper, 'ai_score', 0.0) or 0.0,
        ai_report=getattr(paper, 'ai_report', '') or '',
        ai_model=getattr(paper, 'ai_model', '') or '',
        # 兼容旧字段
        relevance_score=paper.relevance_score or 0.0,
        relevance_reason=paper.relevance_reason or '',
        tags=json.loads(paper.tags) if paper.tags else [],
        github_url=paper.github_url,
        huggingface_url=getattr(paper, 'huggingface_url', None),
        demo_url=getattr(paper, 'demo_url', None),
        project_page_url=paper.project_page_url,  # 兼容
        code_assets=code_assets,
        ai_audit_status=paper.ai_audit_status,
        created_at=paper.created_at,
        updated_at=paper.updated_at,
    )


def get_ai_prompt_context(session: Session) -> str:
    """获取 AI 提示词上下文"""
    statement = select(SystemConfig).where(SystemConfig.key == "ai_prompt_context")
    config = session.exec(statement).first()
    if config:
        try:
            return json.loads(config.value) if config.value.startswith('"') else config.value
        except json.JSONDecodeError:
            return config.value
    return ""


def sse_message(event: str, data: dict) -> str:
    """格式化 SSE 消息"""
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


async def fetch_all_resources(links) -> List[dict]:
    """并行爬取所有资源链接"""
    resources = []
    all_urls = []
    
    # 收集所有 URL
    for url in links.github_urls[:3]:
        all_urls.append(url)
    for url in links.huggingface_urls[:3]:
        all_urls.append(url)
    for url in links.demo_urls[:2]:
        all_urls.append(url)
    
    if not all_urls:
        return resources
    
    # 并行爬取
    tasks = [fetch_resource(url) for url in all_urls]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    for result in results:
        if isinstance(result, Exception):
            logger.warning(f"爬取资源失败: {result}")
            continue
        if result.content:
            resources.append({
                "type": result.resource_type,
                "url": result.url,
                "content": result.content,
                "description": result.description
            })
    
    return resources


async def submit_paper_stream(arxiv_url: str, session: Session) -> AsyncGenerator[str, None]:
    """流式提交论文，返回进度更新（7 步流程）"""
    
    try:
        # Step 1: 解析 URL
        yield sse_message("progress", {"step": 1, "total": 7, "message": "解析 ArXiv 链接..."})
        await asyncio.sleep(0.1)
        
        arxiv_id = extract_arxiv_id(arxiv_url)
        if not arxiv_id:
            yield sse_message("error", {"message": "无效的 ArXiv URL 格式"})
            return
        
        # Step 2: 检查重复
        yield sse_message("progress", {"step": 2, "total": 7, "message": "检查论文是否已存在..."})
        await asyncio.sleep(0.1)
        
        existing = session.exec(
            select(Paper).where(Paper.arxiv_id == arxiv_id)
        ).first()
        if existing:
            yield sse_message("error", {"message": f"论文已存在", "paper": paper_to_response(existing).model_dump(mode='json')})
            return
        
        # Step 3: 获取元数据
        yield sse_message("progress", {"step": 3, "total": 7, "message": "从 ArXiv 获取论文信息..."})
        
        metadata = await fetch_paper_metadata(arxiv_id)
        if not metadata:
            yield sse_message("error", {"message": "无法从 ArXiv 获取论文信息"})
            return
        
        yield sse_message("progress", {"step": 3, "total": 7, "message": f"获取成功: {metadata.title[:40]}..."})
        await asyncio.sleep(0.2)
        
        # 创建论文记录
        paper = Paper(
            arxiv_id=metadata.arxiv_id,
            title=metadata.title,
            authors=json.dumps(metadata.authors, ensure_ascii=False),
            summary=metadata.summary,
            pdf_url=metadata.pdf_url,
            arxiv_url=metadata.arxiv_url,
            published_at=metadata.published_at,
            ai_audit_status="pending"
        )
        session.add(paper)
        session.commit()
        session.refresh(paper)
        
        # Step 4: 下载 PDF
        yield sse_message("progress", {"step": 4, "total": 7, "message": "下载并解析 PDF 论文全文..."})
        
        pdf_text = await download_and_extract_text(metadata.pdf_url)
        if not pdf_text:
            paper.ai_audit_status = "failed"
            paper.ai_report = "PDF 下载或文本提取失败"
            session.commit()
            yield sse_message("complete", {
                "success": True,
                "message": "论文已添加，但 PDF 处理失败",
                "paper": paper_to_response(paper).model_dump(mode='json')
            })
            return
        
        yield sse_message("progress", {"step": 4, "total": 7, "message": f"PDF 解析完成，提取了 {len(pdf_text)} 字符"})
        await asyncio.sleep(0.2)
        
        # Step 5: AI 提取链接
        yield sse_message("progress", {"step": 5, "total": 7, "message": "AI 正在从论文中提取代码、权重、演示链接..."})
        
        extracted_links = None
        github_url = None
        huggingface_url = None
        demo_url = None
        
        try:
            link_result = await extract_links(
                title=metadata.title,
                summary=metadata.summary,
                pdf_text=pdf_text
            )
            
            if link_result.success:
                extracted_links = link_result.links
                
                # 取第一个作为主链接
                if extracted_links.github_urls:
                    github_url = extracted_links.github_urls[0]
                if extracted_links.huggingface_urls:
                    huggingface_url = extracted_links.huggingface_urls[0]
                if extracted_links.demo_urls:
                    demo_url = extracted_links.demo_urls[0]
                
                # 统计找到的链接
                found_parts = []
                if extracted_links.github_urls:
                    found_parts.append(f"{len(extracted_links.github_urls)} GitHub")
                if extracted_links.huggingface_urls:
                    found_parts.append(f"{len(extracted_links.huggingface_urls)} HuggingFace")
                if extracted_links.demo_urls:
                    found_parts.append(f"{len(extracted_links.demo_urls)} Demo")
                
                if found_parts:
                    yield sse_message("progress", {"step": 5, "total": 7, "message": f"找到链接: {', '.join(found_parts)}"})
                else:
                    yield sse_message("progress", {"step": 5, "total": 7, "message": "未在论文中找到代码链接"})
            else:
                logger.warning(f"链接提取失败: {link_result.error_message}")
                yield sse_message("progress", {"step": 5, "total": 7, "message": f"链接提取失败，继续分析..."})
        except Exception as e:
            logger.error(f"链接提取异常: {e}")
            yield sse_message("progress", {"step": 5, "total": 7, "message": f"链接提取异常，继续分析..."})
        
        await asyncio.sleep(0.2)
        
        # Step 6: 爬取所有资源
        yield sse_message("progress", {"step": 6, "total": 7, "message": "获取 GitHub、HuggingFace 和演示页面内容..."})
        
        resources = []
        try:
            if extracted_links:
                resources = await fetch_all_resources(extracted_links)
                
                if resources:
                    resource_summary = [f"{r['type']}" for r in resources]
                    yield sse_message("progress", {"step": 6, "total": 7, "message": f"成功获取 {len(resources)} 个资源: {', '.join(resource_summary)}"})
                else:
                    yield sse_message("progress", {"step": 6, "total": 7, "message": "无法获取资源内容或无链接可获取"})
            else:
                yield sse_message("progress", {"step": 6, "total": 7, "message": "无链接可获取，跳过"})
        except Exception as e:
            logger.error(f"爬取资源异常: {e}")
            yield sse_message("progress", {"step": 6, "total": 7, "message": f"获取资源失败: {str(e)[:50]}..."})
        
        await asyncio.sleep(0.2)
        
        # Step 7: AI 综合分析
        yield sse_message("progress", {"step": 7, "total": 7, "message": "AI 正在综合分析，生成详细报告..."})
        
        try:
            ai_context = get_ai_prompt_context(session)
            audit_result = await audit_paper_full(
                title=metadata.title,
                summary=metadata.summary,
                pdf_text=pdf_text,
                resources=resources,
                ai_prompt_context=ai_context
            )
            
            # 更新论文记录
            if audit_result.success:
                paper.ai_score = audit_result.ai_score
                paper.ai_report = audit_result.ai_report
                paper.ai_model = audit_result.model_used  # 记录使用的模型
                # 兼容旧字段
                paper.relevance_score = audit_result.ai_score / 100.0
                paper.relevance_reason = audit_result.ai_report[:500] if audit_result.ai_report else ""
                
                paper.tags = json.dumps(audit_result.tags, ensure_ascii=False)
                paper.github_url = github_url
                paper.huggingface_url = huggingface_url
                paper.demo_url = demo_url
                paper.project_page_url = demo_url  # 兼容
                paper.code_assets = json.dumps({
                    "has_weights": audit_result.code_assets.has_weights,
                    "has_training_script": audit_result.code_assets.has_training_script,
                    "has_inference_script": audit_result.code_assets.has_inference_script,
                    "has_dataset": audit_result.code_assets.has_dataset,
                    "framework": audit_result.code_assets.framework
                }, ensure_ascii=False)
                paper.ai_audit_status = "completed"
                message = "论文添加成功"
                
                yield sse_message("progress", {"step": 7, "total": 7, "message": f"AI 评估完成，评分: {int(audit_result.ai_score)} (模型: {audit_result.model_used})"})
            else:
                paper.ai_audit_status = "failed"
                paper.ai_report = audit_result.error_message
                paper.github_url = github_url
                paper.huggingface_url = huggingface_url
                paper.demo_url = demo_url
                message = f"AI 审计失败: {audit_result.error_message}"
                logger.warning(f"AI 审计失败: {audit_result.error_message}")
        except Exception as e:
            logger.error(f"AI 审计异常: {e}")
            paper.ai_audit_status = "failed"
            paper.ai_report = f"AI 审计异常: {str(e)}"
            paper.github_url = github_url
            paper.huggingface_url = huggingface_url
            paper.demo_url = demo_url
            message = f"AI 审计异常: {str(e)}"
        
        paper.updated_at = datetime.now()
        session.commit()
        session.refresh(paper)
        
        await asyncio.sleep(0.2)
        yield sse_message("complete", {
            "success": True,
            "message": message,
            "paper": paper_to_response(paper).model_dump(mode='json')
        })
        
    except Exception as e:
        logger.error(f"流式处理全局异常: {e}", exc_info=True)
        yield sse_message("error", {"message": f"处理过程中发生错误: {str(e)}"})
        return


@router.post("/stream")
async def submit_paper_sse(
    data: PaperCreate,
    session: Session = Depends(get_session)
):
    """流式提交论文 (SSE)"""
    return StreamingResponse(
        submit_paper_stream(data.arxiv_url, session),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        }
    )


@router.post("", response_model=PaperSubmitResponse)
async def submit_paper(
    data: PaperCreate,
    session: Session = Depends(get_session)
):
    """手动提交论文（非流式）"""
    arxiv_id = extract_arxiv_id(data.arxiv_url)
    if not arxiv_id:
        return PaperSubmitResponse(success=False, message="无效的 ArXiv URL 格式", paper=None)
    
    existing = session.exec(select(Paper).where(Paper.arxiv_id == arxiv_id)).first()
    if existing:
        return PaperSubmitResponse(success=False, message=f"论文已存在 (ID: {existing.id})", paper=paper_to_response(existing))
    
    metadata = await fetch_paper_metadata(arxiv_id)
    if not metadata:
        return PaperSubmitResponse(success=False, message="无法从 ArXiv 获取论文信息", paper=None)
    
    paper = Paper(
        arxiv_id=metadata.arxiv_id,
        title=metadata.title,
        authors=json.dumps(metadata.authors, ensure_ascii=False),
        summary=metadata.summary,
        pdf_url=metadata.pdf_url,
        arxiv_url=metadata.arxiv_url,
        published_at=metadata.published_at,
        ai_audit_status="pending"
    )
    session.add(paper)
    session.commit()
    session.refresh(paper)
    
    pdf_text = await download_and_extract_text(metadata.pdf_url)
    if not pdf_text:
        paper.ai_audit_status = "failed"
        paper.ai_report = "PDF 下载或文本提取失败"
        session.commit()
        return PaperSubmitResponse(success=True, message="论文已添加，但 PDF 处理失败", paper=paper_to_response(paper))
    
    # 提取链接
    link_result = await extract_links(title=metadata.title, summary=metadata.summary, pdf_text=pdf_text)
    
    github_url = None
    huggingface_url = None
    demo_url = None
    resources = []
    
    if link_result.success:
        extracted_links = link_result.links
        if extracted_links.github_urls:
            github_url = extracted_links.github_urls[0]
        if extracted_links.huggingface_urls:
            huggingface_url = extracted_links.huggingface_urls[0]
        if extracted_links.demo_urls:
            demo_url = extracted_links.demo_urls[0]
        resources = await fetch_all_resources(extracted_links)
    
    # AI 分析
    ai_context = get_ai_prompt_context(session)
    audit_result = await audit_paper_full(
        title=metadata.title,
        summary=metadata.summary,
        pdf_text=pdf_text,
        resources=resources,
        ai_prompt_context=ai_context
    )
    
    if audit_result.success:
        paper.ai_score = audit_result.ai_score
        paper.ai_report = audit_result.ai_report
        paper.relevance_score = audit_result.ai_score / 100.0
        paper.relevance_reason = audit_result.ai_report[:500] if audit_result.ai_report else ""
        paper.tags = json.dumps(audit_result.tags, ensure_ascii=False)
        paper.github_url = github_url
        paper.huggingface_url = huggingface_url
        paper.demo_url = demo_url
        paper.project_page_url = demo_url
        paper.code_assets = json.dumps({
            "has_weights": audit_result.code_assets.has_weights,
            "has_training_script": audit_result.code_assets.has_training_script,
            "has_inference_script": audit_result.code_assets.has_inference_script,
            "has_dataset": audit_result.code_assets.has_dataset,
            "framework": audit_result.code_assets.framework
        }, ensure_ascii=False)
        paper.ai_audit_status = "completed"
        message = "论文添加成功，AI 审计完成"
    else:
        paper.ai_audit_status = "failed"
        paper.ai_report = audit_result.error_message
        message = f"论文已添加，但 AI 审计失败: {audit_result.error_message}"
    
    paper.updated_at = datetime.now()
    session.commit()
    session.refresh(paper)
    
    return PaperSubmitResponse(success=True, message=message, paper=paper_to_response(paper))


@router.get("", response_model=PaperListResponse)
async def list_papers(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    sort_by: str = Query("ai_score", pattern="^(ai_score|relevance_score|created_at|published_at)$"),
    sort_order: str = Query("desc", pattern="^(asc|desc)$"),
    tag: Optional[str] = None,
    search: Optional[str] = None,
    session: Session = Depends(get_session)
):
    """获取论文列表"""
    statement = select(Paper)
    
    if search:
        statement = statement.where(
            (Paper.title.contains(search)) | (Paper.summary.contains(search))
        )
    
    if tag:
        statement = statement.where(Paper.tags.contains(f'"{tag}"'))
    
    count_statement = select(func.count()).select_from(statement.subquery())
    total = session.exec(count_statement).one()
    
    # 兼容 ai_score 排序
    if sort_by == "ai_score":
        # 如果数据库还没有 ai_score 字段，回退到 relevance_score
        try:
            order_column = getattr(Paper, sort_by)
        except AttributeError:
            order_column = Paper.relevance_score
    else:
        order_column = getattr(Paper, sort_by)
    
    if sort_order == "desc":
        statement = statement.order_by(order_column.desc())
    else:
        statement = statement.order_by(order_column.asc())
    
    statement = statement.offset((page - 1) * page_size).limit(page_size)
    
    papers = session.exec(statement).all()
    
    return PaperListResponse(
        items=[paper_to_response(p) for p in papers],
        total=total,
        page=page,
        page_size=page_size
    )


@router.get("/{paper_id}", response_model=PaperResponse)
async def get_paper(
    paper_id: int,
    session: Session = Depends(get_session)
):
    """获取单篇论文详情"""
    paper = session.get(Paper, paper_id)
    if not paper:
        raise HTTPException(status_code=404, detail="论文不存在")
    return paper_to_response(paper)


@router.delete("/{paper_id}")
async def delete_paper(
    paper_id: int,
    session: Session = Depends(get_session)
):
    """删除论文"""
    paper = session.get(Paper, paper_id)
    if not paper:
        raise HTTPException(status_code=404, detail="论文不存在")
    
    session.delete(paper)
    session.commit()
    
    return {"success": True, "message": "删除成功"}


@router.post("/{paper_id}/re-audit")
async def re_audit_paper(
    paper_id: int,
    session: Session = Depends(get_session)
):
    """重新审计单篇论文"""
    paper = session.get(Paper, paper_id)
    if not paper:
        raise HTTPException(status_code=404, detail="论文不存在")
    
    pdf_text = await download_and_extract_text(paper.pdf_url)
    if not pdf_text:
        return {"success": False, "message": "PDF 下载或文本提取失败"}
    
    # 提取链接
    link_result = await extract_links(title=paper.title, summary=paper.summary, pdf_text=pdf_text)
    
    github_url = None
    huggingface_url = None
    demo_url = None
    resources = []
    
    if link_result.success:
        extracted_links = link_result.links
        if extracted_links.github_urls:
            github_url = extracted_links.github_urls[0]
        if extracted_links.huggingface_urls:
            huggingface_url = extracted_links.huggingface_urls[0]
        if extracted_links.demo_urls:
            demo_url = extracted_links.demo_urls[0]
        resources = await fetch_all_resources(extracted_links)
    
    # AI 分析
    ai_context = get_ai_prompt_context(session)
    audit_result = await audit_paper_full(
        title=paper.title,
        summary=paper.summary,
        pdf_text=pdf_text,
        resources=resources,
        ai_prompt_context=ai_context
    )
    
    if audit_result.success:
        paper.ai_score = audit_result.ai_score
        paper.ai_report = audit_result.ai_report
        paper.relevance_score = audit_result.ai_score / 100.0
        paper.relevance_reason = audit_result.ai_report[:500] if audit_result.ai_report else ""
        paper.tags = json.dumps(audit_result.tags, ensure_ascii=False)
        paper.github_url = github_url
        paper.huggingface_url = huggingface_url
        paper.demo_url = demo_url
        paper.project_page_url = demo_url
        paper.code_assets = json.dumps({
            "has_weights": audit_result.code_assets.has_weights,
            "has_training_script": audit_result.code_assets.has_training_script,
            "has_inference_script": audit_result.code_assets.has_inference_script,
            "has_dataset": audit_result.code_assets.has_dataset,
            "framework": audit_result.code_assets.framework
        }, ensure_ascii=False)
        paper.ai_audit_status = "completed"
        paper.updated_at = datetime.now()
        session.commit()
        return {"success": True, "message": "重新审计完成"}
    else:
        paper.ai_audit_status = "failed"
        paper.ai_report = audit_result.error_message
        paper.updated_at = datetime.now()
        session.commit()
        return {"success": False, "message": f"审计失败: {audit_result.error_message}"}
