"""
项目智能解析 API 路由
专门处理项目需求的 LLM 解析和主导人推荐
"""
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
import logging

from app.core.database import get_db
from app.services.project_parse_service import ProjectParseService
from app.services.leader_recommendation_service import LeaderRecommendationService
from app.services.pptx_parser_service import pptx_parser_service
from app.models.project import Project
from app.models.member import Member

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/projects/parse", tags=["项目智能解析"])


# =====================================================
# Pydantic Schemas
# =====================================================

class ProjectParseRequest(BaseModel):
    """项目解析请求"""
    requirement_text: str = Field(..., description="项目需求描述文本", min_length=10)
    creator_id: int = Field(..., description="项目创建人ID")
    auto_deadline: bool = Field(True, description="是否自动计算截止日期")
    
    class Config:
        json_schema_extra = {
            "example": {
                "requirement_text": "开发一款2D横版动作游戏，包含战斗系统、装备系统和关卡编辑器...",
                "creator_id": 1,
                "auto_deadline": True
            }
        }


class PPTUploadResponse(BaseModel):
    """PPT上传解析响应"""
    extracted_text: str = Field(..., description="提取的文本内容")
    filename: str = Field(..., description="文件名")
    file_size: int = Field(..., description="文件大小（字节）")
    text_length: int = Field(..., description="文本长度（字符数）")


class TaskInfo(BaseModel):
    """任务信息"""
    id: int
    title: str
    description: str
    estimated_hours: float
    priority: int
    required_skills: Dict[str, List[str]]
    deadline: Optional[str]


class ProjectParseResponse(BaseModel):
    """项目解析响应"""
    project_id: int
    project_name: str
    description: str
    estimated_hours: float
    core_skills: Dict[str, List[str]]
    tasks: List[TaskInfo]
    tasks_count: int
    status: str = "success"
    message: str = "项目解析成功"
    is_mock_data: bool = False
    warning: Optional[str] = None


class LeaderCandidate(BaseModel):
    """主导人候选人"""
    member_id: int
    member_name: str
    total_score: float
    skill_score: float
    workload_score: float
    leadership_score: float
    current_workload: float
    led_projects_count: int
    recommendation_reason: str
    skill_match_details: Dict[str, Any]


class LeaderRecommendationRequest(BaseModel):
    """主导人推荐请求"""
    project_id: int = Field(..., description="项目ID")
    top_n: int = Field(5, description="返回候选人数量", ge=1, le=10)


class LeaderRecommendationResponse(BaseModel):
    """主导人推荐响应"""
    project_id: int
    project_name: str
    candidates: List[LeaderCandidate]
    total_candidates: int


class ProjectSummaryResponse(BaseModel):
    """项目解析摘要响应"""
    project_id: int
    project_name: str
    total_tasks: int
    total_hours: float
    core_skills: Dict[str, List[str]]
    task_skill_distribution: Dict[str, Dict[str, int]]
    tasks_by_priority: Dict[str, int]


# =====================================================
# API 路由
# =====================================================

@router.post("/upload-pptx", response_model=PPTUploadResponse)
async def upload_and_parse_pptx(
    file: UploadFile = File(..., description="PPT文件（.pptx或.ppt格式）"),
    format_with_ai: bool = True
):
    """
    上传并解析PPT文件，提取文本内容并整理为标准项目需求描述
    
    功能流程：
    1. 验证文件类型（仅支持.pptx和.ppt）
    2. 使用markitdown提取文本内容
    3. 使用AI整理为标准的项目需求描述格式（可选）
    4. 返回格式化后的文本，供前端填充到需求输入框
    
    Args:
        file: 上传的PPT文件
        format_with_ai: 是否使用AI格式化为标准项目需求描述（默认True）
        
    Returns:
        包含extracted_text的字典，可直接用于项目解析
        
    Example Response:
        {
            "extracted_text": "## 项目概述\n开发一款2D横版动作游戏...",
            "filename": "项目需求.pptx",
            "file_size": 245678,
            "text_length": 1500
        }
    """
    try:
        # 解析PPT文件（带AI格式化）
        result = await pptx_parser_service.parse_pptx_file(file, format_with_ai=format_with_ai)
        
        extracted_text = result["text"]
        
        if not extracted_text or len(extracted_text.strip()) < 20:
            raise HTTPException(
                status_code=400,
                detail="PPT文件内容太少，请确保文件包含项目需求描述"
            )
        
        logger.info(f"PPT文件解析成功: {result['filename']}, 提取文本长度: {len(extracted_text)}")
        
        return {
            "extracted_text": extracted_text,
            "filename": result["filename"],
            "file_size": result["file_size"],
            "text_length": len(extracted_text)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"PPT文件上传处理失败: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"PPT文件处理失败: {str(e)}"
        )


