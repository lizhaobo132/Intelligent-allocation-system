"""
技能画像自动更新服务
当任务完成时，自动更新成员的技能评分、统计数据和向量
"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Dict, Any, List, Optional
from decimal import Decimal
from loguru import logger

from app.models import Member, Task, TaskAssignment, MemberSkill, Skill
from app.services.chroma_service import chroma_service


class ProfileUpdateService:
    """技能画像更新服务类"""
    
    async def update_member_profile_on_task_completion(
        self,
        db: AsyncSession,
        member_id: int,
        task_id: int,
        quality_score: int,
        estimated_hours: float,
        actual_hours: float,
        task_skills: List[str] = None
    ) -> Dict[str, Any]:
        """
        任务完成后更新成员技能画像
        
        Args:
            db: 数据库会话
            member_id: 成员ID
            task_id: 任务ID
            quality_score: 交付质量评分（0-100）
            estimated_hours: 预估工时
            actual_hours: 实际工时
            task_skills: 任务涉及的技能列表（用于更新相关硬技能）
            
        Returns:
            更新结果
        """
        try:
            # 1. 获取成员信息
            member = await db.get(Member, member_id)
            if not member:
                raise ValueError(f"成员 {member_id} 不存在")
            
            logger.info(f"开始更新成员 {member.name} 的技能画像（任务 {task_id}）")
            
            # 2. 更新任务统计指标
            await self._update_task_statistics(
                member, quality_score, estimated_hours, actual_hours
            )
            
            # 3. 更新游戏开发技能评分
            await self._update_game_skills(
                member, quality_score, actual_hours, estimated_hours
            )
            
            # 4. 更新相关硬技能熟练度
            if task_skills:
                await self._update_hard_skills(
                    db, member_id, task_skills, quality_score
                )
            
            # 5. 调整当前负载
            await self._update_workload(member, actual_hours)
            
            # 6. 保存数据库更改
            await db.commit()
            await db.refresh(member)
            
            # 7. 重新生成并更新 ChromaDB 向量
            await self._update_chroma_vector(db, member)
            
            logger.info(f"成员 {member.name} 的技能画像更新完成")
            
            return {
                "success": True,
                "member_id": member_id,
                "updated_fields": {
                    "task_statistics": True,
                    "game_skills": True,
                    "hard_skills": bool(task_skills),
                    "workload": True,
                    "vector": True
                }
            }
            
        except Exception as e:
            await db.rollback()
            logger.error(f"更新成员技能画像失败: {str(e)}")
            raise
    
    async def _update_task_statistics(
        self,
        member: Member,
        quality_score: int,
        estimated_hours: float,
        actual_hours: float
    ):
        """
        更新任务统计指标
        """
        # 计算新的平均质量分
        old_total_tasks = member.total_tasks_completed or 0
        old_avg_quality = float(member.average_quality_score or 0)
        
        new_total_tasks = old_total_tasks + 1
        new_avg_quality = (old_avg_quality * old_total_tasks + quality_score) / new_total_tasks
        
        # 计算新的平均完成时间比率
        time_ratio = actual_hours / estimated_hours if estimated_hours > 0 else 1.0
        old_avg_time_ratio = float(member.average_completion_time_ratio or 1.0)
        new_avg_time_ratio = (old_avg_time_ratio * old_total_tasks + time_ratio) / new_total_tasks
        
        # 更新成员对象
        member.total_tasks_completed = new_total_tasks
        member.average_quality_score = Decimal(str(round(new_avg_quality, 2)))
        member.average_completion_time_ratio = Decimal(str(round(new_avg_time_ratio, 2)))
        
        logger.debug(
            f"任务统计更新：完成数 {new_total_tasks}，"
            f"平均质量 {new_avg_quality:.2f}，"
            f"平均时间比率 {new_avg_time_ratio:.2f}"
        )
    
    async def _update_game_skills(
        self,
        member: Member,
        quality_score: int,
        actual_hours: float,
        estimated_hours: float
    ):
        """
        根据任务表现更新游戏开发技能评分
        
        更新规则：
        1. 质量分高（>=90）→ 提升综合经验、AI能力
        2. 提前完成（<0.9倍预估）→ 提升引擎基础、业务功能
        3. 超时严重（>1.3倍预估）→ 降低相关技能
        4. 所有调整限制在 0-100 范围
        """
        time_ratio = actual_hours / estimated_hours if estimated_hours > 0 else 1.0
        
        # 初始化默认值
        if member.comprehensive_experience is None:
            member.comprehensive_experience = 50
        if member.ai_capability is None:
            member.ai_capability = 50
        if member.engine_foundation is None:
            member.engine_foundation = 50
        if member.business_function is None:
            member.business_function = 50
        
        adjustments = []
        
        # 规则1: 高质量完成 → 提升综合经验和AI能力
        if quality_score >= 90:
            member.comprehensive_experience = min(100, member.comprehensive_experience + 2)
            member.ai_capability = min(100, member.ai_capability + 1)
            adjustments.append("高质量完成：综合经验+2，AI能力+1")
        
        # 规则2: 提前完成 → 提升引擎基础和业务功能
        if time_ratio < 0.9:
            member.engine_foundation = min(100, member.engine_foundation + 2)
            member.business_function = min(100, member.business_function + 1)
            adjustments.append("提前完成：引擎基础+2，业务功能+1")
        
        # 规则3: 按时且质量好 → 小幅提升多个维度
        if 0.9 <= time_ratio <= 1.1 and quality_score >= 80:
            member.comprehensive_experience = min(100, member.comprehensive_experience + 1)
            member.model_making = min(100, (member.model_making or 50) + 1)
            member.atmosphere_control = min(100, (member.atmosphere_control or 50) + 1)
            adjustments.append("按时高质：多维度+1")
        
        # 规则4: 超时严重 → 降低相关技能
        if time_ratio > 1.3:
            member.engine_foundation = max(0, member.engine_foundation - 1)
            member.business_function = max(0, member.business_function - 1)
            adjustments.append("超时：引擎基础-1，业务功能-1")
        
        # 规则5: 质量差 → 降低综合经验
        if quality_score < 60:
            member.comprehensive_experience = max(0, member.comprehensive_experience - 1)
            adjustments.append("质量差：综合经验-1")
        
        if adjustments:
            logger.debug(f"游戏技能调整：{'; '.join(adjustments)}")
    
    async def _update_hard_skills(
        self,
        db: AsyncSession,
        member_id: int,
        task_skills: List[str],
        quality_score: int
    ):
        """
        更新任务相关的硬技能熟练度
        
        Args:
            db: 数据库会话
            member_id: 成员ID
            task_skills: 任务涉及的技能名称列表
            quality_score: 质量评分
        """
        # 查询技能ID
        result = await db.execute(
            select(Skill).where(Skill.name.in_(task_skills))
        )
        skills = result.scalars().all()
        
        for skill in skills:
            # 查询成员-技能关联
            result = await db.execute(
                select(MemberSkill).where(
                    MemberSkill.member_id == member_id,
                    MemberSkill.skill_id == skill.id
                )
            )
            member_skill = result.scalar_one_or_none()
            
            if member_skill:
                # 根据质量分调整熟练度
                if quality_score >= 90:
                    adjustment = 2
                elif quality_score >= 80:
                    adjustment = 1
                elif quality_score < 60:
                    adjustment = -1
                else:
                    adjustment = 0
                
                # 应用调整
                new_score = max(0, min(100, member_skill.proficiency_score + adjustment))
                if new_score != member_skill.proficiency_score:
                    member_skill.proficiency_score = new_score
                    logger.debug(
                        f"硬技能调整：{skill.name} "
                        f"{member_skill.proficiency_score} → {new_score}"
                    )
    
    async def _update_workload(self, member: Member, actual_hours: float):
        """
        调整成员当前负载
        """
        # 减少工作时长
        current_hours = float(member.current_workload_hours or 0)
        new_hours = max(0, current_hours - actual_hours)
        member.current_workload_hours = Decimal(str(round(new_hours, 2)))
        
        # 减少任务数量
        current_tasks = member.current_task_count or 0
        member.current_task_count = max(0, current_tasks - 1)
        
        logger.debug(
            f"负载调整：{current_hours:.1f}h → {new_hours:.1f}h，"
            f"任务数 {current_tasks} → {member.current_task_count}"
        )
    
    async def _update_chroma_vector(self, db: AsyncSession, member: Member):
        """
        重新生成并更新 ChromaDB 中的技能向量
        """
        # 1. 查询成员的硬技能
        result = await db.execute(
            select(MemberSkill, Skill)
            .join(Skill, MemberSkill.skill_id == Skill.id)
            .where(MemberSkill.member_id == member.id)
        )
        
        skills_data = []
        for member_skill, skill in result.all():
            level = self._score_to_level(member_skill.proficiency_score)
            skills_data.append({
                "skill": skill.name,
                "proficiency": member_skill.proficiency_score,
                "level": level
            })
        
        # 2. 组装游戏开发技能
        game_skills = {
            "comprehensive_experience": member.comprehensive_experience,
            "model_making": member.model_making,
            "atmosphere_control": member.atmosphere_control,
            "engine_foundation": member.engine_foundation,
            "business_function": member.business_function,
            "ai_capability": member.ai_capability
        }
        
        # 3. 任务统计
        task_stats = None
        if member.total_tasks_completed and member.total_tasks_completed > 0:
            task_stats = {
                "completed": member.total_tasks_completed,
                "avg_quality": float(member.average_quality_score or 0),
                "avg_time_ratio": float(member.average_completion_time_ratio or 1.0)
            }
        
        # 4. 负载信息
        workload = {
            "current": float(member.current_workload_hours or 0),
            "max": float(member.max_workload_hours or 40),
            "ratio": float(member.current_workload_hours or 0) / float(member.max_workload_hours or 40),
            "task_count": member.current_task_count or 0
        }
        
        # 5. 构建技能画像文本
        profile_text = chroma_service.build_member_profile_text(
            name=member.name,
            skills=skills_data,
            game_skills=game_skills,
            personality_type=member.personality_type,
            team_role=member.team_role,
            task_stats=task_stats,
            workload=workload
        )
        
        # 6. 更新向量到 ChromaDB
        vector_id = await chroma_service.upsert_member_vector(
            member_id=member.id,
            profile_text=profile_text,
            metadata={
                "name": member.name,
                "department": member.department,
                "position": member.position
            }
        )
        
        # 7. 保存向量ID到数据库
        member.chroma_vector_id = vector_id
        
        logger.info(f"成员 {member.name} 的 ChromaDB 向量已更新")
    
    def _score_to_level(self, score: int) -> str:
        """将评分转换为等级"""
        if score >= 80:
            return "高级"
        elif score >= 60:
            return "中级"
        else:
            return "初级"


# 全局服务实例
profile_update_service = ProfileUpdateService()
