"""
成员管理相关 API 路由
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List
from loguru import logger

from app.core.database import get_db
from app.models import Member, Skill, MemberSkill
from app.schemas.member import (
    MemberCreate,
    MemberUpdate,
    MemberResponse,
    MemberDetailResponse,
    SkillCreate,
    SkillResponse,
    MemberSkillCreate,
    TaskCompletionUpdate,
    MemberProfileUpdate,
)
from app.services.vector_service import vector_search_service
from app.services.chroma_service import chroma_service
from app.services.profile_update_service import profile_update_service

router = APIRouter(prefix="/members", tags=["成员管理"])


# =====================================================
# 成员 CRUD 接口
# =====================================================

@router.post("/", response_model=MemberResponse, status_code=status.HTTP_201_CREATED)
async def create_member(
    member_data: MemberCreate,
    db: AsyncSession = Depends(get_db)
):
    """
    创建新成员
    
    自动生成技能向量（基于技能列表）
    """
    try:
        # 1. 检查邮箱是否已存在
        result = await db.execute(
            select(Member).where(Member.email == member_data.email)
        )
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="邮箱已存在"
            )
        
        # 2. 创建成员对象
        new_member = Member(
            name=member_data.name,
            email=member_data.email,
            department=member_data.department,
            position=member_data.position,
            status=member_data.status,
            max_workload_hours=member_data.max_workload_hours
        )
        
        db.add(new_member)
        await db.flush()  # 获取成员 ID
        
        # 3. 添加技能关联
        if member_data.skills:
            for skill_data in member_data.skills:
                member_skill = MemberSkill(
                    member_id=new_member.id,
                    skill_id=skill_data.skill_id,
                    proficiency_score=skill_data.proficiency_score,
                    last_used_date=skill_data.last_used_date,
                    certification=skill_data.certification
                )
                db.add(member_skill)
        
        await db.commit()
        
        # 4. 异步更新技能向量（基于技能列表）
        if member_data.skills:
            skills_text = await _build_skills_text(db, new_member.id)
            await vector_search_service.update_member_embedding(
                db, new_member.id, skills_text
            )
        
        logger.info(f"成员创建成功: {new_member.name} (ID: {new_member.id})")
        await db.refresh(new_member)
        
        return MemberResponse.model_validate(new_member)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"创建成员失败: {str(e)}")
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"创建成员失败: {str(e)}"
        )


@router.get("/", response_model=List[MemberResponse])
async def list_members(
    skip: int = 0,
    limit: int = 20,
    status_filter: str = None,
    department: str = None,
    db: AsyncSession = Depends(get_db)
):
    """
    获取成员列表（支持分页和筛选）
    """
    query = select(Member)
    
    # 应用筛选条件
    if status_filter:
        query = query.where(Member.status == status_filter)
    if department:
        query = query.where(Member.department == department)
    
    # 分页
    query = query.offset(skip).limit(limit)
    
    result = await db.execute(query)
    members = result.scalars().all()
    
    return [MemberResponse.model_validate(m) for m in members]


@router.get("/{member_id}", response_model=MemberDetailResponse)
async def get_member_detail(
    member_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    获取成员详细信息（包含技能列表和历史表现）
    """
    member = await db.get(Member, member_id)
    
    if not member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="成员不存在"
        )
    
    # 查询技能列表
    result = await db.execute(
        select(MemberSkill, Skill)
        .join(Skill, MemberSkill.skill_id == Skill.id)
        .where(MemberSkill.member_id == member_id)
    )
    
    skills_data = []
    for member_skill, skill in result.all():
        skills_data.append({
            "id": member_skill.id,
            "skill_id": member_skill.skill_id,
            "skill_name": skill.name,
            "proficiency_score": member_skill.proficiency_score,
            "last_used_date": member_skill.last_used_date,
            "certification": member_skill.certification,
            "created_at": member_skill.created_at
        })
    
    # 查询历史平均表现
    from sqlalchemy import func
    from app.models import PerformanceRecord
    
    perf_result = await db.execute(
        select(func.avg(PerformanceRecord.overall_score))
        .where(PerformanceRecord.member_id == member_id)
    )
    avg_performance = perf_result.scalar()
    
    # 构建响应
    response_data = {
        **member.__dict__,
        "skills": skills_data,
        "average_performance_score": float(avg_performance) if avg_performance else None
    }
    
    return response_data


@router.patch("/{member_id}", response_model=MemberResponse)
async def update_member(
    member_id: int,
    member_data: MemberUpdate,
    db: AsyncSession = Depends(get_db)
):
    """
    更新成员信息
    """
    member = await db.get(Member, member_id)
    
    if not member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="成员不存在"
        )
    
    # 如果更新邮箱，检查唯一性
    if member_data.email and member_data.email != member.email:
        result = await db.execute(
            select(Member).where(Member.email == member_data.email)
        )
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="邮箱已被其他成员使用"
            )
    
    # 更新字段
    update_data = member_data.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(member, field, value)
    
    await db.commit()
    await db.refresh(member)
    
    logger.info(f"成员更新成功: {member.name} (ID: {member_id})")
    return MemberResponse.model_validate(member)


