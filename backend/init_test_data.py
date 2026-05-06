"""
初始化测试数据脚本
"""
import asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from datetime import date

from app.models.member import Member, Skill, MemberSkill
from app.core.config import settings


async def init_test_data():
    """初始化测试数据"""
    
    # 创建异步引擎
    engine = create_async_engine(
        settings.DATABASE_URL,
        echo=True,
        connect_args={"check_same_thread": False}
    )
    
    # 创建会话
    async_session = async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False
    )
    
    async with async_session() as session:
        # 检查是否已有数据
        result = await session.execute(select(Member))
        existing_members = result.scalars().all()
        
        if existing_members:
            print(f"数据库已有 {len(existing_members)} 个成员，跳过初始化")
            return
        
        print("开始初始化测试数据...")
        
        # 创建技能数据
        skills = [
            Skill(name="综合经验", category="核心能力", description="项目整体把控和经验积累"),
            Skill(name="模型制作", category="技术能力", description="3D模型、动画等美术资源制作"),
            Skill(name="氛围把控", category="设计能力", description="游戏氛围、美术风格把控"),
            Skill(name="引擎基础", category="技术能力", description="游戏引擎底层技术"),
            Skill(name="业务功能", category="技术能力", description="业务逻辑、功能开发"),
            Skill(name="AI能力", category="技术能力", description="AI、机器学习相关技术"),
        ]
        
        for skill in skills:
            session.add(skill)
        
        await session.commit()
        
        # 刷新以获取ID
        for skill in skills:
            await session.refresh(skill)
        
        # 创建测试成员
        members = [
            Member(
                name="张三",
                email="zhangsan@example.com",
                department="技术部",
                position="高级工程师",
                status="active",
                join_date=date(2023, 1, 15),
                current_workload_hours=20,
                max_workload_hours=40,
                comprehensive_experience=85,
                model_making=60,
                atmosphere_control=70,
                engine_foundation=90,
                business_function=85,
                ai_capability=75,
                personality_type="INTJ",
                team_role="技术专家",
                total_tasks_completed=50,
                average_quality_score=4.5,
                average_completion_time_ratio=0.95,
                current_task_count=3,
                task_capacity=5
            ),
            Member(
                name="李四",
                email="lisi@example.com",
                department="技术部",
                position="中级工程师",
                status="active",
                join_date=date(2024, 3, 1),
                current_workload_hours=30,
                max_workload_hours=40,
                comprehensive_experience=65,
                model_making=80,
                atmosphere_control=85,
                engine_foundation=60,
                business_function=70,
                ai_capability=50,
                personality_type="ENFP",
                team_role="创意设计",
                total_tasks_completed=30,
                average_quality_score=4.2,
                average_completion_time_ratio=1.05,
                current_task_count=4,
                task_capacity=5
            ),
            Member(
                name="王五",
                email="wangwu@example.com",
                department="技术部",
                position="初级工程师",
                status="active",
                join_date=date(2025, 6, 1),
                current_workload_hours=15,
                max_workload_hours=40,
                comprehensive_experience=45,
                model_making=50,
                atmosphere_control=55,
                engine_foundation=70,
                business_function=75,
                ai_capability=80,
                personality_type="ISTJ",
                team_role="执行者",
                total_tasks_completed=15,
                average_quality_score=4.0,
                average_completion_time_ratio=1.1,
                current_task_count=2,
                task_capacity=5
            )
        ]
        
        for member in members:
            session.add(member)
        
        await session.commit()
        
        # 刷新以获取ID
        for member in members:
            await session.refresh(member)
        
        # 创建成员技能关联
        member_skills = [
            # 张三的技能
            MemberSkill(member_id=members[0].id, skill_id=skills[0].id, proficiency_score=85),
            MemberSkill(member_id=members[0].id, skill_id=skills[3].id, proficiency_score=90),
            MemberSkill(member_id=members[0].id, skill_id=skills[4].id, proficiency_score=85),
            MemberSkill(member_id=members[0].id, skill_id=skills[5].id, proficiency_score=75),
            
            # 李四的技能
            MemberSkill(member_id=members[1].id, skill_id=skills[0].id, proficiency_score=65),
            MemberSkill(member_id=members[1].id, skill_id=skills[1].id, proficiency_score=80),
            MemberSkill(member_id=members[1].id, skill_id=skills[2].id, proficiency_score=85),
            MemberSkill(member_id=members[1].id, skill_id=skills[4].id, proficiency_score=70),
            
            # 王五的技能
            MemberSkill(member_id=members[2].id, skill_id=skills[0].id, proficiency_score=45),
            MemberSkill(member_id=members[2].id, skill_id=skills[3].id, proficiency_score=70),
            MemberSkill(member_id=members[2].id, skill_id=skills[4].id, proficiency_score=75),
            MemberSkill(member_id=members[2].id, skill_id=skills[5].id, proficiency_score=80),
        ]
        
        for ms in member_skills:
            session.add(ms)
        
        await session.commit()
        
        print(f"✅ 成功创建 {len(members)} 个成员和 {len(skills)} 个技能")
        print(f"✅ 成功创建 {len(member_skills)} 条技能关联")
        
        # 显示创建的成员
        for member in members:
            print(f"  - {member.name} ({member.email})")
    
    await engine.dispose()


if __name__ == "__main__":
    print("=" * 60)
    print("初始化测试数据")
    print("=" * 60)
    asyncio.run(init_test_data())
    print("=" * 60)
    print("数据初始化完成！")
