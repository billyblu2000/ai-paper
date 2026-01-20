"""网页爬取服务 - 获取 GitHub、HuggingFace 和项目页面内容"""
import re
import httpx
import logging
from typing import Optional, List
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class ResourceInfo:
    """通用资源信息"""
    url: str = ""
    resource_type: str = ""  # github, huggingface_model, huggingface_space, demo, other
    content: str = ""
    description: str = ""
    error: str = ""


@dataclass
class ExtractedLinks:
    """从论文中提取的链接"""
    github_urls: List[str] = field(default_factory=list)
    huggingface_urls: List[str] = field(default_factory=list)
    demo_urls: List[str] = field(default_factory=list)


async def fetch_github_info(github_url: str) -> ResourceInfo:
    """
    获取 GitHub 仓库的 README 和文件结构
    """
    result = ResourceInfo(url=github_url, resource_type="github")
    
    # 解析仓库信息
    match = re.match(r'https?://github\.com/([^/]+)/([^/]+)/?', github_url)
    if not match:
        result.error = "无效的 GitHub URL 格式"
        return result
    
    owner, repo = match.groups()
    repo = repo.rstrip('.git')
    
    content_parts = []
    
    async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
        headers = {
            'Accept': 'application/vnd.github.v3+json',
            'User-Agent': 'PaperFlow-Bot/1.0'
        }
        
        # 1. 获取仓库基本信息
        try:
            repo_url = f"https://api.github.com/repos/{owner}/{repo}"
            response = await client.get(repo_url, headers=headers)
            if response.status_code == 200:
                data = response.json()
                result.description = data.get('description', '') or ''
                stars = data.get('stargazers_count', 0)
                content_parts.append(f"[仓库描述] {result.description}")
                content_parts.append(f"[Stars] {stars}")
        except Exception as e:
            logger.warning(f"获取仓库信息失败: {e}")
        
        # 2. 获取 README
        readme_variants = ['README.md', 'readme.md', 'Readme.md', 'README.rst', 'README.txt', 'README']
        for readme_name in readme_variants:
            try:
                for branch in ['main', 'master']:
                    raw_url = f"https://raw.githubusercontent.com/{owner}/{repo}/{branch}/{readme_name}"
                    response = await client.get(raw_url)
                    if response.status_code == 200:
                        readme_content = response.text[:30000]
                        content_parts.append(f"[README]\n{readme_content}")
                        break
                else:
                    continue
                break
            except Exception:
                continue
        
        # 3. 获取文件树
        try:
            for branch in ['main', 'master']:
                tree_url = f"https://api.github.com/repos/{owner}/{repo}/git/trees/{branch}?recursive=1"
                response = await client.get(tree_url, headers=headers)
                if response.status_code == 200:
                    data = response.json()
                    tree = data.get('tree', [])
                    
                    # 过滤重要文件
                    important_patterns = [
                        r'^README', r'^requirements\.txt$', r'^setup\.py$', r'^pyproject\.toml$',
                        r'^train', r'^test', r'^eval', r'^infer', r'^predict', r'^demo', r'^model',
                        r'^config', r'^data', r'^scripts?/', r'^src/', r'^checkpoints?/',
                        r'^weights?/', r'^pretrained/', r'\.py$', r'\.ipynb$', r'^Dockerfile$',
                    ]
                    
                    important_files = []
                    for item in tree:
                        path = item.get('path', '')
                        if path.count('/') > 2:
                            continue
                        for pattern in important_patterns:
                            if re.search(pattern, path, re.IGNORECASE):
                                important_files.append(path)
                                break
                    
                    important_files = sorted(set(important_files))[:80]
                    if important_files:
                        content_parts.append(f"[文件结构]\n" + '\n'.join(important_files))
                    break
        except Exception as e:
            logger.warning(f"获取文件树失败: {e}")
    
    result.content = '\n\n'.join(content_parts)
    return result


async def fetch_huggingface_info(hf_url: str) -> ResourceInfo:
    """
    获取 HuggingFace 模型/Space 信息
    """
    result = ResourceInfo(url=hf_url)
    
    # 判断类型：Model 还是 Space
    if '/spaces/' in hf_url.lower():
        result.resource_type = "huggingface_space"
        match = re.match(r'https?://huggingface\.co/spaces/([^/]+/[^/]+)', hf_url)
    else:
        result.resource_type = "huggingface_model"
        match = re.match(r'https?://huggingface\.co/([^/]+/[^/]+)', hf_url)
        if not match:
            match = re.match(r'https?://huggingface\.co/([^/]+)', hf_url)
    
    if not match:
        result.error = "无效的 HuggingFace URL 格式"
        return result
    
    repo_id = match.group(1).rstrip('/')
    content_parts = []
    
    async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
        headers = {'User-Agent': 'PaperFlow-Bot/1.0'}
        
        # 获取模型/Space 信息 API
        if result.resource_type == "huggingface_space":
            api_url = f"https://huggingface.co/api/spaces/{repo_id}"
        else:
            api_url = f"https://huggingface.co/api/models/{repo_id}"
        
        try:
            response = await client.get(api_url, headers=headers)
            if response.status_code == 200:
                data = response.json()
                
                # 模型信息
                if result.resource_type == "huggingface_model":
                    result.description = data.get('description', '') or data.get('cardData', {}).get('description', '')
                    downloads = data.get('downloads', 0)
                    likes = data.get('likes', 0)
                    tags = data.get('tags', [])
                    pipeline_tag = data.get('pipeline_tag', '')
                    
                    content_parts.append(f"[模型ID] {repo_id}")
                    content_parts.append(f"[类型] {pipeline_tag}")
                    content_parts.append(f"[下载量] {downloads}, [点赞] {likes}")
                    content_parts.append(f"[标签] {', '.join(tags[:10])}")
                else:
                    # Space 信息
                    result.description = data.get('cardData', {}).get('title', repo_id)
                    sdk = data.get('sdk', 'unknown')
                    content_parts.append(f"[Space ID] {repo_id}")
                    content_parts.append(f"[SDK] {sdk}")
        except Exception as e:
            logger.warning(f"获取 HuggingFace API 信息失败: {e}")
        
        # 获取 README/Model Card
        readme_url = f"https://huggingface.co/{repo_id}/raw/main/README.md"
        try:
            response = await client.get(readme_url, headers=headers)
            if response.status_code == 200:
                readme = response.text[:20000]
                content_parts.append(f"[README/Model Card]\n{readme}")
        except Exception as e:
            logger.warning(f"获取 HuggingFace README 失败: {e}")
    
    result.content = '\n\n'.join(content_parts)
    return result


