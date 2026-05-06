"""
任务分配相关 API 路由
实现任务-成员智能匹配和分配功能
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
import logging

from app.core.database import get_db
from app.services.task_matching_service import TaskMatchingEngine
from app.models.project import Task
from app.models.member import Member

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/tasks", tags=["任务分配"])


# =====================================================
# Pydantic Schemas
# =====================================================

class MemberRecommendation(BaseModel):
    """成员推荐结果"""
    member_id: int
    member_name: str
    department: str
    position: str
    total_score: float = Field(..., description="综合评分（0-100）")
    score_breakdown: Dict[str, float] = Field(..., description="评分明细")
    current_workload: float
    workload_rate: float = Field(..., description="负载率（百分比）")
    tasks_completed: int
    recommendation_reason: str
    is_overloaded: bool = Field(..., description="是否负载过高")


class TaskRecommendationResponse(BaseModel):
    """任务推荐响应"""
    task_id: int
    task_title: str
    estimated_hours: float
    required_skills: Optional[Dict[str, List[str]]]
    recommendations: List[MemberRecommendation]
    total_candidates: int


class TaskAssignRequest(BaseModel):
    """任务分配请求"""
    task_id: int = Field(..., description="任务ID")
    member_id: int = Field(..., description="成员ID")
    assigned_by: int = Field(..., description="分配人ID（项目经理）")
    match_score: Optional[float] = Field(None, description="匹配分数（可选）")
    
    class Config:
        json_schema_extra = {
            "example": {
                "task_id": 1001,
                "member_id": 5,
                "assigned_by": 1,
                "match_score": 87.5
            }
        }


class TaskAssignResponse(BaseModel):
    """任务分配响应"""
    assignment_id: int
    task_id: int
    task_title: str
    member_id: int
    member_name: str
    estimated_hours: float
    new_workload: float
    workload_rate: float
    assigned_at: str
    status: str
    message: str


# =====================================================
# API 路由
# =====================================================

@router.get("/{task_id}/recommend", response_model=TaskRecommendationResponse)
async def recommend_members_for_task(
    task_id: int,
    top_n: int = Query(5, ge=1, le=20, description="返回候选人数量"),
    include_overloaded: bool = Query(False, description="是否包含负载过高的成员"),
    db: Session = Depends(get_db)
):
    """
    为任务推荐最匹配的成员（核心接口）
    
    匹配算法：
    - 技能匹配 40%（基于游戏开发6维度技能）
    - 历史效率 30%（同类任务平均交付效率）
    - 负载均衡 20%（当前负载越低越好）
    - 成长性奖励 10%（学习意愿和成长空间）
    
    Args:
        task_id: 任务ID
        top_n: 返回候选人数量（默认5个）
        include_overloaded: 是否包含负载>95%的成员
        db: 数据库会话
        
    Returns:
        推荐成员列表，包含详细评分和推荐理由
    """
    try:
        # 验证任务是否存在
        task = db.query(Task).filter(Task.id == task_id).first()
        if not task:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"任务不存在: {task_id}"
            )
        
        # 调用匹配引擎
        logger.info(f"开始为任务 '{task.title}' (ID: {task_id}) 推荐成员")
        matching_engine = TaskMatchingEngine(db)
        
        recommendations = await matching_engine.match_task_to_members(
            task_id=task_id,
            top_n=top_n,
            include_overloaded=include_overloaded
        )
        
        # 构建响应
        recommendation_list = []
        for rec in recommendations:
            recommendation_list.append(MemberRecommendation(**rec))
        
        return TaskRecommendationResponse(
            task_id=task.id,
            task_title=task.title,
            estimated_hours=float(task.estimated_hours or 0),
            required_skills=task.required_skills,
            recommendations=recommendation_list,
            total_candidates=len(recommendations)
        )
        
    except ValueError as e:
        logger.error(f"推荐失败（数据验证错误）: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"推荐失败（服务器错误）: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"推荐失败: {str(e)}"
        )


@router.post("/assign", response_model=TaskAssignResponse)
async def assign_task(
    request: TaskAssignRequest,
    db: Session = Depends(get_db)
):
    """
    分配任务给成员（确认分配）
    
    功能：
    1. 创建任务分配记录（TaskAssignment）
    2. 更新成员的当前负载（current_workload_hours）
    3. 更新任务状态为 assigned
    4. 增加成员的 tasks_in_progress 计数
    
    Args:
        request: 任务分配请求
        db: 数据库会话
        
    Returns:
        分配结果信息
    """
    try:
        # 验证分配人是否存在
        assigner = db.query(Member).filter(Member.id == request.assigned_by).first()
        if not assigner:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"分配人不存在: {request.assigned_by}"
            )
        
        # 调用匹配引擎的分配方法
        logger.info(
            f"任务分配请求: Task {request.task_id} -> Member {request.member_id}"
        )
        matching_engine = TaskMatchingEngine(db)
        
        result = matching_engine.assign_task_to_member(
            task_id=request.task_id,
            member_id=request.member_id,
            assigned_by=request.assigned_by,
            match_score=request.match_score or 0.0
        )
        
        return TaskAssignResponse(**result)
        
    except ValueError as e:
        logger.error(f"分配失败（数据验证错误）: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"分配失败（服务器错误）: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"分配失败: {str(e)}"
        )


@router.get("/{task_id}")
async def get_task_detail(
    task_id: int,
    db: Session = Depends(get_db)
):
    """
    获取任务详情
    
    Args:
        task_id: 任务ID
        db: 数据库会话
        
    Returns:
        任务详细信息
    """
    task = db.query(Task).filter(Task.id == task_id).first()
    
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="任务不存在"
        )
    
    return {
        "id": task.id,
        "title": task.title,
        "description": task.description,
        "required_skills": task.required_skills,
        "status": task.status,
        "estimated_hours": float(task.estimated_hours or 0),
        "actual_hours": float(task.actual_hours or 0) if task.actual_hours else None,
        "priority": task.priority,
        "deadline": task.deadline.isoformat() if task.deadline else None,
        "project_id": task.project_id,
        "created_at": task.created_at.isoformat() if task.created_at else None
    }


@router.get("/")
async def list_tasks(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    status_filter: Optional[str] = Query(None, description="任务状态筛选"),
    project_id: Optional[int] = Query(None, description="项目ID筛选"),
    db: Session = Depends(get_db)
):
    """
    获取任务列表
    
    Args:
        skip: 跳过数量（分页）
        limit: 限制数量
        status_filter: 状态筛选（如 unassigned, assigned, in_progress, completed）
        project_id: 项目ID筛选
        db: 数据库会话
        
    Returns:
        任务列表
    """
    query = db.query(Task)
    
    # 应用筛选条件
    if status_filter:
        query = query.filter(Task.status == status_filter)
    if project_id:
        query = query.filter(Task.project_id == project_id)
    
    # 分页
    query = query.offset(skip).limit(limit).order_by(Task.created_at.desc())
    
    tasks = query.all()
    
    return {
        "tasks": [
            {
                "id": task.id,
                "title": task.title,
                "status": task.status,
                "estimated_hours": float(task.estimated_hours or 0),
                "priority": task.priority,
                "project_id": task.project_id,
                "deadline": task.deadline.isoformat() if task.deadline else None
            }
            for task in tasks
        ],
        "total": len(tasks)
    }


@router.get("/{task_id}/assignments")
async def get_task_assignments(
    task_id: int,
    db: Session = Depends(get_db)
):
    """
    获取任务的分配记录
    
    Args:
        task_id: 任务ID
        db: 数据库会话
        
    Returns:
        分配记录列表
    """
    from app.models.project import TaskAssignment
    
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="任务不存在"
        )
    
    assignments = db.query(TaskAssignment).filter(
        TaskAssignment.task_id == task_id
    ).all()
    
    result = []
    for assignment in assignments:
        member = db.query(Member).filter(Member.id == assignment.member_id).first()
        result.append({
            "assignment_id": assignment.id,
            "member_id": assignment.member_id,
            "member_name": member.name if member else "未知",
            "status": assignment.status,
            "match_score": float(assignment.match_score or 0),
            "assigned_at": assignment.assigned_at.isoformat() if assignment.assigned_at else None,
            "completed_at": assignment.completed_at.isoformat() if assignment.completed_at else None
        })
    
    return {
        "task_id": task_id,
        "task_title": task.title,
        "assignments": result,
        "total": len(result)
    }
