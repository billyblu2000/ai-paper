# PaperFlow - 轻量级论文智能管理系统

## 项目概述

PaperFlow 是一个面向算法团队的论文智能管理工具，核心目标：
- 自动从 ArXiv 采集特定领域论文
- 利用 AI 进行相关性过滤和代码可用性审计
- 帮助团队快速发现高价值、有开源代码/权重的论文

**设计哲学**：重采集、重过滤、轻阅读，Vercel 风格极简 UI

---

## 技术栈

| 层级 | 技术选型 |
|------|----------|
| 后端 | Python (FastAPI) + SQLModel + PyMuPDF + APScheduler |
| 数据库 | SQLite |
| 前端 | Next.js (App Router) + Tailwind CSS + Shadcn/UI + Lucide React |
| AI | Google Gemini API (`gemini-3-flash`, JSON Mode) |

---

## 数据库设计

### 表1: SystemConfig (系统配置)

| 字段 | 类型 | 说明 |
|------|------|------|
| id | Integer | 主键 |
| key | String | 配置键名 |
| value | Text | 配置值 (JSON 字符串) |
| updated_at | DateTime | 更新时间 |

**预设配置项**：
- `arxiv_categories`: ArXiv 分类列表，如 `["cs.CV", "cs.LG", "cs.AI"]`
- `filter_keywords`: 过滤关键词，如 `["diffusion", "transformer", "3D generation"]`
- `ai_prompt_context`: AI 审计时的额外上下文提示

### 表2: Paper (论文)

| 字段 | 类型 | 说明 |
|------|------|------|
| id | Integer | 主键 |
| arxiv_id | String | ArXiv ID (唯一) |
| title | String | 论文标题 |
| authors | Text | 作者列表 (JSON) |
| summary | Text | 摘要 |
| pdf_url | String | PDF 链接 |
| arxiv_url | String | ArXiv 页面链接 |
| published_at | DateTime | 发布时间 |
| relevance_score | Float | AI 评估的相关性分数 (0-1) |
| relevance_reason | Text | AI 给出的相关性理由 |
| tags | Text | AI 生成的标签 (JSON 数组) |
| github_url | String | GitHub 仓库链接 (可空) |
| project_page_url | String | 项目主页链接 (可空) |
| code_assets | Text | 代码资产详情 (JSON) |
| ai_audit_status | String | AI 审计状态: pending/completed/failed |
| created_at | DateTime | 入库时间 |
| updated_at | DateTime | 更新时间 |

**code_assets JSON 结构**：
```json
{
  "has_weights": true,
  "has_training_script": true,
  "has_inference_script": true,
  "has_dataset": false,
  "framework": "pytorch",
  "notes": "支持 CUDA 11.8+"
}
```

---

## 功能模块

### 模块1: 手动提交论文

**入口**：Dashboard 页面的输入框

**流程**：
1. 用户输入 ArXiv URL (如 `https://arxiv.org/abs/2401.12345`)
2. 后端解析 ArXiv ID，调用 ArXiv API 获取元数据
3. 下载 PDF 到临时目录，提取文本
4. 调用 Gemini API 进行审计（相关性评估 + 代码资产分析）
5. 解析 AI 返回的 JSON，存入数据库
6. 清理临时 PDF 文件
7. 返回处理结果给前端

### 模块2: 定时自动采集 (Auto Hunter)

**触发**：每日 02:00 (APScheduler Cron)

**流程**：
1. 读取 SystemConfig 中的 `arxiv_categories` 和 `filter_keywords`
2. 调用 ArXiv API 获取过去 24 小时的新论文
3. 对每篇论文执行与"手动提交"相同的审计流程
4. 跳过已存在的论文 (根据 arxiv_id 去重)
5. 记录采集日志

### 模块3: 设置页面

**功能**：
- 编辑 ArXiv 分类列表 (多选或自由输入)
- 编辑过滤关键词 (支持添加/删除)
- 编辑 AI 提示词上下文
- 保存后立即生效

### 模块4: Dashboard

**布局**：Vercel 风格卡片列表

**论文卡片信息**：
- 标题 (可点击跳转 ArXiv)
- 相关性分数 (可视化进度条)
- 标签 (Pills 样式)
- 代码资产图标 (有权重✓ 有训练脚本✓ 等)
- GitHub/项目主页链接按钮
- 发布时间

**交互**：
- 按相关性分数排序
- 按标签筛选
- 搜索标题/摘要
- 删除论文

---

## API 端点设计

### 论文相关

| 方法 | 端点 | 说明 |
|------|------|------|
| POST | `/api/papers` | 手动提交论文 (body: `{arxiv_url: string}`) |
| GET | `/api/papers` | 获取论文列表 (支持分页、排序、筛选) |
| GET | `/api/papers/{id}` | 获取单篇论文详情 |
| DELETE | `/api/papers/{id}` | 删除论文 |
| POST | `/api/papers/batch-audit` | 批量重新审计 |

### 设置相关

| 方法 | 端点 | 说明 |
|------|------|------|
| GET | `/api/settings` | 获取所有设置 |
| PATCH | `/api/settings` | 更新设置 (body: `{key: string, value: any}`) |

### 系统相关

| 方法 | 端点 | 说明 |
|------|------|------|
| POST | `/api/hunter/trigger` | 手动触发一次采集任务 |
| GET | `/api/hunter/status` | 获取采集任务状态 |

---

## 项目目录结构

