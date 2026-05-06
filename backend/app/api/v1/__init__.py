"""
API v1 版本路由聚合
"""
from fastapi import APIRouter

from app.api.v1.members import router as members_router
from app.api.v1.projects import router as projects_router
from app.api.v1.project_parse import router as project_parse_router
from app.api.v1.task_assignment import router as task_assignment_router

# 创建 v1 版本的总路由
api_router = APIRouter()

# 注册子路由
api_router.include_router(members_router)
api_router.include_router(projects_router)
api_router.include_router(project_parse_router)
api_router.include_router(task_assignment_router)
