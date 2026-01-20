"""PDF 处理服务 - 下载和文本提取"""
import os
import tempfile
import httpx
import fitz  # PyMuPDF
from typing import Optional


async def download_pdf(pdf_url: str) -> Optional[str]:
    """
    下载 PDF 到临时文件
    
    Args:
        pdf_url: PDF 文件 URL
        
    Returns:
        临时文件路径，失败返回 None
    """
    async with httpx.AsyncClient(timeout=120.0, follow_redirects=True) as client:
        try:
            response = await client.get(pdf_url)
            response.raise_for_status()
        except httpx.HTTPError as e:
            print(f"PDF 下载失败: {e}")
            return None
    
    # 创建临时文件
    try:
        fd, temp_path = tempfile.mkstemp(suffix=".pdf")
        with os.fdopen(fd, "wb") as f:
            f.write(response.content)
        return temp_path
    except Exception as e:
        print(f"保存 PDF 失败: {e}")
        return None


def extract_text_from_pdf(pdf_path: str, max_chars: int = 30000) -> str:
    """
    从 PDF 文件中提取文本
    
    Args:
        pdf_path: PDF 文件路径
        max_chars: 最大提取字符数 (默认 30000，约 8-10 页)
        
    Returns:
        提取的文本内容
    """
    try:
        doc = fitz.open(pdf_path)
        text_parts = []
        total_chars = 0
        
        for page in doc:
            page_text = page.get_text()
            text_parts.append(page_text)
            total_chars += len(page_text)
            
            # 达到字符限制时停止
            if total_chars >= max_chars:
                break
        
        doc.close()
        
        full_text = "\n".join(text_parts)
        # 截断到最大字符数
        if len(full_text) > max_chars:
            full_text = full_text[:max_chars]
        
        # 清理文本
        full_text = _clean_text(full_text)
        
        return full_text
    except Exception as e:
        print(f"PDF 文本提取失败: {e}")
        return ""


def cleanup_temp_file(file_path: str) -> None:
    """清理临时文件"""
    try:
        if file_path and os.path.exists(file_path):
            os.remove(file_path)
    except Exception as e:
        print(f"删除临时文件失败: {e}")


def _clean_text(text: str) -> str:
    """清理提取的文本"""
    import re
    
    # 移除多余的空白字符
    text = re.sub(r"\s+", " ", text)
    
    # 移除特殊字符
    text = text.replace("\x00", "")
    
    # 移除连续的换行
    text = re.sub(r"\n{3,}", "\n\n", text)
    
    return text.strip()


async def download_and_extract_text(pdf_url: str, max_chars: int = 30000) -> str:
    """
    下载 PDF 并提取文本 (一体化接口)
    
    Args:
        pdf_url: PDF 文件 URL
        max_chars: 最大提取字符数
        
    Returns:
        提取的文本，失败返回空字符串
    """
    temp_path = None
    try:
        # 下载 PDF
        temp_path = await download_pdf(pdf_url)
        if not temp_path:
            return ""
        
        # 提取文本
        text = extract_text_from_pdf(temp_path, max_chars)
        return text
    finally:
        # 清理临时文件
        if temp_path:
            cleanup_temp_file(temp_path)
