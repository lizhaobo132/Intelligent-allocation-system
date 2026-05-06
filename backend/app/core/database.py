"""
数据库连接管理
支持异步和同步两种模式
"""
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy import create_engine
from app.core.config import settings

# =====================================================
# 异步数据库引擎（推荐用于 API 请求）
# =====================================================
# 检查是否使用SQLite数据库
is_sqlite = 'sqlite' in settings.DATABASE_URL.lower()

if is_sqlite:
    # SQLite不支持连接池参数
    async_engine = create_async_engine(
        settings.DATABASE_URL,
        echo=settings.DEBUG,
        connect_args={"check_same_thread": False}
    )
else:
    async_engine = create_async_engine(
        settings.DATABASE_URL,
        echo=settings.DEBUG,
        pool_pre_ping=True,
        pool_size=10,
        max_overflow=20
    )

AsyncSessionLocal = async_sessionmaker(
    async_engine,
    class_=AsyncSession,
    expire_on_commit=False,        # 提交后不自动刷新对象
    autocommit=False,
    autoflush=False
)

# =====================================================
# 同步数据库引擎（用于初始化脚本和迁移）
# =====================================================
if is_sqlite:
    sync_engine = create_engine(
        settings.DATABASE_SYNC_URL,
        echo=settings.DEBUG,
        connect_args={"check_same_thread": False}
    )
else:
    sync_engine = create_engine(
        settings.DATABASE_SYNC_URL,
        echo=settings.DEBUG,
        pool_pre_ping=True
    )

SyncSessionLocal = sessionmaker(
    bind=sync_engine,
    autocommit=False,
    autoflush=False
)

# =====================================================
# ORM 基类
# =====================================================
Base = declarative_base()


# =====================================================
# 依赖注入：获取数据库会话
# =====================================================
async def get_db() -> AsyncSession:
    """
    FastAPI 依赖项：提供数据库会话
    使用方式：
        @app.get("/items")
        async def read_items(db: AsyncSession = Depends(get_db)):
            ...
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


# =====================================================
# 数据库初始化函数
# =====================================================
async def init_db():
    """
    初始化数据库：创建所有表
    注意：仅用于开发环境，生产环境使用 Alembic 迁移
    """
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def close_db():
    """关闭数据库连接"""
    await async_engine.dispose()
