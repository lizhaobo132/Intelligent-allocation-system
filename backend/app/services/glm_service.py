"""
智谱 GLM-4 服务封装
用于需求解析和自然语言处理
"""
from zhipuai import ZhipuAI
from typing import Dict, List, Any, Optional
from loguru import logger
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import settings


class GLMService:
    """智谱 GLM-4 服务类"""
    
    def __init__(self):
        """初始化 GLM 客户端"""
        self.client = ZhipuAI(api_key=settings.ZHIPU_API_KEY)
        self.model = settings.ZHIPU_MODEL
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True
    )
    async def chat_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 2000,
        **kwargs
    ) -> str:
        """
        通用的聊天补全接口
        
        Args:
            messages: 消息列表，格式：[{"role": "user/assistant/system", "content": "..."}]
            temperature: 温度参数，控制输出随机性（0-1）
            max_tokens: 最大生成token数
            **kwargs: 其他参数传递给API
            
        Returns:
            模型返回的文本内容
        """
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                **kwargs
            )
            
            content = response.choices[0].message.content
            logger.info(f"GLM-4 调用成功，返回内容长度: {len(content)}")
            return content
            
        except Exception as e:
            logger.error(f"GLM-4 调用失败: {str(e)}")
            raise
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True
    )
    async def parse_project_requirements(self, requirement_text: str) -> Dict[str, Any]:
        """
        解析项目需求文本，提取结构化信息
        
        Args:
            requirement_text: 原始需求描述
            
        Returns:
            解析后的结构化数据：
            {
                "summary": "需求摘要",
                "required_skills": [
                    {"skill": "Python", "level": "高级", "priority": "high"},
                    ...
                ],
                "estimated_duration": "预估工期",
                "key_tasks": ["任务1", "任务2", ...]
            }
        """
        prompt = f"""
你是一个专业的项目需求分析师，请分析以下项目需求，提取关键信息。

需求原文：
{requirement_text}

请以 JSON 格式返回以下信息：
1. summary: 需求的简要总结（50字以内）
2. required_skills: 所需技能列表，每个技能包含：
   - skill: 技能名称（如：Python、React、需求分析）
   - level: 要求等级（初级/中级/高级）
   - priority: 优先级（high/medium/low）
3. estimated_duration: 预估工期（如：2周、1个月）
4. key_tasks: 项目关键任务列表（3-5个）

要求：
- 技能名称使用标准化术语
- 重点关注技术技能和业务技能
- 返回格式必须是有效的 JSON

示例输出：
```json
{{
    "summary": "开发电商后台管理系统",
    "required_skills": [
        {{"skill": "Python", "level": "高级", "priority": "high"}},
        {{"skill": "FastAPI", "level": "中级", "priority": "high"}},
        {{"skill": "Vue.js", "level": "中级", "priority": "medium"}}
    ],
    "estimated_duration": "6周",
    "key_tasks": ["数据库设计", "API开发", "前端界面", "权限管理", "测试部署"]
}}
```
"""
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,  # 较低温度保证输出稳定
                max_tokens=1500,
            )
            
            # 提取响应内容
            content = response.choices[0].message.content
            logger.info(f"GLM-4 需求解析成功，原始响应: {content[:200]}...")
            
            # 解析 JSON（处理 markdown 代码块包裹的情况）
            import json
            import re
            
            # 尝试提取 JSON 内容
            json_match = re.search(r'```json\s*(.*?)\s*```', content, re.DOTALL)
            if json_match:
                json_str = json_match.group(1)
            else:
                # 尝试直接解析整个内容
                json_str = content.strip()
            
            parsed_data = json.loads(json_str)
            return parsed_data
            
        except Exception as e:
            logger.error(f"GLM-4 需求解析失败: {str(e)}")
            # 返回兜底数据
            return {
                "summary": requirement_text[:50],
                "required_skills": [],
                "estimated_duration": "未知",
                "key_tasks": []
            }
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    async def generate_recommendation_reason(
        self,
        member_name: str,
        member_skills: List[str],
        project_name: str,
        required_skills: List[str],
        match_score: float,
        history_score: float,
        workload: float
    ) -> str:
        """
        生成推荐理由的自然语言描述
        
        Args:
            member_name: 成员姓名
            member_skills: 成员技能列表
            project_name: 项目名称
            required_skills: 项目所需技能
            match_score: 技能匹配分数
            history_score: 历史表现分数
            workload: 当前负载百分比
            
        Returns:
            自然语言推荐理由
        """
        prompt = f"""
你是一个人力资源专家，请为项目主导人推荐生成简洁的推荐理由。

候选人：{member_name}
掌握技能：{', '.join(member_skills)}
项目名称：{project_name}
所需技能：{', '.join(required_skills)}
技能匹配度：{match_score:.1f}%
历史表现评分：{history_score:.1f}分
当前工作负载：{workload:.1f}%

要求：
1. 用 1-2 句话说明推荐理由
2. 重点强调技能匹配度
3. 提及历史表现和负载情况
4. 语气专业、客观
5. 不超过100字

示例：
"张三在 Python 和 FastAPI 方面有深厚积累（匹配度92%），历史项目平均评分88分，当前负载仅30%，是最佳选择。"
"""
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7,
                max_tokens=200,
            )
            
            reason = response.choices[0].message.content.strip()
            logger.info(f"生成推荐理由成功: {reason}")
            return reason
            
        except Exception as e:
            logger.error(f"生成推荐理由失败: {str(e)}")
            # 返回模板化文本
            return (
                f"{member_name}的技能与项目需求匹配度为{match_score:.1f}%，"
                f"历史表现评分{history_score:.1f}分，当前工作负载{workload:.1f}%。"
            )
    
    async def extract_skills_from_text(self, text: str) -> List[str]:
        """
        从文本中提取技能关键词
        
        Args:
            text: 输入文本
            
        Returns:
            技能列表
        """
        prompt = f"""
从以下文本中提取所有技术技能、业务技能和管理技能的关键词。

文本：
{text}

要求：
1. 返回标准化的技能名称
2. 每行一个技能
3. 只返回技能列表，不要其他内容
4. 技能包括：编程语言、框架、工具、业务领域、软技能

示例输出：
Python
React
需求分析
项目管理
"""
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                max_tokens=500,
            )
            
            content = response.choices[0].message.content.strip()
            skills = [s.strip() for s in content.split('\n') if s.strip()]
            logger.info(f"提取技能成功: {skills}")
            return skills
            
        except Exception as e:
            logger.error(f"提取技能失败: {str(e)}")
            return []


# 全局服务实例
glm_service = GLMService()
