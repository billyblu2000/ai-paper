"""AI 服务 - 支持多提供商自动切换（Gemini -> Groq）"""
import json
import re
import logging
from typing import Optional, List, Tuple
from dataclasses import dataclass, field
from enum import Enum

import google.generativeai as genai
from groq import Groq

from ..config import get_settings

logger = logging.getLogger(__name__)


class AIProvider(Enum):
    """AI 提供商"""
    GEMINI_3_FLASH = "gemini-3-flash-preview"
    GEMINI_25_FLASH = "gemini-2.5-flash"
    GROQ_KIMI = "moonshotai/kimi-k2-instruct"
    GROQ_GPT = "openai/gpt-oss-120b"


# 模型优先级顺序
MODEL_PRIORITY = [
    AIProvider.GEMINI_3_FLASH,
    AIProvider.GEMINI_25_FLASH,
    AIProvider.GROQ_KIMI,
    AIProvider.GROQ_GPT,
]


@dataclass
class CodeAssets:
    """代码资产详情"""
    has_weights: bool = False
    has_training_script: bool = False
    has_inference_script: bool = False
    has_dataset: bool = False
    framework: str = "unknown"


@dataclass
class ExtractedLinks:
    """第一阶段：提取的链接"""
    github_urls: List[str] = field(default_factory=list)
    huggingface_urls: List[str] = field(default_factory=list)
    demo_urls: List[str] = field(default_factory=list)


@dataclass
class LinkExtractionResult:
    """第一阶段：链接提取结果"""
    success: bool = False
    links: ExtractedLinks = field(default_factory=ExtractedLinks)
    model_used: str = ""
    raw_response: str = ""
    error_message: str = ""


@dataclass
class AuditResult:
    """第二阶段：完整审计结果"""
    success: bool = False
    ai_score: float = 0.0
    ai_report: str = ""
    tags: List[str] = field(default_factory=list)
    code_assets: CodeAssets = field(default_factory=CodeAssets)
    model_used: str = ""
    raw_response: str = ""
    error_message: str = ""


# ========== 提示词 ==========

LINK_EXTRACTION_SYSTEM_PROMPT = """你是一个论文分析助手。你的任务是从论文中提取所有有价值的链接，包括代码仓库、模型权重、演示页面等。

请仔细阅读论文内容，提取以下类型的链接：

1. **GitHub 链接**：代码仓库（格式如 https://github.com/owner/repo）
2. **HuggingFace 链接**：
   - 模型权重（如 https://huggingface.co/username/model-name）
   - Spaces 演示（如 https://huggingface.co/spaces/username/demo）
3. **Demo/演示链接**：项目演示页面、Gradio/Streamlit 应用、项目官网等

请严格按照以下 JSON 格式输出，不要包含任何其他内容：
{
  "github_urls": ["GitHub仓库链接列表，如果没有则为空数组"],
  "huggingface_urls": ["HuggingFace链接列表（模型或Space），如果没有则为空数组"],
  "demo_urls": ["其他演示/项目页面链接，如果没有则为空数组"]
}

重要提示：
- 只提取论文中明确出现的链接，不要猜测
- 区分 GitHub（代码）和 HuggingFace（权重/演示）
- HuggingFace Space 是演示，HuggingFace Model 是权重
- 如果一个链接同时出现在多个类别，放到最合适的一个"""