```
ai-paper/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py              # FastAPI 入口
│   │   ├── config.py            # 配置管理
│   │   ├── database.py          # 数据库连接
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── paper.py         # Paper 模型
│   │   │   └── system_config.py # SystemConfig 模型
│   │   ├── routers/
│   │   │   ├── __init__.py
│   │   │   ├── papers.py        # 论文路由
│   │   │   ├── settings.py      # 设置路由
│   │   │   └── hunter.py        # 采集任务路由
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── arxiv.py         # ArXiv API 服务
│   │   │   ├── gemini.py        # Gemini AI 服务
│   │   │   ├── pdf.py           # PDF 处理服务
│   │   │   └── hunter.py        # 自动采集服务
│   │   └── schemas/
│   │       ├── __init__.py
│   │       └── paper.py         # Pydantic schemas
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   │   ├── layout.tsx
│   │   │   ├── page.tsx         # Dashboard
│   │   │   └── settings/
│   │   │       └── page.tsx     # 设置页面
│   │   ├── components/
│   │   │   ├── ui/              # Shadcn 组件
│   │   │   ├── paper-card.tsx
│   │   │   ├── paper-list.tsx
│   │   │   ├── submit-form.tsx
│   │   │   └── settings-form.tsx
│   │   └── lib/
│   │       ├── api.ts           # API 客户端
│   │       └── utils.ts
│   ├── package.json
│   ├── tailwind.config.ts
│   └── .env.example
├── PRD.md
└── .gitignore
```

---

## 部署架构

本项目设计为**支持 Nginx 反向代理 + 子路径部署**，便于在多服务开发机上运行。

### 部署示意图
```
用户浏览器
    │
    ▼
Nginx (80/443)
    │
    ├── /paper/api/*  ──► FastAPI Backend (localhost:8001)
    └── /paper/*      ──► Next.js Frontend (localhost:3001)
```

### Nginx 配置示例
```nginx
location /paper/api/ {
    proxy_pass http://127.0.0.1:8001/api/;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
}

location /paper/ {
    proxy_pass http://127.0.0.1:3001/paper/;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
}
```

---

## 环境配置

### 后端 (.env)
```env
DATABASE_URL=sqlite:///./paperflow.db
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-3-flash

# 部署配置
API_ROOT_PATH=/paper/api
HOST=0.0.0.0
PORT=8001
```

### 前端 (.env.local)
```env
# 开发环境
NEXT_PUBLIC_API_URL=http://localhost:8001

# 生产环境 (通过 Nginx 反代)
# NEXT_PUBLIC_API_URL=/paper/api

# 子路径配置
NEXT_PUBLIC_BASE_PATH=/paper
```

### Next.js 配置 (next.config.js)
```javascript
/** @type {import('next').NextConfig} */
const nextConfig = {
  basePath: process.env.NEXT_PUBLIC_BASE_PATH || '',
  assetPrefix: process.env.NEXT_PUBLIC_BASE_PATH || '',
  trailingSlash: true,
}

module.exports = nextConfig
```

---

## Gemini AI Prompt 设计

### System Prompt
```
你是一个论文审计助手，负责评估学术论文与用户研究方向的相关性，并分析论文是否提供可用的代码资源。

用户研究方向上下文：
{ai_prompt_context}

请严格按照以下 JSON 格式输出，不要包含任何其他内容：
{
  "relevance_score": 0.0-1.0之间的浮点数,
  "relevance_reason": "简短说明相关性理由",
  "tags": ["标签1", "标签2", "标签3"],
  "github_url": "GitHub仓库链接或null",
  "project_page_url": "项目主页链接或null",
  "code_assets": {
    "has_weights": boolean,
    "has_training_script": boolean,
    "has_inference_script": boolean,
    "has_dataset": boolean,
    "framework": "pytorch/tensorflow/jax/other/unknown",
    "notes": "补充说明"
  }
}
```

### User Prompt
```
论文标题：{title}
论文摘要：{summary}
论文全文（前8000字）：{pdf_text[:8000]}

请分析这篇论文。
```

---

## 开发步骤

- [ ] **Step 1**: 初始化项目结构，配置后端 FastAPI + SQLite
- [ ] **Step 2**: 实现 Paper 和 SystemConfig 数据模型
- [ ] **Step 3**: 实现 ArXiv API 集成和 PDF 文本提取
- [ ] **Step 4**: 实现 Gemini AI 审计服务
- [ ] **Step 5**: 实现定时任务 (APScheduler)
- [ ] **Step 6**: 开发前端 Dashboard 和设置页面

---

## 重要约束

1. **无聊天功能**：这不是一个 AI 聊天应用，Gemini 仅用于结构化审计
2. **不存储 PDF**：PDF 仅临时下载用于文本提取，处理后立即删除
3. **JSON 解析健壮性**：Gemini 返回可能不规范，需要：
   - 尝试提取 ```json 代码块
   - 容错处理缺失字段
   - 失败时记录原始响应并标记 `ai_audit_status = 'failed'`
4. **去重机制**：同一 arxiv_id 不重复入库
5. **错误处理**：所有外部 API 调用需要 try-catch 和重试机制
6. **子路径部署兼容**：
   - 前端：所有路由和静态资源必须支持 `basePath` 配置
   - 前端：使用 Next.js 的 `Link` 组件和 `useRouter`，自动处理 basePath
   - 前端：图片等静态资源使用相对路径或 `next/image`
   - 后端：FastAPI 配置 `root_path` 以正确生成 OpenAPI 文档
   - API 调用：前端 API 客户端从环境变量读取 base URL，不硬编码
