"""
推荐引擎核心算法
实现主导人推荐和任务分配的智能匹配
"""
from typing import List, Dict, Any, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from loguru import logger

from app.core.config import settings
from app.models import Member, Project, PerformanceRecord, MemberSkill, Skill
from app.schemas.project import LeaderCandidate, TaskCandidate
from app.services.vector_service import vector_search_service
from app.services.glm_service import glm_service


class RecommendationEngine:
    """推荐引擎类"""
    
    def __init__(self):
        """初始化推荐引擎，加载配置权重"""
        self.weight_skill = settings.WEIGHT_SKILL_MATCH
        self.weight_history = settings.WEIGHT_HISTORY_PERFORMANCE
        self.weight_workload = settings.WEIGHT_WORKLOAD_FACTOR
        
        logger.info(
            f"推荐引擎初始化，权重配置: "
            f"技能={self.weight_skill}, 历史={self.weight_history}, 负载={self.weight_workload}"
        )
    
    async def recommend_project_leader(
        self,
        db: AsyncSession,
        project_id: int,
        top_n: int = 3
    ) -> List[LeaderCandidate]:
        """
        为项目推荐主导人
        
        算法流程：
        1. 获取项目需求信息
        2. 使用向量检索找到技能匹配的候选人（Top 10）
        3. 查询候选人的历史表现和当前负载
        4. 计算综合评分：0.6*技能匹配 + 0.3*历史表现 + 0.1*(1-负载率)
        5. 生成推荐理由（调用 LLM）
        6. 返回排序后的 Top N 候选人
        
        Args:
            db: 数据库会话
            project_id: 项目ID
            top_n: 返回候选人数量
            
        Returns:
            推荐候选人列表
        """
        # 1. 获取项目信息
        project = await db.get(Project, project_id)
        if not project:
            raise ValueError(f"项目 {project_id} 不存在")
        
        logger.info(f"开始为项目 '{project.name}' 推荐主导人")
        
        # 2. 向量检索：获取技能匹配的候选人（扩大范围到 Top 15）
        candidates = await vector_search_service.search_similar_members(
            db=db,
            requirement_text=project.requirement_text,
            top_k=15,
            status_filter="active"
        )
        
        if not candidates:
            logger.warning("未找到任何候选人")
            return []
        
        # 3. 计算每个候选人的综合评分
        scored_candidates = []
        
        for candidate in candidates:
            member_id = candidate["id"]
            
            # 3.1 技能匹配分数（来自向量相似度，范围 0-1）
            skill_match_score = candidate["similarity_score"] * 100  # 转换为 0-100
            
            # 3.2 历史表现分数（查询历史项目平均分）
            history_score = await self._get_member_history_score(db, member_id)
            
            # 3.3 负载因子分数（当前负载越低，分数越高）
            workload_score = await self._calculate_workload_score(
                candidate["current_workload_hours"],
                candidate["max_workload_hours"]
            )
            
            # 3.4 计算加权总分
            total_score = (
                self.weight_skill * skill_match_score +
                self.weight_history * history_score +
                self.weight_workload * workload_score
            )
            
            # 3.5 查询成员的技能详情（用于生成推荐理由）
            member_skills = await self._get_member_skills(db, member_id)
            
            # 3.6 生成推荐理由（调用 LLM）
            recommendation_reason = await glm_service.generate_recommendation_reason(
                member_name=candidate["name"],
                member_skills=member_skills,
                project_name=project.name,
                required_skills=await self._extract_required_skills(project),
                match_score=skill_match_score,
                history_score=history_score,
                workload=candidate["current_workload_hours"] / candidate["max_workload_hours"] * 100
            )
            
            # 3.7 构建候选人对象
            scored_candidates.append(
                LeaderCandidate(
                    member_id=member_id,
                    member_name=candidate["name"],
                    total_score=round(total_score, 2),
                    skill_match_score=round(skill_match_score, 2),
                    history_score=round(history_score, 2),
                    workload_score=round(workload_score, 2),
                    recommendation_reason=recommendation_reason,
                    skills_matched=member_skills,
                    current_workload=round(
                        candidate["current_workload_hours"] / candidate["max_workload_hours"] * 100,
                        2
                    )
                )
            )
        
        # 4. 按总分排序并返回 Top N
        scored_candidates.sort(key=lambda x: x.total_score, reverse=True)
        top_candidates = scored_candidates[:top_n]
        
        logger.info(
            f"推荐完成，返回 {len(top_candidates)} 名候选人，"
            f"最高分: {top_candidates[0].total_score if top_candidates else 0:.2f}"
        )
        
        return top_candidates
    
    async def recommend_task_assignee(
        self,
        db: AsyncSession,
        task_id: int,
        top_n: int = 3
    ) -> List[TaskCandidate]:
        """
        为任务推荐执行者
        
        算法与主导人推荐类似，但更侧重单一任务的技能匹配
        
        Args:
            db: 数据库会话
            task_id: 任务ID
            top_n: 返回候选人数量
            
        Returns:
            推荐候选人列表
        """
        # 实现逻辑类似 recommend_project_leader
        # 这里提供简化版本，后续可扩展
        
        from app.models import Task
        
        task = await db.get(Task, task_id)
        if not task:
            raise ValueError(f"任务 {task_id} 不存在")
        
        logger.info(f"开始为任务 '{task.title}' 推荐执行者")
        
        # 使用任务描述进行向量检索
        task_text = f"{task.title} {task.description or ''}"
        candidates = await vector_search_service.search_similar_members(
            db=db,
            requirement_text=task_text,
            top_k=10,
            status_filter="active"
        )
        
        scored_candidates = []
        
        for candidate in candidates:
            member_id = candidate["id"]
            
            # 计算评分（任务分配更重视技能匹配和负载）
            skill_match = candidate["similarity_score"] * 100
            history_score = await self._get_member_history_score(db, member_id)
            workload_score = await self._calculate_workload_score(
                candidate["current_workload_hours"],
                candidate["max_workload_hours"]
            )
            
            # 调整权重：任务分配更重视技能和负载
            total_score = (
                0.7 * skill_match +     # 技能权重提高到 70%
                0.1 * history_score +   # 历史降低到 10%
                0.2 * workload_score    # 负载提高到 20%
            )
            
            member_skills = await self._get_member_skills(db, member_id)
            
            scored_candidates.append(
                TaskCandidate(
                    member_id=member_id,
                    member_name=candidate["name"],
                    match_score=round(total_score, 2),
                    skill_match_details=[
                        {"skill": skill, "proficiency": "未知"} for skill in member_skills[:3]
                    ],
                    current_workload=round(
                        candidate["current_workload_hours"] / candidate["max_workload_hours"] * 100,
                        2
                    ),
                    recommendation_reason=f"{candidate['name']}的技能匹配度{skill_match:.1f}%，当前负载{candidate['current_workload_hours']:.1f}小时"
                )
            )
        
        scored_candidates.sort(key=lambda x: x.match_score, reverse=True)
        return scored_candidates[:top_n]
    
    # =====================================================
    # 辅助方法
    # =====================================================
    
    async def _get_member_history_score(self, db: AsyncSession, member_id: int) -> float:
        """
        获取成员的历史表现平均分
        
        Args:
            db: 数据库会话
            member_id: 成员ID
            
        Returns:
            历史平均分（0-100），无记录时返回 60（中等水平）
        """
        result = await db.execute(
            select(func.avg(PerformanceRecord.overall_score))
            .where(PerformanceRecord.member_id == member_id)
        )
        
        avg_score = result.scalar()
        
        if avg_score is None:
            logger.debug(f"成员 {member_id} 无历史记录，使用默认分数 60")
            return 60.0  # 无历史记录时给予中等分数
        
        return float(avg_score)
    
    async def _calculate_workload_score(
        self,
        current_hours: float,
        max_hours: float
    ) -> float:
        """
        计算负载因子分数
        
        负载率越低，分数越高
        公式：score = (1 - current/max) * 100
        
        Args:
            current_hours: 当前工作小时
            max_hours: 最大工作小时
            
        Returns:
            负载分数（0-100）
        """
        if max_hours <= 0:
            return 50.0  # 异常情况返回中等分数
        
        workload_rate = current_hours / max_hours
        score = (1 - min(workload_rate, 1.0)) * 100  # 确保不超过 100%
        
        return score
    
    async def _get_member_skills(self, db: AsyncSession, member_id: int) -> List[str]:
        """
        获取成员的技能列表（名称）
        
        Args:
            db: 数据库会话
            member_id: 成员ID
            
        Returns:
            技能名称列表
        """
        result = await db.execute(
            select(Skill.name)
            .join(MemberSkill, MemberSkill.skill_id == Skill.id)
            .where(MemberSkill.member_id == member_id)
            .order_by(MemberSkill.proficiency_score.desc())
        )
        
        skills = [row[0] for row in result.fetchall()]
        return skills
    
    async def _extract_required_skills(self, project: Project) -> List[str]:
        """
        从项目需求中提取所需技能
        
        Args:
            project: 项目对象
            
        Returns:
            技能列表
        """
        if project.parsed_requirements and "required_skills" in project.parsed_requirements:
            skills_data = project.parsed_requirements["required_skills"]
            return [item["skill"] for item in skills_data if "skill" in item]
        
        # 如果没有解析结果，使用 LLM 提取
        skills = await glm_service.extract_skills_from_text(project.requirement_text)
        return skills


# 全局推荐引擎实例
recommendation_engine = RecommendationEngine()