async def fetch_webpage_text(url: str) -> ResourceInfo:
    """
    获取普通网页的文本内容
    """
    result = ResourceInfo(url=url, resource_type="demo")
    
    try:
        async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            response = await client.get(url, headers=headers)
            response.raise_for_status()
            
            html = response.text
            
            # 提取 title
            title_match = re.search(r'<title[^>]*>([^<]+)</title>', html, re.IGNORECASE)
            title = title_match.group(1).strip() if title_match else ""
            result.description = title
            
            # 移除 script 和 style
            html = re.sub(r'<script[^>]*>[\s\S]*?</script>', '', html, flags=re.IGNORECASE)
            html = re.sub(r'<style[^>]*>[\s\S]*?</style>', '', html, flags=re.IGNORECASE)
            html = re.sub(r'<[^>]+>', ' ', html)
            text = re.sub(r'\s+', ' ', html).strip()
            
            result.content = f"[页面标题] {title}\n[页面内容]\n{text[:20000]}"
            
    except Exception as e:
        result.error = str(e)
    
    return result


def classify_url(url: str) -> str:
    """
    判断 URL 类型
    
    Returns:
        github, huggingface_model, huggingface_space, demo, unknown
    """
    if not url:
        return "unknown"
    
    url_lower = url.lower()
    
    if 'github.com' in url_lower:
        return "github"
    elif 'huggingface.co/spaces' in url_lower:
        return "huggingface_space"
    elif 'huggingface.co' in url_lower:
        return "huggingface_model"
    elif any(x in url_lower for x in ['demo', 'app', 'playground', 'gradio', 'streamlit']):
        return "demo"
    else:
        return "demo"  # 默认当作 demo 页面


async def fetch_resource(url: str) -> ResourceInfo:
    """
    根据 URL 类型自动选择爬取方法
    """
    url_type = classify_url(url)
    
    logger.info(f"爬取资源: {url} (类型: {url_type})")
    
    if url_type == "github":
        return await fetch_github_info(url)
    elif url_type in ("huggingface_model", "huggingface_space"):
        return await fetch_huggingface_info(url)
    else:
        return await fetch_webpage_text(url)


def normalize_url(url: str) -> Optional[str]:
    """
    标准化 URL
    """
    if not url:
        return None
    
    url = url.strip()
    
    # 清理末尾
    url = url.rstrip('/').split('#')[0].split('?')[0]
    
    # 移除 .git 后缀
    if url.endswith('.git'):
        url = url[:-4]
    
    return url


def extract_urls_from_text(text: str) -> ExtractedLinks:
    """
    从文本中提取各类链接
    """
    result = ExtractedLinks()
    
    # GitHub URLs
    github_pattern = r'https?://github\.com/[^\s\)\]\>\"\'<,]+'
    github_matches = re.findall(github_pattern, text)
    for url in github_matches:
        normalized = normalize_url(url)
        if normalized and normalized not in result.github_urls:
            # 过滤掉非仓库链接（如 github.com/topics）
            if re.match(r'https?://github\.com/[^/]+/[^/]+', normalized):
                result.github_urls.append(normalized)
    
    # HuggingFace URLs
    hf_pattern = r'https?://huggingface\.co/[^\s\)\]\>\"\'<,]+'
    hf_matches = re.findall(hf_pattern, text)
    for url in hf_matches:
        normalized = normalize_url(url)
        if normalized and normalized not in result.huggingface_urls:
            result.huggingface_urls.append(normalized)
    
    # 其他潜在 Demo URLs（项目主页等）
    demo_patterns = [
        r'https?://[^\s\)\]\>\"\'<,]*(?:demo|app|playground)[^\s\)\]\>\"\'<,]*',
        r'https?://[a-zA-Z0-9-]+\.gradio\.app[^\s\)\]\>\"\'<,]*',
        r'https?://[a-zA-Z0-9-]+\.streamlit\.app[^\s\)\]\>\"\'<,]*',
    ]
    for pattern in demo_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        for url in matches:
            normalized = normalize_url(url)
            if normalized and normalized not in result.demo_urls:
                if 'github.com' not in normalized and 'huggingface.co' not in normalized:
                    result.demo_urls.append(normalized)
    
    # 去重
    result.github_urls = list(set(result.github_urls))[:5]
    result.huggingface_urls = list(set(result.huggingface_urls))[:5]
    result.demo_urls = list(set(result.demo_urls))[:3]
    
    return result
