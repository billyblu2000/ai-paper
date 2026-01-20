"""ArXiv API 服务 - 获取论文元数据"""
import re
import httpx
import xml.etree.ElementTree as ET
from datetime import datetime
from typing import Optional
from dataclasses import dataclass


@dataclass
class ArxivPaper:
    """ArXiv 论文元数据"""
    arxiv_id: str
    title: str
    authors: list[str]
    summary: str
    pdf_url: str
    arxiv_url: str
    published_at: datetime
    categories: list[str]


ARXIV_API_BASE = "https://export.arxiv.org/api/query"
ARXIV_NS = {"atom": "http://www.w3.org/2005/Atom"}


def extract_arxiv_id(url_or_id: str) -> Optional[str]:
    """
    从 URL 或字符串中提取 ArXiv ID
    支持格式:
    - https://arxiv.org/abs/2401.12345
    - https://arxiv.org/pdf/2401.12345.pdf
    - arxiv.org/abs/2401.12345
    - 2401.12345
    - 2401.12345v2
    """
    # 清理输入
    url_or_id = url_or_id.strip()
    
    # 匹配 ArXiv ID 格式 (新格式: YYMM.NNNNN 或旧格式: category/NNNNNNN)
    patterns = [
        r"arxiv\.org/(?:abs|pdf)/(\d{4}\.\d{4,5}(?:v\d+)?)",  # 从 URL 提取
        r"arxiv\.org/(?:abs|pdf)/([\w-]+/\d{7}(?:v\d+)?)",    # 旧格式 URL
        r"^(\d{4}\.\d{4,5}(?:v\d+)?)(?:\.pdf)?$",             # 纯 ID (新格式)
        r"^([\w-]+/\d{7}(?:v\d+)?)$",                          # 纯 ID (旧格式)
    ]
    
    for pattern in patterns:
        match = re.search(pattern, url_or_id, re.IGNORECASE)
        if match:
            arxiv_id = match.group(1)
            # 移除版本号后缀以获取基础 ID
            return re.sub(r"v\d+$", "", arxiv_id)
    
    return None


async def fetch_paper_metadata(arxiv_id: str) -> Optional[ArxivPaper]:
    """
    通过 ArXiv API 获取单篇论文的元数据
    """
    query_url = f"{ARXIV_API_BASE}?id_list={arxiv_id}&max_results=1"
    
    async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
        try:
            response = await client.get(query_url)
            response.raise_for_status()
        except httpx.HTTPError as e:
            print(f"ArXiv API 请求失败: {e}")
            return None
    
    return _parse_arxiv_response(response.text, single=True)


async def search_recent_papers(
    categories: list[str],
    keywords: list[str],
    max_results: int = 100
) -> list[ArxivPaper]:
    """
    搜索最近发布的论文
    
    Args:
        categories: ArXiv 分类列表，如 ["cs.CV", "cs.LG"]
        keywords: 关键词列表，用于标题/摘要搜索
        max_results: 最大返回数量
    """
    # 构建搜索查询
    # 分类查询: cat:cs.CV OR cat:cs.LG
    cat_query = " OR ".join([f"cat:{cat}" for cat in categories])
    
    # 关键词查询 (在标题和摘要中搜索)
    if keywords:
        kw_query = " OR ".join([f'all:"{kw}"' for kw in keywords])
        search_query = f"({cat_query}) AND ({kw_query})"
    else:
        search_query = cat_query
    
    # 按提交日期排序，获取最新论文
    query_url = (
        f"{ARXIV_API_BASE}?"
        f"search_query={search_query}&"
        f"sortBy=submittedDate&sortOrder=descending&"
        f"max_results={max_results}"
    )
    
    async with httpx.AsyncClient(timeout=60.0, follow_redirects=True) as client:
        try:
            response = await client.get(query_url)
            response.raise_for_status()
        except httpx.HTTPError as e:
            print(f"ArXiv API 搜索失败: {e}")
            return []
    
    return _parse_arxiv_response(response.text, single=False)


def _parse_arxiv_response(xml_content: str, single: bool = False) -> Optional[ArxivPaper] | list[ArxivPaper]:
    """解析 ArXiv API 的 XML 响应"""
    try:
        root = ET.fromstring(xml_content)
    except ET.ParseError as e:
        print(f"XML 解析失败: {e}")
        return None if single else []
    
    entries = root.findall("atom:entry", ARXIV_NS)
    
    if not entries:
        return None if single else []
    
    papers = []
    for entry in entries:
        paper = _parse_entry(entry)
        if paper:
            papers.append(paper)
    
    if single:
        return papers[0] if papers else None
    return papers


def _parse_entry(entry: ET.Element) -> Optional[ArxivPaper]:
    """解析单个论文条目"""
    try:
        # 提取 ArXiv ID
        id_elem = entry.find("atom:id", ARXIV_NS)
        if id_elem is None or id_elem.text is None:
            return None
        
        # ID 格式: http://arxiv.org/abs/2401.12345v1
        arxiv_id = id_elem.text.split("/abs/")[-1]
        arxiv_id = re.sub(r"v\d+$", "", arxiv_id)  # 移除版本号
        
        # 标题 (移除换行和多余空格)
        title_elem = entry.find("atom:title", ARXIV_NS)
        title = title_elem.text.strip().replace("\n", " ") if title_elem is not None and title_elem.text else ""
        title = re.sub(r"\s+", " ", title)
        
        # 摘要
        summary_elem = entry.find("atom:summary", ARXIV_NS)
        summary = summary_elem.text.strip() if summary_elem is not None and summary_elem.text else ""
        summary = re.sub(r"\s+", " ", summary)
        
        # 作者列表
        authors = []
        for author in entry.findall("atom:author", ARXIV_NS):
            name_elem = author.find("atom:name", ARXIV_NS)
            if name_elem is not None and name_elem.text:
                authors.append(name_elem.text.strip())
        
        # PDF 链接
        pdf_url = f"https://arxiv.org/pdf/{arxiv_id}.pdf"
        arxiv_url = f"https://arxiv.org/abs/{arxiv_id}"
        
        # 发布时间
        published_elem = entry.find("atom:published", ARXIV_NS)
        published_at = datetime.now()
        if published_elem is not None and published_elem.text:
            try:
                published_at = datetime.fromisoformat(published_elem.text.replace("Z", "+00:00"))
            except ValueError:
                pass
        
        # 分类
        categories = []
        for category in entry.findall("atom:category", ARXIV_NS):
            term = category.get("term")
            if term:
                categories.append(term)
        
        return ArxivPaper(
            arxiv_id=arxiv_id,
            title=title,
            authors=authors,
            summary=summary,
            pdf_url=pdf_url,
            arxiv_url=arxiv_url,
            published_at=published_at,
            categories=categories
        )
    except Exception as e:
        print(f"解析论文条目失败: {e}")
        return None
