"""
FastAPI 应用主入口
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from loguru import logger

from app.core.config import settings
from app.core.database import init_db, close_db
from app.api import api_router


# =====================================================
# 应用生命周期管理
# =====================================================
@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    应用启动和关闭时的生命周期管理
    """
    # 启动时执行
    logger.info("🚀 应用启动中...")
    await init_db()
    logger.info("✅ 数据库连接成功")
    
    yield  # 应用运行中
    
    # 关闭时执行
    logger.info("🔌 关闭数据库连接...")
    await close_db()
    logger.info("👋 应用已关闭")


# =====================================================
# 创建 FastAPI 应用实例
# =====================================================
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="基于成员技能评分的项目主导与任务智能分配系统",
    lifespan=lifespan,
    docs_url="/api/docs" if settings.DEBUG else None,      # Swagger UI
    redoc_url="/api/redoc" if settings.DEBUG else None,    # ReDoc
)


# =====================================================
# 中间件配置
# =====================================================

# CORS 跨域配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 开发环境允许所有源
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =====================================================
# 路由注册
# =====================================================

# 健康检查端点
@app.get("/health", tags=["系统"])
async def health_check():
    """健康检查接口"""
    return {
        "status": "healthy",
        "app_name": settings.APP_NAME,
        "version": settings.APP_VERSION
    }


# 注册 API 路由
app.include_router(api_router, prefix="/api/v1")


# =====================================================
# 主函数（开发环境直接运行）
# =====================================================
if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower()
    )
