from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import get_settings
from .database import create_db_and_tables
from .routers import papers, settings as settings_router, hunter

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时创建数据库表
    create_db_and_tables()
    # 初始化默认配置
    from .services.init_db import init_default_config
    init_default_config()
    yield
    # 关闭时的清理工作（如果需要）


app = FastAPI(
    title="PaperFlow API",
    description="轻量级论文智能管理系统",
    version="1.0.0",
    root_path=settings.api_root_path,
    lifespan=lifespan
)

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(papers.router, prefix="/api/papers", tags=["papers"])
app.include_router(settings_router.router, prefix="/api/settings", tags=["settings"])
app.include_router(hunter.router, prefix="/api/hunter", tags=["hunter"])


@app.get("/api/health")
async def health_check():
    """健康检查接口"""
    return {"status": "ok", "message": "PaperFlow is running"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=True
    )
