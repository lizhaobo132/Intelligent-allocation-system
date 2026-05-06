"""
成员相关的 SQLAlchemy 模型
"""
from sqlalchemy import Column, Integer, String, Date, DECIMAL, TIMESTAMP, ForeignKey, Text, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from pgvector.sqlalchemy import Vector

from app.core.database import Base


class Member(Base):
    """成员基础信息模型"""
    __tablename__ = "members"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, comment="姓名")
    email = Column(String(255), unique=True, nullable=False, index=True, comment="邮箱")
    department = Column(String(100), comment="部门")
    position = Column(String(100), comment="职位")
    status = Column(String(20), default="active", comment="状态")
    join_date = Column(Date, default=func.current_date(), comment="入职日期")
    
    # 向量字段（OpenAI embedding 维度为 1536）
    skill_embedding = Column(Vector(1536), comment="技能向量")
    
    # 负载相关
    current_workload_hours = Column(DECIMAL(5, 2), default=0, comment="当前工作负载（小时/周）")
    max_workload_hours = Column(DECIMAL(5, 2), default=40, comment="最大工作容量（小时/周）")
    
    # 游戏开发专业技能评分（0-100）
    comprehensive_experience = Column(Integer, default=50, comment="综合经验")
    model_making = Column(Integer, default=50, comment="模型制作")
    atmosphere_control = Column(Integer, default=50, comment="氛围把控")
    engine_foundation = Column(Integer, default=50, comment="引擎基础")
    business_function = Column(Integer, default=50, comment="业务功能")
    ai_capability = Column(Integer, default=50, comment="AI能力")
    
    # 性格/角色标签
    personality_type = Column(String(20), comment="性格类型（如INTP）")
    team_role = Column(String(50), comment="团队角色（技术专家/协调者/执行者等）")
    
    # 任务统计
    total_tasks_completed = Column(Integer, default=0, comment="历史完成任务数")
    average_quality_score = Column(DECIMAL(5, 2), comment="平均质量评分")
    average_completion_time_ratio = Column(DECIMAL(5, 2), comment="平均完成时间比率")
    current_task_count = Column(Integer, default=0, comment="当前任务数量")
    task_capacity = Column(Integer, default=5, comment="任务容量上限")
    
    # ChromaDB向量ID（用于关联）
    chroma_vector_id = Column(String(100), unique=True, comment="ChromaDB中的向量ID")
    
    # 时间戳
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())
    
    # 关系映射
    skills = relationship("MemberSkill", back_populates="member", cascade="all, delete-orphan")
    performance_records = relationship("PerformanceRecord", back_populates="member", foreign_keys="PerformanceRecord.member_id")
    led_projects = relationship("Project", back_populates="leader", foreign_keys="Project.leader_id")
    task_assignments = relationship("TaskAssignment", back_populates="member", foreign_keys="[TaskAssignment.member_id]")


class Skill(Base):
    """技能标签库模型"""
    __tablename__ = "skills"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False, comment="技能名称")
    category = Column(String(50), comment="技能分类")
    description = Column(Text, comment="技能描述")
    embedding = Column(Vector(1536), comment="技能向量")
    created_at = Column(TIMESTAMP, server_default=func.now())
    
    # 关系映射
    member_skills = relationship("MemberSkill", back_populates="skill")


class MemberSkill(Base):
    """成员技能关联模型"""
    __tablename__ = "member_skills"
    
    id = Column(Integer, primary_key=True, index=True)
    member_id = Column(Integer, ForeignKey("members.id", ondelete="CASCADE"), nullable=False)
    skill_id = Column(Integer, ForeignKey("skills.id", ondelete="CASCADE"), nullable=False)
    proficiency_score = Column(Integer, nullable=False, comment="熟练度（0-100）")
    last_used_date = Column(Date, comment="最后使用日期")
    certification = Column(String(255), comment="相关认证")
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())
    
    # 关系映射
    member = relationship("Member", back_populates="skills")
    skill = relationship("Skill", back_populates="member_skills")


class PerformanceRecord(Base):
    """历史表现记录模型"""
    __tablename__ = "performance_records"
    
    id = Column(Integer, primary_key=True, index=True)
    member_id = Column(Integer, ForeignKey("members.id", ondelete="CASCADE"), nullable=False)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="SET NULL"))
    role = Column(String(50), comment="项目角色")
    is_leader = Column(Boolean, default=False, comment="是否担任该项目的主导人")
    
    # 三维评分
    quality_score = Column(Integer, comment="质量评分（0-100）")
    efficiency_score = Column(Integer, comment="效率评分（0-100）")
    collaboration_score = Column(Integer, comment="协作评分（0-100）")
    overall_score = Column(DECIMAL(5, 2), comment="综合评分（自动计算）")
    
    feedback = Column(Text, comment="文字反馈")
    evaluated_by = Column(Integer, ForeignKey("members.id"))
    evaluated_at = Column(Date, default=func.current_date())
    created_at = Column(TIMESTAMP, server_default=func.now())
    
    # 关系映射
    member = relationship("Member", back_populates="performance_records", foreign_keys=[member_id])
    project = relationship("Project", back_populates="performance_records")
