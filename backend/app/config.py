from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # 数据库
    database_url: str = "sqlite:///./paperflow.db"
    
    # Gemini AI
    gemini_api_key: str = ""
    
    # Groq AI (备选)
    groq_api_key: str = ""
    
    # 部署配置
    api_root_path: str = ""
    host: str = "0.0.0.0"
    port: int = 8001
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache
def get_settings() -> Settings:
    return Settings()
