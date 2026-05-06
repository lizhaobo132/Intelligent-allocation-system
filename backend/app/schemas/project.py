"""
项目和任务相关的 Pydantic Schema
"""
from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any
from datetime import date, datetime
from decimal import Decimal


# =====================================================
# 项目相关 Schema
# =====================================================

class ProjectBase(BaseModel):
    """项目基础 Schema"""
    name: str = Field(..., max_length=255, description="项目名称")
    description: Optional[str] = Field(None, description="项目描述")
    requirement_text: str = Field(..., description="原始需求文本")
    priority: Optional[int] = Field(1, ge=1, le=5, description="优先级")
    start_date: Optional[date] = None
    deadline: Optional[date] = None
    estimated_hours: Optional[Decimal] = None


class ProjectCreate(ProjectBase):
    """创建项目请求 Schema"""
    created_by: int = Field(..., description="创建人ID")


class ProjectUpdate(BaseModel):
    """更新项目请求 Schema"""
    name: Optional[str] = Field(None, max_length=255)
    description: Optional[str] = None
    status: Optional[str] = None
    priority: Optional[int] = Field(None, ge=1, le=5)
    deadline: Optional[date] = None
    leader_id: Optional[int] = None


class ProjectResponse(ProjectBase):
    """项目响应 Schema"""
    id: int
    status: str
    parsed_requirements: Optional[Dict[str, Any]] = Field(None, description="解析后的需求")
    leader_id: Optional[int] = None
    leader_name: Optional[str] = None  # 冗余字段
    created_by: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


# =====================================================
# 项目主导人推荐相关 Schema
# =====================================================

class LeaderCandidate(BaseModel):
    """主导人候选人 Schema"""
    member_id: int
    member_name: str
    total_score: float = Field(..., description="综合评分")
    skill_match_score: float = Field(..., description="技能匹配分")
    history_score: float = Field(..., description="历史表现分")
    workload_score: float = Field(..., description="负载因子分")
    recommendation_reason: str = Field(..., description="推荐理由")
    skills_matched: List[str] = Field(default=[], description="匹配的技能")
    current_workload: float = Field(..., description="当前工作负载")


class LeaderRecommendationRequest(BaseModel):
    """主导人推荐请求 Schema"""
    project_id: int
    top_n: int = Field(3, ge=1, le=10, description="返回候选人数量")


class LeaderRecommendationResponse(BaseModel):
    """主导人推荐响应 Schema"""
    project_id: int
    project_name: str
    candidates: List[LeaderCandidate]
    algorithm_version: str = Field(default="v1.0", description="算法版本")


# =====================================================
# 任务相关 Schema
# =====================================================

class TaskBase(BaseModel):
    """任务基础 Schema"""
    title: str = Field(..., max_length=255, description="任务标题")
    description: Optional[str] = None
    required_skills: Optional[List[Dict[str, Any]]] = Field(default=[], description="所需技能")
    estimated_hours: Optional[Decimal] = None
    priority: Optional[int] = Field(1, ge=1, le=5)
    deadline: Optional[date] = None


class TaskCreate(TaskBase):
    """创建任务请求 Schema"""
    project_id: int


class TaskUpdate(BaseModel):
    """更新任务请求 Schema"""
    title: Optional[str] = Field(None, max_length=255)
    description: Optional[str] = None
    status: Optional[str] = None
    actual_hours: Optional[Decimal] = None
    priority: Optional[int] = Field(None, ge=1, le=5)
    deadline: Optional[date] = None


class TaskResponse(TaskBase):
    """任务响应 Schema"""
    id: int
    project_id: int
    status: str
    actual_hours: Optional[Decimal] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


# =====================================================
# 任务分配相关 Schema
# =====================================================

class TaskAssignmentBase(BaseModel):
    """任务分配基础 Schema"""
    task_id: int
    member_id: int
    match_score: Optional[Decimal] = None
    recommendation_reason: Optional[str] = None


class TaskAssignmentCreate(TaskAssignmentBase):
    """创建任务分配请求 Schema"""
    assigned_by: int


class TaskAssignmentResponse(TaskAssignmentBase):
    """任务分配响应 Schema"""
    id: int
    assigned_by: int
    status: str
    assigned_at: datetime
    completed_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class TaskCandidate(BaseModel):
    """任务候选人 Schema"""
    member_id: int
    member_name: str
    match_score: float
    skill_match_details: List[Dict[str, Any]]
    current_workload: float
    recommendation_reason: str


class TaskRecommendationRequest(BaseModel):
    """任务分配推荐请求 Schema"""
    task_id: int
    top_n: int = Field(3, ge=1, le=10)


class TaskRecommendationResponse(BaseModel):
    """任务分配推荐响应 Schema"""
    task_id: int
    task_title: str
    candidates: List[TaskCandidate]


# =====================================================
# 通用响应 Schema
# =====================================================

class MessageResponse(BaseModel):
    """通用消息响应"""
    message: str
    data: Optional[Any] = None


class PaginatedResponse(BaseModel):
    """分页响应"""
    total: int
    skip: int
    limit: int
    items: List[Any]