FULL_AUDIT_SYSTEM_PROMPT = """你是一个专业的学术论文审计助手。你需要对论文进行全面评估，生成详细的分析报告。

用户研究方向上下文：
{ai_prompt_context}

## 你的任务

综合论文内容、GitHub代码、HuggingFace模型信息、演示页面等所有资料，生成一份专业的评估报告。

## 评分标准（AI 评分 0-100）

评分需要综合考虑以下维度：

1. **与研究方向的相关性**（权重 30%）
   - 是否与用户研究方向直接相关
   - 技术栈是否匹配

2. **论文质量与创新性**（权重 30%）
   - 是否有奠基性/开创性贡献
   - 方法是否有创新性
   - 实验是否充分、结果是否有说服力

3. **可复现性**（权重 20%）
   - 代码是否开源且可运行
   - 是否有清晰的文档和说明
   - 依赖是否明确

4. **工业可用性**（权重 20%）
   - 是否可直接用于实际项目
   - 是否提供预训练权重
   - 推理代码是否完善

## 输出格式

请严格按照以下 JSON 格式输出：
{{
  "ai_score": 0-100的整数,
  "ai_report": "详细的分析报告（Markdown格式，800-1500字），包含以下部分：\\n\\n## 论文概述\\n简要介绍论文解决的问题和主要贡献\\n\\n## 方法分析\\n论文提出的技术方法、架构设计\\n\\n## 实验效果\\n主要实验结果和性能指标\\n\\n## 代码与资源评估\\n对GitHub代码、权重、数据集的评估\\n\\n## 综合评价\\n创新性、可复现性、工业可用性的综合评价\\n\\n## 评分理由\\n给出该分数的具体理由",
  "tags": ["3-5个标签"],
  "code_assets": {{
    "has_weights": true/false,
    "has_training_script": true/false,
    "has_inference_script": true/false,
    "has_dataset": true/false,
    "framework": "pytorch/tensorflow/jax/other/unknown"
  }}
}}

重要：ai_report 必须是完整的 Markdown 格式报告，包含所有要求的章节！"""


# ========== 工具函数 ==========

def _extract_json_from_response(text: str) -> Optional[dict]:
    """从响应中提取 JSON"""
    # 尝试直接解析
    try:
        return json.loads(text.strip())
    except json.JSONDecodeError:
        pass
    
    # 尝试提取 ```json 代码块
    json_block_pattern = r"```(?:json)?\s*([\s\S]*?)```"
    matches = re.findall(json_block_pattern, text)
    for match in matches:
        try:
            return json.loads(match.strip())
        except json.JSONDecodeError:
            continue
    
    # 尝试提取 { } 包裹的内容
    brace_pattern = r"\{[\s\S]*\}"
    matches = re.findall(brace_pattern, text)
    for match in matches:
        try:
            return json.loads(match)
        except json.JSONDecodeError:
            continue
    
    return None


def _is_quota_exceeded_error(error_msg: str) -> bool:
    """检测是否是配额超限错误"""
    quota_keywords = [
        "429",
        "quota",
        "rate limit",
        "exceeded",
        "too many requests",
        "resource exhausted",
    ]
    error_lower = error_msg.lower()
    return any(kw in error_lower for kw in quota_keywords)


# ========== Gemini API ==========

_gemini_initialized = False

def _init_gemini() -> None:
    """初始化 Gemini API"""
    global _gemini_initialized
    if _gemini_initialized:
        return
    settings = get_settings()
    if settings.gemini_api_key:
        genai.configure(api_key=settings.gemini_api_key)
        _gemini_initialized = True


async def _call_gemini(
    model_name: str,
    system_prompt: str, 
    user_prompt: str, 
    temperature: float = 0.3
) -> Tuple[bool, str, str]:
    """调用 Gemini API"""
    settings = get_settings()
    
    if not settings.gemini_api_key:
        return False, "", "Gemini API Key 未配置"
    
    try:
        _init_gemini()
        
        logger.info(f"调用 Gemini: {model_name}, temperature={temperature}")
        
        model = genai.GenerativeModel(
            model_name=model_name,
            system_instruction=system_prompt
        )
        
        generation_config = genai.GenerationConfig(
            temperature=temperature,
            top_p=0.95,
            max_output_tokens=8192
        )
        
        response = await model.generate_content_async(
            user_prompt,
            generation_config=generation_config
        )
        
        if not response.candidates:
            return False, "", "响应被安全过滤器拦截"
        
        candidate = response.candidates[0]
        
        if not candidate.content or not candidate.content.parts:
            block_reason = ""
            if candidate.finish_reason:
                block_reason = f"完成原因: {candidate.finish_reason}"
            return False, "", f"响应内容为空。{block_reason}"
        
        response_text = candidate.content.parts[0].text
        logger.info(f"Gemini 响应长度: {len(response_text)} 字符")
        
        return True, response_text, ""
        
    except Exception as e:
        error_msg = str(e)
        logger.error(f"Gemini API 调用失败: {error_msg}")
        return False, "", error_msg


