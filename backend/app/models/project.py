"""
项目和任务相关的 SQLAlchemy 模型
"""
from sqlalchemy import Column, Integer, String, Date, DECIMAL, TIMESTAMP, ForeignKey, Text, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from pgvector.sqlalchemy import Vector

from app.core.database import Base


class Project(Base):
    """项目模型"""
    __tablename__ = "projects"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, comment="项目名称")
    description = Column(Text, comment="项目描述")
    requirement_text = Column(Text, comment="原始需求文本")
    parsed_requirements = Column(JSON, comment="LLM解析后的结构化需求")
    
    status = Column(String(50), default="planning", index=True, comment="项目状态")
    priority = Column(Integer, default=1, comment="优先级（1-5）")
    
    start_date = Column(Date, comment="开始日期")
    deadline = Column(Date, comment="截止日期")
    estimated_hours = Column(DECIMAL(6, 2), comment="预估总工时")
    
    leader_id = Column(Integer, ForeignKey("members.id"), comment="项目主导人")
    requirement_embedding = Column(Vector(1536), comment="需求向量")
    core_skills = Column(JSON, comment='核心技能要求，格式：{"required": ["技能1"], "optional": ["技能2"]}')
    
    created_by = Column(Integer, ForeignKey("members.id"), comment="创建人（项目经理）")
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())
    
    # 关系映射
    leader = relationship("Member", back_populates="led_projects", foreign_keys=[leader_id])
    requirements = relationship("ProjectRequirement", back_populates="project", cascade="all, delete-orphan")
    tasks = relationship("Task", back_populates="project", cascade="all, delete-orphan")
    performance_records = relationship("PerformanceRecord", back_populates="project")
    recommendation_logs = relationship("RecommendationLog", back_populates="project")


class ProjectRequirement(Base):
    """项目技能需求模型"""
    __tablename__ = "project_requirements"
    
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    skill_id = Column(Integer, ForeignKey("skills.id"), nullable=False)
    required_level = Column(Integer, comment="要求熟练度（0-100）")
    priority = Column(String(20), default="medium", comment="优先级")
    created_at = Column(TIMESTAMP, server_default=func.now())
    
    # 关系映射
    project = relationship("Project", back_populates="requirements")
    skill = relationship("Skill")


class Task(Base):
    """任务模型"""
    __tablename__ = "tasks"
    
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(255), nullable=False, comment="任务标题")
    description = Column(Text, comment="任务描述")
    required_skills = Column(JSON, comment="所需技能（JSON数组）")
    
    status = Column(String(50), default="unassigned", index=True, comment="任务状态")
    estimated_hours = Column(DECIMAL(5, 2), comment="预估工时")
    actual_hours = Column(DECIMAL(5, 2), comment="实际工时")
    priority = Column(Integer, default=1, comment="优先级")
    deadline = Column(Date, comment="截止日期")
    
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())
    
    # 关系映射
    project = relationship("Project", back_populates="tasks")
    assignments = relationship("TaskAssignment", back_populates="task", cascade="all, delete-orphan")


class TaskAssignment(Base):
    """任务分配模型"""
    __tablename__ = "task_assignments"
    
    id = Column(Integer, primary_key=True, index=True)
    task_id = Column(Integer, ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False)
    member_id = Column(Integer, ForeignKey("members.id", ondelete="CASCADE"), nullable=False)
    assigned_by = Column(Integer, ForeignKey("members.id"), comment="分配人")
    
    match_score = Column(DECIMAL(5, 2), comment="匹配度分数")
    recommendation_reason = Column(Text, comment="推荐理由")
    status = Column(String(50), default="pending", comment="分配状态")
    
    assigned_at = Column(TIMESTAMP, server_default=func.now())
    completed_at = Column(TIMESTAMP, comment="完成时间")
    
    # 关系映射
    task = relationship("Task", back_populates="assignments")
    member = relationship("Member", back_populates="task_assignments", foreign_keys=[member_id])
    assigner = relationship("Member", foreign_keys=[assigned_by])


class RecommendationLog(Base):
    """推荐记录模型（用于审计和优化）"""
    __tablename__ = "recommendation_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"))
    recommendation_type = Column(String(50), comment="推荐类型")
    candidates = Column(JSON, comment="候选人列表")
    selected_member_id = Column(Integer, ForeignKey("members.id"), comment="最终选择")
    algorithm_version = Column(String(50), comment="算法版本")
    created_at = Column(TIMESTAMP, server_default=func.now())
    
    # 关系映射
    project = relationship("Project", back_populates="recommendation_logs")
    selected_member = relationship("Member")
