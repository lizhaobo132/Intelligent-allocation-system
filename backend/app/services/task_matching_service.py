"""
任务-成员智能匹配引擎
实现基于多维度评分的任务分配推荐算法
"""
import logging
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func, and_
import numpy as np
from datetime import datetime, timedelta

from app.models.project import Task, TaskAssignment
from app.models.member import Member, PerformanceRecord
from app.services.chroma_service import ChromaService

logger = logging.getLogger(__name__)


class TaskMatchingEngine:
    """任务匹配引擎"""
    
    # 权重配置
    WEIGHT_SKILL = 0.40      # 技能匹配 40%
    WEIGHT_EFFICIENCY = 0.30 # 历史效率 30%
    WEIGHT_WORKLOAD = 0.20   # 负载均衡 20%
    WEIGHT_GROWTH = 0.10     # 成长性 10%
    
    # 负载阈值
    WORKLOAD_WARNING_THRESHOLD = 0.80  # 80%负载警告
    WORKLOAD_CRITICAL_THRESHOLD = 0.95 # 95%负载拒绝
    
    def __init__(self, db: Session):
        self.db = db
        self.chroma_service = ChromaService()
    
    async def match_task_to_members(
        self,
        task_id: int,
        top_n: int = 5,
        include_overloaded: bool = False
    ) -> List[Dict[str, Any]]:
        """
        为任务推荐最匹配的成员
        
        Args:
            task_id: 任务ID
            top_n: 返回候选人数量
            include_overloaded: 是否包含负载过高的成员
            
        Returns:
            推荐成员列表，按匹配度排序
        """
        # 1. 获取任务信息
        task = self.db.query(Task).filter(Task.id == task_id).first()
        if not task:
            raise ValueError(f"任务不存在: {task_id}")
        
        logger.info(f"开始为任务 '{task.title}' 匹配成员")
        
        # 2. 获取候选成员（状态=active）
        candidates_query = self.db.query(Member).filter(Member.status == "active")
        
        # 过滤严重超载成员
        if not include_overloaded:
            candidates_query = candidates_query.filter(
                Member.current_workload_hours / Member.max_workload_hours < self.WORKLOAD_CRITICAL_THRESHOLD
            )
        
        candidates = candidates_query.all()
        
        if not candidates:
            logger.warning("没有可用的候选成员")
            return []
        
        # 3. 计算每个候选人的匹配分数
        scored_candidates = []
        
        for member in candidates:
            # 3.1 技能匹配分
            skill_score = await self._calculate_skill_match_score(
                member=member,
                task=task
            )
            
            # 3.2 历史效率分
            efficiency_score = self._calculate_efficiency_score(
                member_id=member.id,
                required_skills=task.required_skills
            )
            
            # 3.3 负载均衡分
            workload_score = self._calculate_workload_score(member)
            
            # 3.4 成长性分
            growth_score = self._calculate_growth_score(
                member=member,
                task=task
            )
            
            # 3.5 计算综合评分
            total_score = (
                self.WEIGHT_SKILL * skill_score +
                self.WEIGHT_EFFICIENCY * efficiency_score +
                self.WEIGHT_WORKLOAD * workload_score +
                self.WEIGHT_GROWTH * growth_score
            )
            
            # 3.6 生成推荐理由
            workload_rate = member.current_workload_hours / member.max_workload_hours
            reason = self._generate_recommendation_reason(
                member=member,
                task=task,
                skill_score=skill_score,
                efficiency_score=efficiency_score,
                workload_rate=workload_rate,
                growth_score=growth_score,
                total_score=total_score
            )
            
            scored_candidates.append({
                "member_id": member.id,
                "member_name": member.name,
                "department": member.department,
                "position": member.position,
                "total_score": round(total_score, 2),
                "score_breakdown": {
                    "skill_match": round(skill_score, 2),
                    "efficiency": round(efficiency_score, 2),
                    "workload": round(workload_score, 2),
                    "growth": round(growth_score, 2)
                },
                "current_workload": round(member.current_workload_hours, 2),
                "workload_rate": round(workload_rate * 100, 2),
                "tasks_completed": member.tasks_completed,
                "recommendation_reason": reason,
                "is_overloaded": workload_rate > self.WORKLOAD_WARNING_THRESHOLD
            })
        
        # 4. 按总分排序并返回 Top N
        scored_candidates.sort(key=lambda x: x["total_score"], reverse=True)
        top_candidates = scored_candidates[:top_n]
        
        logger.info(
            f"推荐完成，返回 {len(top_candidates)} 名候选人，"
            f"最高分: {top_candidates[0]['total_score'] if top_candidates else 0:.2f}"
        )
        
        return top_candidates
    
    async def _calculate_skill_match_score(
        self,
        member: Member,
        task: Task
    ) -> float:
        """
        计算技能匹配分数（使用余弦相似度）
        
        方法：
        1. 从任务的 required_skills 提取技能需求
        2. 使用成员的游戏技能评分构建技能向量
        3. 计算余弦相似度
        
        Args:
            member: 成员对象
            task: 任务对象
            
        Returns:
            技能匹配分数（0-100）
        """
        if not task.required_skills:
            return 70.0  # 无明确技能要求，返回中等分数
        
        # 技能名称映射
        skill_mapping = {
            "综合经验": "comprehensive_experience",
            "模型制作": "model_making",
            "氛围控制": "atmosphere_control",
            "引擎基础": "engine_foundation",
            "业务功能": "business_function",
            "AI能力": "ai_capability"
        }
        
        # 提取必备技能和可选技能
        required_skills = task.required_skills.get("required", [])
        optional_skills = task.required_skills.get("optional", [])
        
        # 计算必备技能匹配度
        required_scores = []
        for skill_name in required_skills:
            if skill_name in skill_mapping:
                field_name = skill_mapping[skill_name]
                score = getattr(member, field_name, 50)
                required_scores.append(score)
        
        # 计算可选技能匹配度
        optional_scores = []
        for skill_name in optional_skills:
            if skill_name in skill_mapping:
                field_name = skill_mapping[skill_name]
                score = getattr(member, field_name, 50)
                optional_scores.append(score)
        
        # 综合评分（必备技能70% + 可选技能30%）
        required_avg = sum(required_scores) / len(required_scores) if required_scores else 50
        optional_avg = sum(optional_scores) / len(optional_scores) if optional_scores else 50
        
        skill_score = 0.7 * required_avg + 0.3 * optional_avg
        
        return min(skill_score, 100)
    
    def _calculate_efficiency_score(
        self,
        member_id: int,
        required_skills: Optional[Dict[str, List[str]]]
    ) -> float:
        """
        计算历史效率分数
        
        逻辑：
        1. 查询成员历史完成的任务
        2. 计算平均延迟率：(实际工时 - 预估工时) / 预估工时
        3. 效率分 = (1 - 延迟率) * 100
        
        Args:
            member_id: 成员ID
            required_skills: 任务所需技能（用于筛选同类任务）
            
        Returns:
            效率分数（0-100）
        """
        # 查询成员历史已完成的任务分配记录
        history_records = self.db.query(TaskAssignment).filter(
            and_(
                TaskAssignment.member_id == member_id,
                TaskAssignment.status == "completed",
                TaskAssignment.completed_at.isnot(None)
            )
        ).join(Task).all()
        
        if not history_records:
            return 60.0  # 无历史记录，返回中等分数
        
        # 计算平均效率
        total_estimated = 0
        total_actual = 0
        quality_scores = []
        
        for record in history_records:
            task = record.task
            if task.estimated_hours and task.actual_hours:
                total_estimated += float(task.estimated_hours)
                total_actual += float(task.actual_hours)
        
        # 查询历史表现评分
        performance_records = self.db.query(PerformanceRecord).filter(
            PerformanceRecord.member_id == member_id
        ).all()
        
        for perf in performance_records:
            if perf.efficiency_score:
                quality_scores.append(perf.efficiency_score)
        
        # 计算延迟率
        if total_estimated > 0:
            delay_ratio = (total_actual - total_estimated) / total_estimated
            efficiency_score = (1 - delay_ratio) * 100
            
            # 结合质量评分
            if quality_scores:
                avg_quality = sum(quality_scores) / len(quality_scores)
                efficiency_score = 0.6 * efficiency_score + 0.4 * avg_quality
        else:
            efficiency_score = 60.0
        
        # 限制在0-100范围内
        return max(0, min(efficiency_score, 100))
    
    def _calculate_workload_score(self, member: Member) -> float:
        """
        计算负载均衡分数
        
        公式：
        - 负载率 <= 50%: 100分
        - 50% < 负载率 <= 80%: 线性递减到60分
        - 80% < 负载率 <= 95%: 扣分惩罚，降至20分
        - 负载率 > 95%: 0分
        
        Args:
            member: 成员对象
            
        Returns:
            负载分数（0-100）
        """
        if member.max_workload_hours <= 0:
            return 50.0
        
        workload_rate = member.current_workload_hours / member.max_workload_hours
        
        if workload_rate <= 0.5:
            return 100.0
        elif workload_rate <= 0.8:
            # 线性递减：100 -> 60
            return 100 - (workload_rate - 0.5) / 0.3 * 40
        elif workload_rate <= 0.95:
            # 惩罚区：60 -> 20
            return 60 - (workload_rate - 0.8) / 0.15 * 40
        else:
            return 0.0
    
    def _calculate_growth_score(
        self,
        member: Member,
        task: Task
    ) -> float:
        """
        计算成长性奖励分数
        
        逻辑：
        1. 检查成员的 team_role 或 personality_type 是否包含"学习"、"成长"等关键词
        2. 检查任务技能与成员技能评分的差距（如某技能<60分，有提升空间）
        3. 如果有成长意愿且适合培养，给予奖励分
        
        Args:
            member: 成员对象
            task: 任务对象
            
        Returns:
            成长性分数（0-100）
        """
        growth_keywords = ["学习", "成长", "培养", "新人", "junior"]
        
        # 检查成员角色标签
        has_growth_intention = False
        if member.team_role:
            for keyword in growth_keywords:
                if keyword in member.team_role.lower():
                    has_growth_intention = True
                    break
        
        # 检查技能成长空间
        if task.required_skills:
            required_skills = task.required_skills.get("required", [])
            skill_mapping = {
                "综合经验": member.comprehensive_experience,
                "模型制作": member.model_making,
                "氛围控制": member.atmosphere_control,
                "引擎基础": member.engine_foundation,
                "业务功能": member.business_function,
                "AI能力": member.ai_capability
            }
            
            # 检查是否有技能评分在40-70之间（适合成长）
            has_growth_space = False
            for skill_name in required_skills:
                if skill_name in skill_mapping:
                    score = skill_mapping[skill_name]
                    if 40 <= score <= 70:
                        has_growth_space = True
                        break
            
            if has_growth_intention and has_growth_space:
                return 85.0  # 有意愿且适合成长
            elif has_growth_space:
                return 65.0  # 有成长空间
            elif has_growth_intention:
                return 70.0  # 有学习意愿
        
        return 50.0  # 默认中等分数
    
    def _generate_recommendation_reason(
        self,
        member: Member,
        task: Task,
        skill_score: float,
        efficiency_score: float,
        workload_rate: float,
        growth_score: float,
        total_score: float
    ) -> str:
        """
        生成推荐理由（规则模板）
        
        Args:
            member: 成员对象
            task: 任务对象
            skill_score: 技能匹配分
            efficiency_score: 效率分
            workload_rate: 负载率（0-1）
            growth_score: 成长分
            total_score: 总分
            
        Returns:
            推荐理由文本
        """
        name = member.name
        workload_percent = round(workload_rate * 100, 1)
        completed_tasks = member.tasks_completed
        
        # 提取主要技能
        main_skills = []
        if task.required_skills:
            required = task.required_skills.get("required", [])
            main_skills = required[:2] if required else ["相关技能"]
        
        main_skill_text = "、".join(main_skills) if main_skills else "相关技能"
        
        # 模板1：高分推荐（总分>=80）
        if total_score >= 80:
            if efficiency_score >= 75:
                return (
                    f"{name}在{main_skill_text}方面表现优秀（匹配度{skill_score:.0f}分），"
                    f"已完成{completed_tasks}个任务且交付效率高（历史效率{efficiency_score:.0f}分），"
                    f"当前负载{workload_percent}%，强烈推荐优先分配。"
                )
            else:
                return (
                    f"{name}技能匹配度高达{skill_score:.0f}分，在{main_skill_text}领域经验丰富，"
                    f"已完成{completed_tasks}个任务，当前负载{workload_percent}%，推荐优先考虑。"
                )
        
        # 模板2：中等推荐（60<=总分<80）
        elif total_score >= 60:
            return (
                f"{name}具备{main_skill_text}能力（技能{skill_score:.0f}分），"
                f"已完成{completed_tasks}个类似任务，历史效率{efficiency_score:.0f}分，"
                f"当前负载{workload_percent}%，适合承接此任务。"
            )
        
        # 模板3：成长型推荐（growth_score > 70）
        elif growth_score > 70:
            return (
                f"{name}在{main_skill_text}方面有一定基础（{skill_score:.0f}分），"
                f"表达了对该领域的学习意愿，当前负载{workload_percent}%，"
                f"可作为培养型分配考虑，有助于团队梯队建设。"
            )
        
        # 模板4：负载警告（负载>80%）
        elif workload_rate > 0.8:
            return (
                f"{name}技能匹配度{skill_score:.0f}分，但当前负载已达{workload_percent}%，"
                f"建议优先考虑其他成员或调整工期，避免影响交付质量。"
            )
        
        # 模板5：默认推荐
        else:
            return (
                f"{name}可以完成此任务（技能{skill_score:.0f}分），"
                f"已有{completed_tasks}次交付经验，当前负载{workload_percent}%，"
                f"综合评分{total_score:.0f}分，可作为备选方案。"
            )
    
    def assign_task_to_member(
        self,
        task_id: int,
        member_id: int,
        assigned_by: int,
        match_score: float = 0.0
    ) -> Dict[str, Any]:
        """
        正式分配任务给成员
        
        功能：
        1. 创建 TaskAssignment 记录
        2. 更新成员的 current_workload_hours
        3. 更新任务状态为 assigned
        
        Args:
            task_id: 任务ID
            member_id: 成员ID
            assigned_by: 分配人ID
            match_score: 匹配分数（可选）
            
        Returns:
            分配结果信息
        """
        # 1. 验证任务和成员存在
        task = self.db.query(Task).filter(Task.id == task_id).first()
        if not task:
            raise ValueError(f"任务不存在: {task_id}")
        
        member = self.db.query(Member).filter(Member.id == member_id).first()
        if not member:
            raise ValueError(f"成员不存在: {member_id}")
        
        # 2. 检查任务是否已分配
        existing_assignment = self.db.query(TaskAssignment).filter(
            and_(
                TaskAssignment.task_id == task_id,
                TaskAssignment.status.in_(["pending", "accepted"])
            )
        ).first()
        
        if existing_assignment:
            raise ValueError("该任务已分配给其他成员")
        
        # 3. 检查成员负载
        new_workload = member.current_workload_hours + float(task.estimated_hours or 0)
        if new_workload > member.max_workload_hours:
            logger.warning(
                f"成员 {member.name} 负载将超标：{new_workload}/{member.max_workload_hours}"
            )
        
        # 4. 创建分配记录
        assignment = TaskAssignment(
            task_id=task_id,
            member_id=member_id,
            assigned_by=assigned_by,
            match_score=match_score,
            status="pending",
            assigned_at=datetime.now()
        )
        
        self.db.add(assignment)
        
        # 5. 更新成员负载
        member.current_workload_hours = new_workload
        member.tasks_in_progress += 1
        
        # 6. 更新任务状态
        task.status = "assigned"
        
        self.db.commit()
        self.db.refresh(assignment)
        
        logger.info(
            f"任务 {task.title} 已分配给 {member.name}，"
            f"负载更新为 {member.current_workload_hours}h"
        )
        
        return {
            "assignment_id": assignment.id,
            "task_id": task_id,
            "task_title": task.title,
            "member_id": member_id,
            "member_name": member.name,
            "estimated_hours": float(task.estimated_hours or 0),
            "new_workload": round(member.current_workload_hours, 2),
            "workload_rate": round(member.current_workload_hours / member.max_workload_hours * 100, 2),
            "assigned_at": assignment.assigned_at.isoformat(),
            "status": "success",
            "message": f"任务已成功分配给 {member.name}"
        }