# ========== Groq API ==========

def _call_groq_sync(
    model_name: str,
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.3
) -> Tuple[bool, str, str]:
    """调用 Groq API（同步）"""
    settings = get_settings()
    
    if not settings.groq_api_key:
        return False, "", "Groq API Key 未配置"
    
    try:
        logger.info(f"调用 Groq: {model_name}, temperature={temperature}")
        
        client = Groq(api_key=settings.groq_api_key)
        
        completion = client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=temperature,
            max_completion_tokens=8192,
            top_p=0.95,
        )
        
        response_text = completion.choices[0].message.content or ""
        logger.info(f"Groq 响应长度: {len(response_text)} 字符")
        
        return True, response_text, ""
        
    except Exception as e:
        error_msg = str(e)
        logger.error(f"Groq API 调用失败: {error_msg}")
        return False, "", error_msg


async def _call_groq(
    model_name: str,
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.3
) -> Tuple[bool, str, str]:
    """调用 Groq API（异步包装）"""
    import asyncio
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(
        None, 
        _call_groq_sync, 
        model_name, 
        system_prompt, 
        user_prompt, 
        temperature
    )


# ========== 统一调用接口（自动切换） ==========

async def _call_ai_with_fallback(
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.3,
    start_from_index: int = 0
) -> Tuple[bool, str, str, str]:
    """
    调用 AI，自动切换提供商
    
    Returns:
        (success, response_text, error_message, model_used)
    """
    last_error = ""
    
    for i, provider in enumerate(MODEL_PRIORITY):
        if i < start_from_index:
            continue
            
        model_name = provider.value
        
        # 根据提供商类型选择调用方法
        if provider in [AIProvider.GEMINI_3_FLASH, AIProvider.GEMINI_25_FLASH]:
            success, response, error = await _call_gemini(
                model_name, system_prompt, user_prompt, temperature
            )
        else:  # Groq
            success, response, error = await _call_groq(
                model_name, system_prompt, user_prompt, temperature
            )
        
        if success:
            logger.info(f"AI 调用成功，使用模型: {model_name}")
            return True, response, "", model_name
        
        last_error = error
        
        # 如果是配额超限，尝试下一个模型
        if _is_quota_exceeded_error(error):
            logger.warning(f"{model_name} 配额超限，切换到下一个模型...")
            continue
        else:
            # 其他错误也尝试下一个（可能是模型不可用等）
            logger.warning(f"{model_name} 调用失败: {error}，尝试下一个模型...")
            continue
    
    return False, "", f"所有 AI 模型均调用失败: {last_error}", ""


# ========== 对外接口 ==========

async def extract_links(
    title: str,
    summary: str,
    pdf_text: str
) -> LinkExtractionResult:
    """第一阶段：从论文中提取链接"""
    logger.info("========== 第一阶段：提取链接 ==========")
    user_prompt = f"""论文标题：{title}
论文摘要：{summary}
论文全文（前15000字）：
{pdf_text[:15000]}

请从论文中提取所有有价值的链接（GitHub代码、HuggingFace权重/演示、项目主页等）。"""
    
    success, response_text, error, model_used = await _call_ai_with_fallback(
        LINK_EXTRACTION_SYSTEM_PROMPT,
        user_prompt,
        temperature=0.1
    )
    
    if not success:
        logger.error(f"链接提取失败: {error}")
        return LinkExtractionResult(success=False, error_message=error)
    
    logger.info(f"开始解析链接提取响应（模型: {model_used}）...")
    json_data = _extract_json_from_response(response_text)
    if json_data is None:
        logger.error(f"无法解析链接提取结果 JSON，原始响应: {response_text[:500]}...")
        return LinkExtractionResult(
            success=False,
            raw_response=response_text,
            model_used=model_used,
            error_message="无法解析链接提取结果"
        )
    
    links = ExtractedLinks(
        github_urls=[u for u in json_data.get("github_urls", []) if u],
        huggingface_urls=[u for u in json_data.get("huggingface_urls", []) if u],
        demo_urls=[u for u in json_data.get("demo_urls", []) if u]
    )
    
    logger.info(f"提取到链接: GitHub={len(links.github_urls)}, HF={len(links.huggingface_urls)}, Demo={len(links.demo_urls)}")
    
    return LinkExtractionResult(
        success=True,
        links=links,
        model_used=model_used,
        raw_response=response_text
    )


