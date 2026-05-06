"""
项目需求解析服务
负责调用 GLM-4 解析非结构化需求，生成结构化的项目和任务数据
"""
import json
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from jsonschema import validate, ValidationError

from app.services.glm_service import GLMService
from app.services.chroma_service import ChromaService
from app.prompts.project_parse_prompt import (
    build_project_parse_messages,
    PROJECT_PARSE_SCHEMA
)
from app.models.project import Project, Task
from app.models.member import Member

logger = logging.getLogger(__name__)


class ProjectParseService:
    """项目需求解析服务"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.glm_service = GLMService()
        self.chroma_service = ChromaService()
    
    async def parse_project_requirement(
        self,
        requirement_text: str,
        creator_id: int,
        auto_deadline: bool = True
    ) -> Dict[str, Any]:
        """
        解析项目需求并创建项目及任务
        
        Args:
            requirement_text: 用户输入的需求描述
            creator_id: 项目创建人ID
            auto_deadline: 是否自动根据工时计算截止日期
            
        Returns:
            包含项目和任务信息的字典
            {
                "project": Project对象,
                "tasks": [Task对象列表],
                "parsed_data": 原始解析结果
            }
        """
        try:
            # 1. 调用 GLM-4 解析需求
            logger.info(f"开始解析项目需求，长度：{len(requirement_text)}")
            messages = build_project_parse_messages(requirement_text)
            
            try:
                response = await self.glm_service.chat_completion(
                    messages=messages,
                    temperature=0.3,  # 较低温度确保输出稳定
                    max_tokens=4000
                )
                use_mock_data = False
            except Exception as api_error:
                # API调用失败（如余额不足），使用模拟数据降级
                error_msg = str(api_error)
                if "429" in error_msg or "余额不足" in error_msg or "1113" in error_msg:
                    logger.warning(f"智谱API余额不足，使用模拟数据降级: {error_msg}")
                    parsed_data = self._generate_mock_parse_result(requirement_text)
                    use_mock_data = True
                else:
                    logger.error(f"GLM-4 API调用失败: {error_msg}")
                    raise
            else:
                # 2. 解析 JSON 响应
                try:
                    parsed_data = json.loads(response)
                except json.JSONDecodeError as e:
                    logger.error(f"GLM-4 返回的内容不是有效 JSON: {response[:200]}")
                    raise ValueError(f"LLM返回格式错误: {str(e)}")
                
                # 3. 验证 JSON Schema
                try:
                    validate(instance=parsed_data, schema=PROJECT_PARSE_SCHEMA)
                except ValidationError as e:
                    logger.error(f"JSON Schema 验证失败: {e.message}")
                    raise ValueError(f"解析结果不符合预期格式: {e.message}")
            
            # 4. 创建项目记录
            project = await self._create_project(
                parsed_data=parsed_data,
                requirement_text=requirement_text,
                creator_id=creator_id,
                auto_deadline=auto_deadline
            )
            
            # 5. 创建任务记录
            tasks = await self._create_tasks(
                project_id=project.id,
                tasks_data=parsed_data["tasks"]
            )
            
            logger.info(f"项目解析成功，ID: {project.id}，任务数: {len(tasks)}")
            
            result = {
                "project": project,
                "tasks": tasks,
                "parsed_data": parsed_data
            }
            
            # 标记是否使用了模拟数据
            if 'use_mock_data' in locals() and use_mock_data:
                result["is_mock_data"] = True
                result["warning"] = "智谱API余额不足，已使用模拟数据。请充值后重新解析以获得AI智能分析结果。"
            
            return result
            
        except Exception as e:
            logger.error(f"项目需求解析失败: {str(e)}")
            raise
    
    def _generate_mock_parse_result(self, requirement_text: str) -> Dict[str, Any]:
        """
        生成模拟解析结果（API余额不足时的降级方案）
        
        Args:
            requirement_text: 原始需求文本
            
        Returns:
            符合PROJECT_PARSE_SCHEMA的模拟数据
        """
        logger.info("⚠️ 使用模拟数据模式（API余额不足）")
        
        # 基于需求文本长度估算复杂度
        text_length = len(requirement_text)
        complexity_factor = min(text_length / 200, 3.0)  # 1-3倍系数
        
        mock_data = {
            "project_name": "项目演示（模拟数据）",
            "description": requirement_text[:100] + "..." if len(requirement_text) > 100 else requirement_text,
            "core_skills": {
                "required": ["综合经验", "引擎基础"],
                "optional": ["业务功能"]
            },
            "estimated_hours": int(40 * complexity_factor),
            "tasks": [
                {
                    "title": "需求分析与设计",
                    "description": "完成项目需求文档和技术方案设计",
                    "required_skills": {
                        "required": ["综合经验", "业务功能"],
                        "optional": ["模型制作"]
                    },
                    "estimated_hours": int(8 * complexity_factor),
                    "priority": 5,
                    "dependencies": []
                },
                {
                    "title": "核心功能开发",
                    "description": "实现项目主要功能模块",
                    "required_skills": {
                        "required": ["引擎基础", "业务功能"],
                        "optional": ["AI能力"]
                    },
                    "estimated_hours": int(24 * complexity_factor),
                    "priority": 5,
                    "dependencies": [1]
                },
                {
                    "title": "测试与优化",
                    "description": "功能测试、性能优化和bug修复",
                    "required_skills": {
                        "required": ["综合经验"],
                        "optional": ["引擎基础"]
                    },
                    "estimated_hours": int(8 * complexity_factor),
                    "priority": 4,
                    "dependencies": [2]
                }
            ]
        }
        
        logger.info(f"生成模拟解析结果: {mock_data['project_name']}, {len(mock_data['tasks'])}个任务")
        return mock_data
    
    async def _create_project(
        self,
        parsed_data: Dict[str, Any],
        requirement_text: str,
        creator_id: int,
        auto_deadline: bool
    ) -> Project:
        """创建项目记录"""
        
        # 计算截止日期（基于总工时，假设每天8小时工作）
        estimated_hours = parsed_data["estimated_hours"]
        if auto_deadline:
            days_needed = int(estimated_hours / 8) + 1
            deadline = datetime.now().date() + timedelta(days=days_needed)
        else:
            deadline = None
        
        # 生成需求向量（用于后续相似项目检索）
        requirement_embedding_text = f"{parsed_data['project_name']} {parsed_data['description']}"
        requirement_vector = await self.chroma_service.generate_embedding(requirement_embedding_text)
        
        # 创建项目对象
        project = Project(
            name=parsed_data["project_name"],
            description=parsed_data["description"],
            requirement_text=requirement_text,
            parsed_requirements=parsed_data,  # 存储完整解析结果
            core_skills=parsed_data["core_skills"],  # 新增字段
            status="planning",
            priority=3,  # 默认中等优先级
            start_date=datetime.now().date(),
            deadline=deadline,
            estimated_hours=estimated_hours,
            created_by=creator_id,
            requirement_embedding=requirement_vector
        )
        
        self.db.add(project)
        await self.db.commit()
        await self.db.refresh(project)
        
        return project
    
    async def _create_tasks(
        self,
        project_id: int,
        tasks_data: List[Dict[str, Any]]
    ) -> List[Task]:
        """批量创建任务记录"""
        
        tasks = []
        for idx, task_data in enumerate(tasks_data):
            # 计算任务截止日期（相对项目开始日期）
            days_offset = sum(t["estimated_hours"] for t in tasks_data[:idx+1]) / 8
            task_deadline = datetime.now().date() + timedelta(days=int(days_offset))
            
            # 处理依赖关系（dependencies 数组中的编号需要转换为实际的任务ID）
            # 注意：此处暂时存储原始编号，后续可以通过任务顺序映射
            dependencies = task_data.get("dependencies", [])
            
            task = Task(
                project_id=project_id,
                title=task_data["title"],
                description=task_data["description"],
                required_skills=task_data["required_skills"],  # 存储 {"required": [...], "optional": [...]}
                status="unassigned",
                estimated_hours=task_data["estimated_hours"],
                priority=task_data["priority"],
                deadline=task_deadline
            )
            
            self.db.add(task)
            tasks.append(task)
        
        await self.db.commit()
        
        # 刷新所有任务以获取生成的ID
        for task in tasks:
            await self.db.refresh(task)
        
        return tasks
    
    def validate_skills(self, skills: List[str]) -> bool:
        """
        验证技能名称是否合法
        
        Args:
            skills: 技能名称列表
            
        Returns:
            是否全部合法
        """
        valid_skills = {
            "综合经验", "模型制作", "氛围控制",
            "引擎基础", "业务功能", "AI能力"
        }
        
        for skill in skills:
            if skill not in valid_skills:
                logger.warning(f"无效的技能名称: {skill}")
                return False
        
        return True
    
    async def reparse_project(self, project_id: int) -> Dict[str, Any]:
        """
        重新解析已有项目的需求（用于需求变更场景）
        
        Args:
            project_id: 项目ID
            
        Returns:
            新的解析结果
        """
        result = await self.db.execute(select(Project).filter(Project.id == project_id))
        project = result.scalar_one_or_none()
        if not project:
            raise ValueError(f"项目不存在: {project_id}")
        
        if not project.requirement_text:
            raise ValueError("该项目没有原始需求文本，无法重新解析")
        
        # 删除旧任务
        await self.db.execute(delete(Task).where(Task.project_id == project_id))
        await self.db.commit()
        
        # 重新解析
        result = await self.parse_project_requirement(
            requirement_text=project.requirement_text,
            creator_id=project.created_by,
            auto_deadline=True
        )
        
        # 更新项目信息
        project.parsed_requirements = result["parsed_data"]
        project.core_skills = result["parsed_data"]["core_skills"]
        project.estimated_hours = result["parsed_data"]["estimated_hours"]
        await self.db.commit()
        
        return result
    
    async def get_project_parse_summary(self, project_id: int) -> Dict[str, Any]:
        """
        获取项目解析结果摘要
        
        Args:
            project_id: 项目ID
            
        Returns:
            解析摘要信息
        """
        result = await self.db.execute(select(Project).filter(Project.id == project_id))
        project = result.scalar_one_or_none()
        if not project:
            raise ValueError(f"项目不存在: {project_id}")
        
        result = await self.db.execute(select(Task).filter(Task.project_id == project_id))
        tasks = result.scalars().all()
        
        # 统计技能需求
        all_required_skills = []
        all_optional_skills = []
        for task in tasks:
            if task.required_skills:
                all_required_skills.extend(task.required_skills.get("required", []))
                all_optional_skills.extend(task.required_skills.get("optional", []))
        
        # 去重并统计频次
        from collections import Counter
        required_skill_freq = Counter(all_required_skills)
        optional_skill_freq = Counter(all_optional_skills)
        
        return {
            "project_id": project.id,
            "project_name": project.name,
            "total_tasks": len(tasks),
            "total_hours": float(project.estimated_hours),
            "core_skills": project.core_skills,
            "task_skill_distribution": {
                "required": dict(required_skill_freq),
                "optional": dict(optional_skill_freq)
            },
            "tasks_by_priority": {
                f"priority_{i}": len([t for t in tasks if t.priority == i])
                for i in range(1, 6)
            }
        }