@router.delete("/{member_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_member(
    member_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    删除成员（软删除：将状态设为 inactive）
    """
    member = await db.get(Member, member_id)
    
    if not member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="成员不存在"
        )
    
    member.status = "inactive"
    await db.commit()
    
    logger.info(f"成员已删除: {member.name} (ID: {member_id})")
    return None


# =====================================================
# 技能管理接口
# =====================================================

@router.post("/skills", response_model=SkillResponse, status_code=status.HTTP_201_CREATED)
async def create_skill(
    skill_data: SkillCreate,
    db: AsyncSession = Depends(get_db)
):
    """
    创建新技能标签
    """
    # 检查技能是否已存在
    result = await db.execute(
        select(Skill).where(Skill.name == skill_data.name)
    )
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="技能已存在"
        )
    
    new_skill = Skill(
        name=skill_data.name,
        category=skill_data.category,
        description=skill_data.description
    )
    
    db.add(new_skill)
    await db.commit()
    await db.refresh(new_skill)
    
    # 生成技能向量
    await vector_search_service.update_skill_embedding(
        db, new_skill.id, new_skill.name, new_skill.description or ""
    )
    
    logger.info(f"技能创建成功: {new_skill.name} (ID: {new_skill.id})")
    return SkillResponse.model_validate(new_skill)


@router.get("/skills", response_model=List[SkillResponse])
async def list_skills(
    category: str = None,
    db: AsyncSession = Depends(get_db)
):
    """
    获取技能列表
    """
    query = select(Skill)
    
    if category:
        query = query.where(Skill.category == category)
    
    result = await db.execute(query)
    skills = result.scalars().all()
    
    return [SkillResponse.model_validate(s) for s in skills]


# =====================================================
# 成员技能关联接口
# =====================================================

@router.post("/{member_id}/skills", status_code=status.HTTP_201_CREATED)
async def add_member_skill(
    member_id: int,
    skill_data: MemberSkillCreate,
    db: AsyncSession = Depends(get_db)
):
    """
    为成员添加技能
    """
    # 检查成员是否存在
    member = await db.get(Member, member_id)
    if not member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="成员不存在"
        )
    
    # 检查技能是否存在
    skill = await db.get(Skill, skill_data.skill_id)
    if not skill:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="技能不存在"
        )
    
    # 创建关联
    member_skill = MemberSkill(
        member_id=member_id,
        skill_id=skill_data.skill_id,
        proficiency_score=skill_data.proficiency_score,
        last_used_date=skill_data.last_used_date,
        certification=skill_data.certification
    )
    
    db.add(member_skill)
    await db.commit()
    
    # 更新成员的技能向量
    skills_text = await _build_skills_text(db, member_id)
    await vector_search_service.update_member_embedding(db, member_id, skills_text)
    
    logger.info(f"为成员 {member_id} 添加技能 {skill.name}")
    return {"message": "技能添加成功"}


# =====================================================
# 辅助函数
# =====================================================

async def _build_skills_text(db: AsyncSession, member_id: int) -> str:
    """
    构建成员的技能文本描述（用于生成 Embedding）
    格式："Python 高级, React 中级, 需求分析 高级"
    """
    result = await db.execute(
        select(Skill.name, MemberSkill.proficiency_score)
        .join(MemberSkill, MemberSkill.skill_id == Skill.id)
        .where(MemberSkill.member_id == member_id)
    )
    
    skills_parts = []
    for skill_name, proficiency in result.all():
        # 将评分转换为等级
        if proficiency >= 80:
            level = "高级"
        elif proficiency >= 60:
            level = "中级"
        else:
            level = "初级"
        
        skills_parts.append(f"{skill_name} {level}")
    
    return ", ".join(skills_parts)


# =====================================================
# 技能画像管理接口（ChromaDB）
# =====================================================

@router.post("/{member_id}/update-profile-vector", status_code=status.HTTP_200_OK)
async def update_member_profile_vector(
    member_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    手动触发成员技能画像向量更新（同步到 ChromaDB）
    
    用于：
    - 成员信息变更后
    - 技能更新后
    - 定期批量同步
    """
    try:
        member = await db.get(Member, member_id)
        if not member:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="成员不存在"
            )
        
        # 查询硬技能
        result = await db.execute(
            select(MemberSkill, Skill)
            .join(Skill, MemberSkill.skill_id == Skill.id)
            .where(MemberSkill.member_id == member_id)
        )
        
        skills_data = []
        for member_skill, skill in result.all():
            level = "高级" if member_skill.proficiency_score >= 80 else "中级" if member_skill.proficiency_score >= 60 else "初级"
            skills_data.append({
                "skill": skill.name,
                "proficiency": member_skill.proficiency_score,
                "level": level
            })
        
        # 组装游戏开发技能
        game_skills = {
            "comprehensive_experience": member.comprehensive_experience,
            "model_making": member.model_making,
            "atmosphere_control": member.atmosphere_control,
            "engine_foundation": member.engine_foundation,
            "business_function": member.business_function,
            "ai_capability": member.ai_capability
        }
        
        # 任务统计
        task_stats = None
        if member.total_tasks_completed and member.total_tasks_completed > 0:
            task_stats = {
                "completed": member.total_tasks_completed,
                "avg_quality": float(member.average_quality_score or 0),
                "avg_time_ratio": float(member.average_completion_time_ratio or 1.0)
            }
        
        # 负载信息
        workload = {
            "current": float(member.current_workload_hours or 0),
            "max": float(member.max_workload_hours or 40),
            "ratio": float(member.current_workload_hours or 0) / float(member.max_workload_hours or 40),
            "task_count": member.current_task_count or 0
        }
        
        # 构建技能画像文本
        profile_text = chroma_service.build_member_profile_text(
            name=member.name,
            skills=skills_data,
            game_skills=game_skills,
            personality_type=member.personality_type,
            team_role=member.team_role,
            task_stats=task_stats,
            workload=workload
        )
        
        # 更新向量
        vector_id = await chroma_service.upsert_member_vector(
            member_id=member.id,
            profile_text=profile_text,
            metadata={
                "name": member.name,
                "department": member.department,
                "position": member.position
            }
        )
        
        # 保存向量ID
        member.chroma_vector_id = vector_id
        await db.commit()
        
        logger.info(f"成员 {member.name} 的技能画像向量已更新")
        
        return {
            "message": "技能画像向量更新成功",
            "vector_id": vector_id,
            "profile_text": profile_text
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"更新技能画像向量失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"更新失败: {str(e)}"
        )