async def audit_paper_full(
    title: str,
    summary: str,
    pdf_text: str,
    resources: List[dict] = None,
    ai_prompt_context: str = ""
) -> AuditResult:
    """第二阶段：完整分析论文"""
    logger.info("========== 第二阶段：生成分析报告 ==========")
    
    # 构建资源信息部分
    resources_section = ""
    if resources:
        resource_parts = []
        for res in resources:
            res_type = res.get("type", "unknown")
            res_url = res.get("url", "")
            res_content = res.get("content", "")
            
            if res_content:
                type_labels = {
                    "github": "GitHub 代码仓库",
                    "huggingface_model": "HuggingFace 模型",
                    "huggingface_space": "HuggingFace Space 演示",
                    "demo": "项目演示页面"
                }
                label = type_labels.get(res_type, "其他资源")
                resource_parts.append(f"## {label}\n**链接**：{res_url}\n\n{res_content[:15000]}")
        
        if resource_parts:
            resources_section = "# 相关资源\n\n" + "\n\n---\n\n".join(resource_parts)
    
    if not resources_section:
        resources_section = "# 相关资源\n\n未找到或无法获取 GitHub、HuggingFace 或演示页面信息。"
    
    system_prompt = FULL_AUDIT_SYSTEM_PROMPT.format(
        ai_prompt_context=ai_prompt_context or "未指定特定研究方向，请进行通用评估"
    )
    
    user_prompt = f"""# 论文信息

**标题**：{title}

**摘要**：{summary}

**论文全文**（前20000字）：
{pdf_text[:20000]}

{resources_section}

---

请基于以上所有信息，生成详细的分析报告和评分。"""
    
    success, response_text, error, model_used = await _call_ai_with_fallback(
        system_prompt,
        user_prompt,
        temperature=0.3
    )
    
    if not success:
        logger.error(f"AI 审计失败: {error}")
        return AuditResult(success=False, error_message=error)
    
    logger.info(f"开始解析 AI 审计响应（模型: {model_used}）...")
    json_data = _extract_json_from_response(response_text)
    if json_data is None:
        logger.error(f"无法解析审计结果 JSON，原始响应: {response_text[:500]}...")
        return AuditResult(
            success=False,
            raw_response=response_text,
            model_used=model_used,
            error_message="无法解析审计结果"
        )
    
    # 解析 code_assets
    code_assets_data = json_data.get("code_assets", {})
    code_assets = CodeAssets(
        has_weights=bool(code_assets_data.get("has_weights", False)),
        has_training_script=bool(code_assets_data.get("has_training_script", False)),
        has_inference_script=bool(code_assets_data.get("has_inference_script", False)),
        has_dataset=bool(code_assets_data.get("has_dataset", False)),
        framework=str(code_assets_data.get("framework", "unknown"))
    )
    
    # 处理 tags
    tags = json_data.get("tags", [])
    if isinstance(tags, str):
        tags = [tags]
    tags = [str(t) for t in tags if t][:5]
    
    # 处理 ai_score（确保是 0-100）
    ai_score = json_data.get("ai_score", 0)
    if isinstance(ai_score, float) and ai_score <= 1:
        ai_score = ai_score * 100
    ai_score = max(0, min(100, int(ai_score)))
    
    # 处理 ai_report
    ai_report = json_data.get("ai_report", "")
    
    logger.info(f"AI 审计完成: score={ai_score}, model={model_used}, report_len={len(ai_report)}")
    
    return AuditResult(
        success=True,
        ai_score=ai_score,
        ai_report=ai_report,
        tags=tags,
        code_assets=code_assets,
        model_used=model_used,
        raw_response=response_text
    )
