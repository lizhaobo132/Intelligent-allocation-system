"""
项目主导人推荐服务
使用增强的算法推荐项目主导人，区分必备技能和可选技能
"""
import logging
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func, and_

from app.models.member import Member, PerformanceRecord
from app.models.project import Project
from app.services.chroma_service import ChromaService
from app.services.glm_service import GLMService

logger = logging.getLogger(__name__)


class LeaderRecommendationService:
    """项目主导人推荐服务"""
    
    # 推荐权重配置（针对项目主导人）
    WEIGHT_SKILL_MATCH = 0.50  # 技能匹配 50%
    WEIGHT_WORKLOAD = 0.20     # 当前负载 20%
    WEIGHT_LEADERSHIP_EXP = 0.30  # 主导经验 30%
    
    # 必备技能和可选技能的权重比例
    REQUIRED_SKILL_WEIGHT = 0.70  # 必备技能占技能分的 70%
    OPTIONAL_SKILL_WEIGHT = 0.30  # 可选技能占技能分的 30%
    
    def __init__(self, db: Session):
        self.db = db
        self.chroma_service = ChromaService()
        self.glm_service = GLMService()
    
    async def recommend_project_leader(
        self,
        project_id: int,
        top_n: int = 5
    ) -> List[Dict[str, Any]]:
        """
        为项目推荐主导人
        
        算法流程：
        1. 获取项目的核心技能要求（区分必备/可选）
        2. 使用 ChromaDB 检索技能匹配的候选人
        3. 计算技能匹配分数（必备技能 70% + 可选技能 30%）
        4. 计算负载分数（当前负载越低越好）
        5. 计算主导经验分数（查询历史主导项目记录）
        6. 综合评分：技能50% + 负载20% + 经验30%
        7. 调用 GLM-4 生成推荐理由
        
        Args:
            project_id: 项目ID
            top_n: 返回候选人数量（默认5个）
            
        Returns:
            推荐候选人列表，每个包含：
            {
                "member_id": int,
                "member_name": str,
                "total_score": float,
                "skill_score": float,
                "workload_score": float,
                "leadership_score": float,
                "recommendation_reason": str,
                "skill_match_details": {...}
            }
        """
        # 1. 获取项目信息
        project = self.db.query(Project).filter(Project.id == project_id).first()
        if not project:
            raise ValueError(f"项目不存在: {project_id}")
        
        if not project.core_skills:
            raise ValueError(f"项目 {project_id} 没有定义核心技能要求")
        
        logger.info(f"开始为项目 '{project.name}' 推荐主导人")
        
        required_skills = project.core_skills.get("required", [])
        optional_skills = project.core_skills.get("optional", [])
        
        # 2. 使用 ChromaDB 向量检索候选人（基于技能画像）
        search_text = f"{project.name} {project.description} 必备技能：{','.join(required_skills)} 可选技能：{','.join(optional_skills)}"
        search_results = await self.chroma_service.search_similar_members(
            requirement_text=search_text,
            top_k=15  # 扩大候选范围
        )
        
        if not search_results:
            logger.warning("未找到任何候选人")
            return []
        
        # 3. 计算每个候选人的综合评分
        candidates = []
        
        for result in search_results:
            member_id = result["member_id"]
            member = self.db.query(Member).filter(Member.id == member_id).first()
            
            if not member or member.status != "active":
                continue
            
            # 3.1 计算技能匹配分数（区分必备/可选）
            skill_match_score = self._calculate_skill_match_score(
                member=member,
                required_skills=required_skills,
                optional_skills=optional_skills,
                base_similarity=result["similarity"]
            )
            
            # 3.2 计算负载分数
            workload_score = self._calculate_workload_score(member)
            
            # 3.3 计算主导经验分数
            leadership_score = self._calculate_leadership_experience_score(member)
            
            # 3.4 计算综合评分
            total_score = (
                self.WEIGHT_SKILL_MATCH * skill_match_score +
                self.WEIGHT_WORKLOAD * workload_score +
                self.WEIGHT_LEADERSHIP_EXP * leadership_score
            )
            
            # 3.5 生成推荐理由
            recommendation_reason = await self._generate_recommendation_reason(
                member=member,
                project=project,
                skill_score=skill_match_score,
                workload_score=workload_score,
                leadership_score=leadership_score,
                required_skills=required_skills,
                optional_skills=optional_skills
            )
            
            # 3.6 构建候选人信息
            candidates.append({
                "member_id": member.id,
                "member_name": member.name,
                "total_score": round(total_score, 2),
                "skill_score": round(skill_match_score, 2),
                "workload_score": round(workload_score, 2),
                "leadership_score": round(leadership_score, 2),
                "current_workload": member.current_workload_hours,
                "led_projects_count": self._get_led_projects_count(member),
                "recommendation_reason": recommendation_reason,
                "skill_match_details": {
                    "required_skills": required_skills,
                    "optional_skills": optional_skills,
                    "member_skills": self._get_member_game_skills_dict(member)
                }
            })
        
        # 4. 按总分排序并返回 Top N
        candidates.sort(key=lambda x: x["total_score"], reverse=True)
        top_candidates = candidates[:top_n]
        
        logger.info(
            f"推荐完成，返回 {len(top_candidates)} 名候选人，"
            f"最高分: {top_candidates[0]['total_score'] if top_candidates else 0:.2f}"
        )
        
        return top_candidates
    
    def _calculate_skill_match_score(
        self,
        member: Member,
        required_skills: List[str],
        optional_skills: List[str],
        base_similarity: float
    ) -> float:
        """
        计算技能匹配分数（区分必备和可选技能）
        
        算法：
        必备技能分数 = 必备技能匹配度平均值 * 70%
        可选技能分数 = 可选技能匹配度平均值 * 30%
        
        Args:
            member: 成员对象
            required_skills: 必备技能列表（中文名称）
            optional_skills: 可选技能列表
            base_similarity: ChromaDB返回的基础相似度（0-1）
            
        Returns:
            技能匹配分数（0-100）
        """
        # 技能名称映射（中文 -> 字段名）
        skill_mapping = {
            "综合经验": "comprehensive_experience",
            "模型制作": "model_making",
            "氛围控制": "atmosphere_control",
            "引擎基础": "engine_foundation",
            "业务功能": "business_function",
            "AI能力": "ai_capability"
        }
        
        # 计算必备技能匹配度
        required_scores = []
        for skill_name in required_skills:
            if skill_name not in skill_mapping:
                logger.warning(f"未知技能名称: {skill_name}")
                continue
            field_name = skill_mapping[skill_name]
            score = getattr(member, field_name, 50)  # 默认50分
            required_scores.append(score)
        
        # 计算可选技能匹配度
        optional_scores = []
        for skill_name in optional_skills:
            if skill_name not in skill_mapping:
                continue
            field_name = skill_mapping[skill_name]
            score = getattr(member, field_name, 50)
            optional_scores.append(score)
        
        # 计算加权平均
        required_avg = sum(required_scores) / len(required_scores) if required_scores else 50
        optional_avg = sum(optional_scores) / len(optional_scores) if optional_scores else 50
        
        # 综合技能分数
        skill_score = (
            self.REQUIRED_SKILL_WEIGHT * required_avg +
            self.OPTIONAL_SKILL_WEIGHT * optional_avg
        )
        
        # 结合 ChromaDB 的语义相似度（占20%权重）
        final_score = 0.8 * skill_score + 0.2 * (base_similarity * 100)
        
        return min(final_score, 100)  # 确保不超过100
    
    def _calculate_workload_score(self, member: Member) -> float:
        """
        计算负载分数（负载越低分数越高）
        
        公式：score = (1 - current_hours / max_hours) * 100
        
        Args:
            member: 成员对象
            
        Returns:
            负载分数（0-100）
        """
        if member.max_workload_hours <= 0:
            return 50.0
        
        workload_rate = member.current_workload_hours / member.max_workload_hours
        workload_rate = min(workload_rate, 1.0)  # 限制在100%以内
        
        score = (1 - workload_rate) * 100
        return score
    
    def _calculate_leadership_experience_score(self, member: Member) -> float:
        """
        计算主导经验分数（基于历史主导项目的数量和评分）
        
        算法：
        1. 查询该成员作为主导人的历史项目数量
        2. 查询这些项目的平均评分
        3. 综合评分 = 项目数量因子 * 50% + 平均评分 * 50%
        
        Args:
            member: 成员对象
            
        Returns:
            主导经验分数（0-100）
        """
        # 查询作为主导人的项目数量
        led_projects_count = self.db.query(func.count(PerformanceRecord.id)).filter(
            and_(
                PerformanceRecord.member_id == member.id,
                PerformanceRecord.is_leader == True
            )
        ).scalar() or 0
        
        # 查询主导项目的平均评分
        avg_leader_score = self.db.query(func.avg(PerformanceRecord.overall_score)).filter(
            and_(
                PerformanceRecord.member_id == member.id,
                PerformanceRecord.is_leader == True
            )
        ).scalar() or 60.0
        
        # 项目数量因子（使用对数增长，避免过度奖励）
        # 公式：min(ln(count + 1) * 20, 100)
        import math
        count_factor = min(math.log(led_projects_count + 1) * 20, 100)
        
        # 综合评分
        leadership_score = 0.5 * count_factor + 0.5 * float(avg_leader_score)
        
        return min(leadership_score, 100)
    
    def _get_led_projects_count(self, member: Member) -> int:
        """获取成员主导过的项目数量"""
        return self.db.query(func.count(PerformanceRecord.id)).filter(
            and_(
                PerformanceRecord.member_id == member.id,
                PerformanceRecord.is_leader == True
            )
        ).scalar() or 0
    
    def _get_member_game_skills_dict(self, member: Member) -> Dict[str, int]:
        """获取成员的游戏开发技能字典"""
        return {
            "综合经验": member.comprehensive_experience,
            "模型制作": member.model_making,
            "氛围控制": member.atmosphere_control,
            "引擎基础": member.engine_foundation,
            "业务功能": member.business_function,
            "AI能力": member.ai_capability
        }
    
    async def _generate_recommendation_reason(
        self,
        member: Member,
        project: Project,
        skill_score: float,
        workload_score: float,
        leadership_score: float,
        required_skills: List[str],
        optional_skills: List[str]
    ) -> str:
        """
        使用 GLM-4 生成推荐理由
        
        Args:
            member: 成员对象
            project: 项目对象
            skill_score: 技能匹配分数
            workload_score: 负载分数
            leadership_score: 主导经验分数
            required_skills: 必备技能列表
            optional_skills: 可选技能列表
            
        Returns:
            推荐理由文本（100字左右）
        """
        member_skills = self._get_member_game_skills_dict(member)
        led_count = self._get_led_projects_count(member)
        workload_rate = member.current_workload_hours / member.max_workload_hours * 100
        
        prompt = f"""
请为以下项目主导人推荐生成一段简洁的推荐理由（100字内）：

【项目信息】
项目名称：{project.name}
项目描述：{project.description}
必备技能：{', '.join(required_skills)}
可选技能：{', '.join(optional_skills)}

【候选人信息】
姓名：{member.name}
技能评分：综合经验{member_skills['综合经验']}分、模型制作{member_skills['模型制作']}分、氛围控制{member_skills['氛围控制']}分、引擎基础{member_skills['引擎基础']}分、业务功能{member_skills['业务功能']}分、AI能力{member_skills['AI能力']}分
当前负载：{member.current_workload_hours:.1f}/{member.max_workload_hours:.1f}小时（{workload_rate:.1f}%）
主导项目经历：{led_count}个项目
历史任务完成：{member.tasks_completed}个

【评分结果】
技能匹配：{skill_score:.1f}/100
负载情况：{workload_score:.1f}/100
主导经验：{leadership_score:.1f}/100

请生成推荐理由，突出候选人的优势和适配度：
"""
        
        try:
            messages = [{"role": "user", "content": prompt}]
            reason = await self.glm_service.chat_completion(
                messages=messages,
                temperature=0.7,
                max_tokens=200
            )
            return reason.strip()
        except Exception as e:
            logger.error(f"生成推荐理由失败: {str(e)}")
            # 返回默认推荐理由
            return (
                f"{member.name}在必备技能方面表现优秀（{skill_score:.1f}分），"
                f"当前负载较低（{workload_rate:.1f}%），"
                f"曾主导{led_count}个项目，具有丰富的项目管理经验。"
            )
    
    def update_leader_assignment(
        self,
        project_id: int,
        leader_id: int,
        recommendation_score: float
    ) -> bool:
        """
        更新项目的主导人分配
        
        Args:
            project_id: 项目ID
            leader_id: 主导人ID
            recommendation_score: 推荐分数
            
        Returns:
            是否更新成功
        """
        try:
            project = self.db.query(Project).filter(Project.id == project_id).first()
            if not project:
                raise ValueError(f"项目不存在: {project_id}")
            
            project.leader_id = leader_id
            self.db.commit()
            
            logger.info(f"项目 {project_id} 的主导人已更新为成员 {leader_id}")
            return True
        
        except Exception as e:
            logger.error(f"更新主导人失败: {str(e)}")
            self.db.rollback()
            return False