@router.post("/task-completion-update", status_code=status.HTTP_200_OK)
async def handle_task_completion_update(
    update_data: TaskCompletionUpdate,
    db: AsyncSession = Depends(get_db)
):
    """
    任务完成时自动更新成员技能画像
    
    功能：
    - 更新任务统计
    - 调整游戏开发技能评分
    - 更新相关硬技能熟练度
    - 调整当前负载
    - 重新生成 ChromaDB 向量
    """
    try:
        result = await profile_update_service.update_member_profile_on_task_completion(
            db=db,
            member_id=update_data.member_id,
            task_id=update_data.task_id,
            quality_score=update_data.quality_score,
            estimated_hours=update_data.estimated_hours,
            actual_hours=update_data.actual_hours,
            task_skills=update_data.task_skills
        )
        
        return {
            "message": "成员技能画像更新成功",
            "data": result
        }
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"任务完成更新失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"更新失败: {str(e)}"
        )


@router.patch("/{member_id}/game-skills", response_model=MemberResponse)
async def update_member_game_skills(
    member_id: int,
    profile_data: MemberProfileUpdate,
    db: AsyncSession = Depends(get_db)
):
    """
    手动更新成员的游戏开发技能评分和性格标签
    """
    member = await db.get(Member, member_id)
    
    if not member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="成员不存在"
        )
    
    # 更新字段
    update_data = profile_data.dict(exclude_unset=True)
    for field, value in update_data.items():
        if hasattr(member, field):
            setattr(member, field, value)
    
    await db.commit()
    await db.refresh(member)
    
    logger.info(f"成员 {member.name} 的游戏技能已更新")
    return MemberResponse.model_validate(member)


@router.post("/search-by-requirement", status_code=status.HTTP_200_OK)
async def search_members_by_requirement(
    requirement: str,
    top_k: int = 10,
    db: AsyncSession = Depends(get_db)
):
    """
    根据需求描述检索匹配的成员（使用 ChromaDB 向量检索）
    
    Args:
        requirement: 需求描述文本
        top_k: 返回前 K 个结果
        
    Returns:
        匹配的成员列表及相似度分数
    """
    try:
        # 使用 ChromaDB 检索
        chroma_results = chroma_service.search_similar_members(
            query_text=requirement,
            top_k=top_k
        )
        
        # 查询成员详细信息
        member_ids = [r["member_id"] for r in chroma_results]
        result = await db.execute(
            select(Member).where(Member.id.in_(member_ids))
        )
        members_dict = {m.id: m for m in result.scalars().all()}
        
        # 组装响应
        response_data = []
        for chroma_result in chroma_results:
            member_id = chroma_result["member_id"]
            if member_id in members_dict:
                member = members_dict[member_id]
                response_data.append({
                    "member": MemberResponse.model_validate(member),
                    "similarity_score": round(chroma_result["similarity_score"] * 100, 2),
                    "match_reason": f"技能向量相似度 {chroma_result['similarity_score']:.2%}"
                })
        
        return {
            "query": requirement,
            "total_results": len(response_data),
            "members": response_data
        }
        
    except Exception as e:
        logger.error(f"需求检索失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"检索失败: {str(e)}"
        )


@router.get("/chroma/stats", status_code=status.HTTP_200_OK)
async def get_chroma_stats():
    """
    获取 ChromaDB 集合统计信息
    """
    try:
        stats = chroma_service.get_collection_stats()
        return stats
    except Exception as e:
        logger.error(f"获取统计信息失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取失败: {str(e)}"
        )
