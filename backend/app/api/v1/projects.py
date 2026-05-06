"""
项目管理和推荐相关 API 路由
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List
from loguru import logger

from app.core.database import get_db
from app.models import Project, Member
from app.schemas.project import (
    ProjectCreate,
    ProjectUpdate,
    ProjectResponse,
    LeaderRecommendationRequest,
    LeaderRecommendationResponse,
    MessageResponse,
)
from app.services.glm_service import glm_service
from app.services.vector_service import embedding_service
from app.services.recommendation_service import recommendation_engine

router = APIRouter(prefix="/projects", tags=["项目管理"])


# =====================================================
# 项目 CRUD 接口
# =====================================================

@router.post("/", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_project(
    project_data: ProjectCreate,
    db: AsyncSession = Depends(get_db)
):
    """
    创建新项目
    
    自动执行：
    1. 使用 GLM-4 解析需求文本
    2. 生成需求向量（用于后续推荐）
    """
    try:
        # 1. 使用 LLM 解析需求
        logger.info(f"开始解析项目需求: {project_data.name}")
        parsed_requirements = await glm_service.parse_project_requirements(
            project_data.requirement_text
        )
        
        # 2. 生成需求向量
        requirement_embedding = await embedding_service.generate_embedding(
            project_data.requirement_text
        )
        
        # 3. 创建项目对象
        new_project = Project(
            name=project_data.name,
            description=project_data.description,
            requirement_text=project_data.requirement_text,
            parsed_requirements=parsed_requirements,
            priority=project_data.priority,
            start_date=project_data.start_date,
            deadline=project_data.deadline,
            estimated_hours=project_data.estimated_hours,
            requirement_embedding=requirement_embedding,
            created_by=project_data.created_by,
            status="planning"
        )
        
        db.add(new_project)
        await db.commit()
        await db.refresh(new_project)
        
        logger.info(f"项目创建成功: {new_project.name} (ID: {new_project.id})")
        
        return ProjectResponse.from_orm(new_project)
        
    except Exception as e:
        logger.error(f"创建项目失败: {str(e)}")
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"创建项目失败: {str(e)}"
        )


@router.get("/", response_model=List[ProjectResponse])
async def list_projects(
    skip: int = 0,
    limit: int = 20,
    status_filter: str = None,
    db: AsyncSession = Depends(get_db)
):
    """
    获取项目列表
    """
    query = select(Project)
    
    if status_filter:
        query = query.where(Project.status == status_filter)
    
    query = query.offset(skip).limit(limit).order_by(Project.created_at.desc())
    
    result = await db.execute(query)
    projects = result.scalars().all()
    
    # 查询主导人姓名（如果有）
    response_list = []
    for project in projects:
        project_dict = ProjectResponse.from_orm(project).dict()
        
        if project.leader_id:
            leader = await db.get(Member, project.leader_id)
            project_dict["leader_name"] = leader.name if leader else None
        
        response_list.append(ProjectResponse(**project_dict))
    
    return response_list


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project_detail(
    project_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    获取项目详情
    """
    project = await db.get(Project, project_id)
    
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="项目不存在"
        )
    
    # 查询主导人姓名
    leader_name = None
    if project.leader_id:
        leader = await db.get(Member, project.leader_id)
        leader_name = leader.name if leader else None
    
    project_dict = ProjectResponse.from_orm(project).dict()
    project_dict["leader_name"] = leader_name
    
    return ProjectResponse(**project_dict)


@router.patch("/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: int,
    project_data: ProjectUpdate,
    db: AsyncSession = Depends(get_db)
):
    """
    更新项目信息
    """
    project = await db.get(Project, project_id)
    
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="项目不存在"
        )
    
    # 更新字段
    update_data = project_data.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(project, field, value)
    
    await db.commit()
    await db.refresh(project)
    
    logger.info(f"项目更新成功: {project.name} (ID: {project_id})")
    return ProjectResponse.from_orm(project)


# =====================================================
# 主导人推荐接口（核心功能）
# =====================================================

@router.post("/recommend-leader", response_model=LeaderRecommendationResponse)
async def recommend_project_leader(
    request: LeaderRecommendationRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    为项目推荐主导人
    
    这是系统的核心功能之一，使用智能推荐算法：
    - 技能匹配度（60%）
    - 历史表现（30%）
    - 当前负载（10%）
    
    返回 Top N 推荐候选人及详细理由
    """
    try:
        # 获取项目信息
        project = await db.get(Project, request.project_id)
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="项目不存在"
            )
        
        logger.info(f"开始为项目 '{project.name}' 推荐主导人，返回 Top {request.top_n}")
        
        # 调用推荐引擎
        candidates = await recommendation_engine.recommend_project_leader(
            db=db,
            project_id=request.project_id,
            top_n=request.top_n
        )
        
        if not candidates:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="未找到合适的候选人，请检查是否有成员具备相关技能"
            )
        
        # 构建响应
        response = LeaderRecommendationResponse(
            project_id=project.id,
            project_name=project.name,
            candidates=candidates,
            algorithm_version="v1.0"
        )
        
        logger.info(
            f"推荐完成，返回 {len(candidates)} 名候选人，"
            f"最高分: {candidates[0].total_score:.2f}"
        )
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"推荐主导人失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"推荐失败: {str(e)}"
        )


@router.post("/{project_id}/assign-leader", response_model=MessageResponse)
async def assign_project_leader(
    project_id: int,
    leader_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    为项目分配主导人
    
    可以是推荐的候选人，也可以是人工指定
    """
    # 检查项目是否存在
    project = await db.get(Project, project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="项目不存在"
        )
    
    # 检查成员是否存在
    member = await db.get(Member, leader_id)
    if not member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="成员不存在"
        )
    
    if member.status != "active":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="该成员当前状态不可用"
        )
    
    # 分配主导人
    project.leader_id = leader_id
    project.status = "in_progress"
    
    await db.commit()
    
    logger.info(f"项目 '{project.name}' 已分配主导人: {member.name}")
    
    return MessageResponse(
        message=f"项目主导人已分配：{member.name}",
        data={"project_id": project_id, "leader_id": leader_id}
    )


# =====================================================
# 需求重新解析接口
# =====================================================

@router.post("/{project_id}/reparse-requirements", response_model=ProjectResponse)
async def reparse_project_requirements(
    project_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    重新解析项目需求
    
    当需求文本更新后，可以调用此接口重新使用 LLM 解析
    """
    project = await db.get(Project, project_id)
    
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="项目不存在"
        )
    
    try:
        # 重新解析
        parsed_requirements = await glm_service.parse_project_requirements(
            project.requirement_text
        )
        
        # 重新生成向量
        requirement_embedding = await embedding_service.generate_embedding(
            project.requirement_text
        )
        
        # 更新数据库
        project.parsed_requirements = parsed_requirements
        project.requirement_embedding = requirement_embedding
        
        await db.commit()
        await db.refresh(project)
        
        logger.info(f"项目需求重新解析成功: {project.name}")
        return ProjectResponse.from_orm(project)
        
    except Exception as e:
        logger.error(f"重新解析需求失败: {str(e)}")
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"解析失败: {str(e)}"
        )
