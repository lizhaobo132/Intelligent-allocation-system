"""
核心配置模块
使用 Pydantic Settings 管理环境变量
"""
from pydantic_settings import BaseSettings
from pydantic import validator
from typing import List
import os


class Settings(BaseSettings):
    """应用配置类"""
    
    # 数据库配置
    DATABASE_URL: str
    DATABASE_SYNC_URL: str
    
    # AI 服务配置
    ZHIPU_API_KEY: str
    ZHIPU_MODEL: str = "glm-4.6v"
    OPENAI_API_KEY: str = ""
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-small"
    OPENAI_BASE_URL: str = "https://api.openai.com/v1"
    
    # ChromaDB 配置
    CHROMA_HOST: str = "localhost"
    CHROMA_PORT: int = 8000
    CHROMA_COLLECTION_NAME: str = "member_skills"
    
    # JWT 认证
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    
    # 应用基础配置
    APP_NAME: str = "智能分配系统"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = True
    
    # CORS 配置
    CORS_ORIGINS: List[str] = ["http://localhost:3000"]
    
    @validator("CORS_ORIGINS", pre=True)
    def parse_cors_origins(cls, v):
        """解析 CORS 配置（支持逗号分隔的字符串或JSON数组）"""
        if isinstance(v, str):
            # 尝试解析为JSON数组
            import json
            try:
                parsed = json.loads(v)
                if isinstance(parsed, list):
                    return parsed
            except (json.JSONDecodeError, ValueError):
                pass
            # 如果不是JSON，则按逗号分割
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v
    
    # 推荐算法权重
    WEIGHT_SKILL_MATCH: float = 0.6
    WEIGHT_HISTORY_PERFORMANCE: float = 0.3
    WEIGHT_WORKLOAD_FACTOR: float = 0.1
    
    @validator("WEIGHT_WORKLOAD_FACTOR")
    def validate_weights(cls, v, values):
        """验证权重之和为 1.0"""
        total = values.get("WEIGHT_SKILL_MATCH", 0) + values.get("WEIGHT_HISTORY_PERFORMANCE", 0) + v
        if abs(total - 1.0) > 0.01:
            raise ValueError(f"权重之和必须为 1.0，当前为 {total}")
        return v
    
    # 日志配置
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = "logs/app.log"
    
    class Config:
        env_file = ".env"
        case_sensitive = True


# 全局配置实例
settings = Settings()

# 创建日志目录
os.makedirs(os.path.dirname(settings.LOG_FILE), exist_ok=True)