@router.post("/", response_model=ProjectParseResponse, status_code=status.HTTP_201_CREATED)
async def parse_project(
    request: ProjectParseRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    """
    解析项目需求并创建项目（核心接口）
    
    功能流程：
    1. 调用 GLM-4 解析非结构化需求文本
    2. 验证解析结果的 JSON Schema
    3. 创建项目记录和任务记录
    4. 生成需求向量并存储到 ChromaDB
    
    Args:
        request: 项目解析请求
        background_tasks: 后台任务（用于异步处理）
        db: 数据库会话
        
    Returns:
        项目解析结果，包含项目信息和任务列表
    """
    try:
        # 验证创建人是否存在
        result = await db.execute(select(Member).filter(Member.id == request.creator_id))
        creator = result.scalar_one_or_none()
        if not creator:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"创建人不存在: {request.creator_id}"
            )
        
        # 调用解析服务
        logger.info(f"开始解析项目需求（创建人: {creator.name}）")
        parse_service = ProjectParseService(db)
        
        result = await parse_service.parse_project_requirement(
            requirement_text=request.requirement_text,
            creator_id=request.creator_id,
            auto_deadline=request.auto_deadline
        )
        
        project = result["project"]
        tasks = result["tasks"]
        
        # 构建响应
        task_list = []
        for task in tasks:
            task_list.append(TaskInfo(
                id=task.id,
                title=task.title,
                description=task.description,
                estimated_hours=float(task.estimated_hours),
                priority=task.priority,
                required_skills=task.required_skills,
                deadline=task.deadline.isoformat() if task.deadline else None
            ))
        
        response = ProjectParseResponse(
            project_id=project.id,
            project_name=project.name,
            description=project.description,
            estimated_hours=float(project.estimated_hours),
            core_skills=project.core_skills,
            tasks=task_list,
            tasks_count=len(tasks),
            is_mock_data=result.get("is_mock_data", False),
            warning=result.get("warning")
        )
        
        # 如果使用了模拟数据，记录警告日志
        if response.is_mock_data:
            logger.warning(f"⚠️ 项目 {project.id} 使用模拟数据创建（API余额不足）")
        
        return response
        
    except ValueError as e:
        logger.error(f"项目解析失败（数据验证错误）: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"项目解析失败（服务器错误）: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"项目解析失败: {str(e)}"
        )


@router.post("/recommend-leader", response_model=LeaderRecommendationResponse)
async def recommend_leader(
    request: LeaderRecommendationRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    为项目推荐主导人（核心接口）
    
    流程：
    1. 获取项目核心技能需求
    2. 向量搜索匹配成员
    3. 综合评分（技能匹配 + 负载状态 + 领导力）
    4. 返回Top N候选人及推荐理由
    
    Args:
        request: 主导人推荐请求
        db: 数据库会话
        
    Returns:
        候选人列表及详细评分
    """
    leader_service = LeaderRecommendationService(db)
    candidates = await leader_service.recommend_project_leader(
        project_id=request.project_id,
        top_n=request.top_n
    )
    
    return candidates


@router.get("/{project_id}/summary", response_model=ProjectSummaryResponse)
async def get_project_summary(
    project_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    获取项目解析结果摘要
    
    Args:
        project_id: 项目ID
        db: 数据库会话
        
    Returns:
        项目解析摘要信息
    """
    parse_service = ProjectParseService(db)
    summary = await parse_service.get_project_parse_summary(project_id)
    
    return ProjectSummaryResponse(**summary)


@router.post("/{project_id}/reparse", response_model=ProjectParseResponse)
async def reparse_project(
    project_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    重新解析项目需求（用于需求变更场景）
    
    Args:
        project_id: 项目ID
        db: 数据库会话
        
    Returns:
        新的解析结果
    """
    try:
        parse_service = ProjectParseService(db)
        result = await parse_service.reparse_project(project_id)
        
        project = result["project"]
        tasks = result["tasks"]
        
        task_list = []
        for task in tasks:
            task_list.append(TaskInfo(
                id=task.id,
                title=task.title,
                description=task.description,
                estimated_hours=float(task.estimated_hours),
                priority=task.priority,
                required_skills=task.required_skills,
                deadline=task.deadline.isoformat() if task.deadline else None
            ))
        
        return ProjectParseResponse(
            project_id=project.id,
            project_name=project.name,
            description=project.description,
            estimated_hours=float(project.estimated_hours),
            core_skills=project.core_skills,
            tasks=task_list,
            tasks_count=len(tasks),
            status="success",
            message="项目重新解析成功"
        )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"重新解析失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"重新解析失败: {str(e)}"
        )


@router.get("/health")
async def health_check():
    """健康检查接口"""
    return {"status": "healthy", "service": "project_parse"}
