"""
成员相关的 Pydantic Schema
用于 API 请求和响应的数据验证
"""
from pydantic import BaseModel, EmailStr, Field, validator, computed_field
from typing import Optional, List
from datetime import date, datetime
from decimal import Decimal


# =====================================================
# 技能相关 Schema
# =====================================================

class SkillBase(BaseModel):
    """技能基础 Schema"""
    name: str = Field(..., max_length=100, description="技能名称")
    category: Optional[str] = Field(None, max_length=50, description="技能分类")
    description: Optional[str] = Field(None, description="技能描述")


class SkillCreate(SkillBase):
    """创建技能请求 Schema"""
    pass


class SkillResponse(SkillBase):
    """技能响应 Schema"""
    id: int
    created_at: datetime
    
    class Config:
        from_attributes = True


# =====================================================
# 成员技能关联 Schema
# =====================================================

class MemberSkillBase(BaseModel):
    """成员技能关联基础 Schema"""
    skill_id: int
    proficiency_score: int = Field(..., ge=0, le=100, description="熟练度（0-100）")
    last_used_date: Optional[date] = None
    certification: Optional[str] = Field(None, max_length=255)


class MemberSkillCreate(MemberSkillBase):
    """创建成员技能请求 Schema"""
    pass


class MemberSkillResponse(MemberSkillBase):
    """成员技能响应 Schema"""
    id: int
    skill_name: str  # 冗余字段，方便前端展示
    created_at: datetime
    
    class Config:
        from_attributes = True


# =====================================================
# 成员相关 Schema
# =====================================================

class MemberBase(BaseModel):
    """成员基础 Schema"""
    name: str = Field(..., max_length=100, description="姓名")
    email: EmailStr = Field(..., description="邮箱")
    department: Optional[str] = Field(None, max_length=100, description="部门")
    position: Optional[str] = Field(None, max_length=100, description="职位")
    status: Optional[str] = Field("active", description="状态")


class MemberCreate(MemberBase):
    """创建成员请求 Schema"""
    skills: Optional[List[MemberSkillCreate]] = Field(default=[], description="技能列表")
    max_workload_hours: Optional[Decimal] = Field(Decimal("40.00"), description="最大工作容量")
    
    # 游戏开发技能评分（可选，默认50分）
    comprehensive_experience: Optional[int] = Field(50, ge=0, le=100, description="综合经验")
    model_making: Optional[int] = Field(50, ge=0, le=100, description="模型制作")
    atmosphere_control: Optional[int] = Field(50, ge=0, le=100, description="氛围把控")
    engine_foundation: Optional[int] = Field(50, ge=0, le=100, description="引擎基础")
    business_function: Optional[int] = Field(50, ge=0, le=100, description="业务功能")
    ai_capability: Optional[int] = Field(50, ge=0, le=100, description="AI能力")
    
    # 性格/角色标签
    personality_type: Optional[str] = Field(None, max_length=20, description="性格类型（如INTP）")
    team_role: Optional[str] = Field(None, max_length=50, description="团队角色")
    
    # 任务容量
    task_capacity: Optional[int] = Field(5, ge=1, description="任务容量上限")


class MemberUpdate(BaseModel):
    """更新成员请求 Schema"""
    name: Optional[str] = Field(None, max_length=100)
    email: Optional[EmailStr] = None
    department: Optional[str] = Field(None, max_length=100)
    position: Optional[str] = Field(None, max_length=100)
    status: Optional[str] = None
    max_workload_hours: Optional[Decimal] = None


class MemberResponse(MemberBase):
    """成员响应 Schema"""
    id: int
    join_date: date
    current_workload_hours: Decimal
    max_workload_hours: Decimal
    
    # 游戏开发技能评分
    comprehensive_experience: Optional[int] = None
    model_making: Optional[int] = None
    atmosphere_control: Optional[int] = None
    engine_foundation: Optional[int] = None
    business_function: Optional[int] = None
    ai_capability: Optional[int] = None
    
    # 性格/角色
    personality_type: Optional[str] = None
    team_role: Optional[str] = None
    
    # 任务统计
    total_tasks_completed: int = 0
    average_quality_score: Optional[Decimal] = None
    average_completion_time_ratio: Optional[Decimal] = None
    current_task_count: int = 0
    task_capacity: int = 5
    
    # ChromaDB向量ID
    chroma_vector_id: Optional[str] = None
    
    created_at: datetime
    
    @computed_field
    @property
    def workload_percentage(self) -> float:
        """计算负载百分比"""
        current = float(self.current_workload_hours or 0)
        max_load = float(self.max_workload_hours or 40)
        return round((current / max_load) * 100, 2) if max_load > 0 else 0
    
    class Config:
        from_attributes = True


class MemberDetailResponse(MemberResponse):
    """成员详情响应 Schema（包含技能列表）"""
    skills: List[MemberSkillResponse] = []
    average_performance_score: Optional[float] = Field(None, description="历史平均表现分数")
    
    class Config:
        from_attributes = True


# =====================================================
# 历史表现记录 Schema
# =====================================================

class PerformanceRecordBase(BaseModel):
    """表现记录基础 Schema"""
    member_id: int
    project_id: Optional[int] = None
    role: Optional[str] = Field(None, max_length=50)
    quality_score: int = Field(..., ge=0, le=100, description="质量评分")
    efficiency_score: int = Field(..., ge=0, le=100, description="效率评分")
    collaboration_score: int = Field(..., ge=0, le=100, description="协作评分")
    feedback: Optional[str] = None


class PerformanceRecordCreate(PerformanceRecordBase):
    """创建表现记录请求 Schema"""
    evaluated_by: int


class PerformanceRecordResponse(PerformanceRecordBase):
    """表现记录响应 Schema"""
    id: int
    overall_score: Decimal  # 自动计算的综合分数
    evaluated_by: int
    evaluated_at: date
    created_at: datetime
    
    class Config:
        from_attributes = True


# =====================================================
# 成员列表查询参数
# =====================================================

class MemberListParams(BaseModel):
    """成员列表查询参数"""
    status: Optional[str] = Field(None, description="状态筛选")
    department: Optional[str] = Field(None, description="部门筛选")
    skill_id: Optional[int] = Field(None, description="技能筛选")
    min_proficiency: Optional[int] = Field(None, ge=0, le=100, description="最低熟练度")
    skip: int = Field(0, ge=0, description="跳过记录数")
    limit: int = Field(20, ge=1, le=100, description="返回记录数")


class TaskCompletionUpdate(BaseModel):
    """任务完成时的画像更新请求 Schema"""
    member_id: int = Field(..., description="成员ID")
    task_id: int = Field(..., description="任务ID")
    quality_score: int = Field(..., ge=0, le=100, description="交付质量评分")
    estimated_hours: float = Field(..., gt=0, description="预估工时")
    actual_hours: float = Field(..., gt=0, description="实际工时")
    task_skills: Optional[List[str]] = Field(default=[], description="任务涉及的技能名称列表")


class MemberProfileUpdate(BaseModel):
    """成员画像手动更新 Schema"""
    comprehensive_experience: Optional[int] = Field(None, ge=0, le=100)
    model_making: Optional[int] = Field(None, ge=0, le=100)
    atmosphere_control: Optional[int] = Field(None, ge=0, le=100)
    engine_foundation: Optional[int] = Field(None, ge=0, le=100)
    business_function: Optional[int] = Field(None, ge=0, le=100)
    ai_capability: Optional[int] = Field(None, ge=0, le=100)
    personality_type: Optional[str] = Field(None, max_length=20)
    team_role: Optional[str] = Field(None, max_length=50)
