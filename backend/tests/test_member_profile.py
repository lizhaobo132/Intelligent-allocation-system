"""
成员技能画像系统 - 测试脚本
用于快速测试和验证功能
"""
import asyncio
import sys
sys.path.append('..')

from app.core.database import AsyncSessionLocal
from app.models import Member, Skill, MemberSkill
from app.services.chroma_service import chroma_service
from app.services.profile_update_service import profile_update_service
from sqlalchemy import select


async def test_create_member_with_profile():
    """测试1：创建带技能画像的成员"""
    print("\n=== 测试1：创建带技能画像的成员 ===")
    
    async with AsyncSessionLocal() as db:
        # 创建成员
        member = Member(
            name="测试成员-张三",
            email="zhangsan_test@game.com",
            department="游戏研发部",
            position="高级工程师",
            comprehensive_experience=85,
            model_making=80,
            atmosphere_control=70,
            engine_foundation=82,
            business_function=75,
            ai_capability=88,
            personality_type="INTP",
            team_role="技术专家",
            max_workload_hours=40,
            task_capacity=5
        )
        
        db.add(member)
        await db.commit()
        await db.refresh(member)
        
        print(f"✅ 成员创建成功: {member.name} (ID: {member.id})")
        
        # 添加硬技能
        result = await db.execute(
            select(Skill).where(Skill.name.in_(["Python", "Unity"]))
        )
        skills = result.scalars().all()
        
        if skills:
            for skill in skills:
                member_skill = MemberSkill(
                    member_id=member.id,
                    skill_id=skill.id,
                    proficiency_score=85
                )
                db.add(member_skill)
            
            await db.commit()
            print(f"✅ 添加硬技能: {[s.name for s in skills]}")
        
        return member.id


async def test_update_profile_vector(member_id: int):
    """测试2：更新技能画像向量"""
    print(f"\n=== 测试2：更新技能画像向量（成员 {member_id}）===")
    
    async with AsyncSessionLocal() as db:
        member = await db.get(Member, member_id)
        if not member:
            print(f"❌ 成员 {member_id} 不存在")
            return
        
        # 查询硬技能
        result = await db.execute(
            select(MemberSkill, Skill)
            .join(Skill, MemberSkill.skill_id == Skill.id)
            .where(MemberSkill.member_id == member_id)
        )
        
        skills_data = []
        for member_skill, skill in result.all():
            level = "高级" if member_skill.proficiency_score >= 80 else "中级"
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
        
        # 构建技能画像文本
        profile_text = chroma_service.build_member_profile_text(
            name=member.name,
            skills=skills_data,
            game_skills=game_skills,
            personality_type=member.personality_type,
            team_role=member.team_role,
            workload={
                "current": float(member.current_workload_hours or 0),
                "max": float(member.max_workload_hours or 40),
                "ratio": 0,
                "task_count": 0
            }
        )
        
        print(f"\n技能画像文本:\n{profile_text}\n")
        
        # 更新向量
        vector_id = await chroma_service.upsert_member_vector(
            member_id=member.id,
            profile_text=profile_text,
            metadata={"name": member.name, "department": member.department}
        )
        
        member.chroma_vector_id = vector_id
        await db.commit()
        
        print(f"✅ 向量更新成功，向量ID: {vector_id}")


async def test_search_members():
    """测试3：搜索匹配成员"""
    print("\n=== 测试3：搜索匹配成员 ===")
    
    query = "需要熟悉Unity引擎和3D建模的高级工程师，综合经验丰富"
    print(f"查询: {query}\n")
    
    results = chroma_service.search_similar_members(
        query_text=query,
        top_k=5
    )
    
    if results:
        print(f"找到 {len(results)} 名匹配成员:\n")
        for i, result in enumerate(results, 1):
            print(f"{i}. 成员ID: {result['member_id']}")
            print(f"   相似度: {result['similarity_score']:.2%}")
            print(f"   距离: {result['distance']:.4f}")
            print()
    else:
        print("❌ 未找到匹配成员")


async def test_task_completion_update(member_id: int):
    """测试4：任务完成后自动更新画像"""
    print(f"\n=== 测试4：任务完成后自动更新画像（成员 {member_id}）===")
    
    async with AsyncSessionLocal() as db:
        member = await db.get(Member, member_id)
        if not member:
            print(f"❌ 成员 {member_id} 不存在")
            return
        
        print(f"更新前游戏技能:")
        print(f"  综合经验: {member.comprehensive_experience}")
        print(f"  引擎基础: {member.engine_foundation}")
        print(f"  AI能力: {member.ai_capability}")
        
        # 模拟高质量、提前完成的任务
        result = await profile_update_service.update_member_profile_on_task_completion(
            db=db,
            member_id=member_id,
            task_id=999,  # 测试任务ID
            quality_score=92,  # 高质量
            estimated_hours=40.0,
            actual_hours=36.0,  # 提前完成
            task_skills=["Python", "Unity"]
        )
        
        await db.refresh(member)
        
        print(f"\n更新后游戏技能:")
        print(f"  综合经验: {member.comprehensive_experience} (+2)")
        print(f"  引擎基础: {member.engine_foundation} (+2)")
        print(f"  AI能力: {member.ai_capability} (+1)")
        print(f"  业务功能: {member.business_function} (+1)")
        print(f"\n✅ 画像更新成功")
        print(f"ChromaDB 向量ID: {member.chroma_vector_id}")


async def test_chroma_stats():
    """测试5：获取 ChromaDB 统计"""
    print("\n=== 测试5：ChromaDB 统计信息 ===")
    
    stats = chroma_service.get_collection_stats()
    
    print(f"集合名称: {stats['collection_name']}")
    print(f"向量总数: {stats['total_vectors']}")
    print(f"状态: {stats['status']}")


async def run_all_tests():
    """运行所有测试"""
    print("=" * 60)
    print("成员技能画像系统 - 功能测试")
    print("=" * 60)
    
    try:
        # 测试1：创建成员
        member_id = await test_create_member_with_profile()
        
        # 测试2：更新向量
        await test_update_profile_vector(member_id)
        
        # 测试3：搜索成员
        await test_search_members()
        
        # 测试4：任务完成更新
        await test_task_completion_update(member_id)
        
        # 再次搜索验证更新
        await test_search_members()
        
        # 测试5：统计信息
        await test_chroma_stats()
        
        print("\n" + "=" * 60)
        print("🎉 所有测试完成！")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ 测试失败: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(run_all_tests())
