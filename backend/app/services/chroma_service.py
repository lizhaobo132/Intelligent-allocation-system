"""
ChromaDB 向量数据库服务
用于存储和检索成员技能向量
"""
import chromadb
from typing import List, Dict, Any, Optional
from loguru import logger
from openai import AsyncOpenAI
import uuid

from app.core.config import settings


class ChromaService:
    """ChromaDB 向量数据库服务类"""
    
    def __init__(self):
        """初始化 ChromaDB 客户端和 OpenAI 客户端"""
        try:
            # 初始化 ChromaDB 客户端（本地模式，使用新API）
            self.client = chromadb.PersistentClient(path="./chroma_data")
            
            # 获取或创建集合
            self.collection = self.client.get_or_create_collection(
                name=settings.CHROMA_COLLECTION_NAME,
                metadata={"description": "成员技能画像向量"}
            )
            
            # 初始化 OpenAI 客户端（用于生成 Embedding）
            self.openai_client = AsyncOpenAI(
                api_key=settings.OPENAI_API_KEY,
                base_url=settings.OPENAI_BASE_URL
            )
            
            logger.info(f"ChromaDB 初始化成功，集合：{settings.CHROMA_COLLECTION_NAME}")
            
        except Exception as e:
            logger.error(f"ChromaDB 初始化失败: {str(e)}")
            raise
    
    async def generate_embedding(self, text: str) -> List[float]:
        """
        生成文本的向量表示
        
        Args:
            text: 输入文本
            
        Returns:
            向量列表
        """
        try:
            response = await self.openai_client.embeddings.create(
                model=settings.OPENAI_EMBEDDING_MODEL,
                input=text,
                encoding_format="float"
            )
            
            embedding = response.data[0].embedding
            logger.debug(f"生成 Embedding 成功，维度: {len(embedding)}")
            return embedding
            
        except Exception as e:
            logger.error(f"生成 Embedding 失败: {str(e)}")
            return [0.0] * 1536  # 返回零向量作为兜底
    
    def build_member_profile_text(
        self,
        name: str,
        skills: List[Dict[str, Any]],
        game_skills: Dict[str, int],
        personality_type: Optional[str] = None,
        team_role: Optional[str] = None,
        task_stats: Optional[Dict[str, Any]] = None,
        workload: Optional[Dict[str, float]] = None
    ) -> str:
        """
        构建成员技能画像的文本描述（用于生成向量）
        
        Args:
            name: 成员姓名
            skills: 硬技能列表 [{"skill": "Python", "proficiency": 85, "level": "高级"}]
            game_skills: 游戏开发技能 {"comprehensive_experience": 75, ...}
            personality_type: 性格类型
            team_role: 团队角色
            task_stats: 任务统计 {"completed": 45, "avg_quality": 87.5, ...}
            workload: 负载信息 {"current": 30, "max": 40, "ratio": 0.75}
            
        Returns:
            技能画像文本描述
        """
        parts = [f"成员：{name}"]
        
        # 1. 硬技能
        if skills:
            skill_descriptions = [
                f"{s['skill']}{s.get('level', '')}({s.get('proficiency', 0)}分)"
                for s in skills
            ]
            parts.append(f"硬技能：{', '.join(skill_descriptions)}")
        
        # 2. 游戏开发专业技能
        game_skill_names = {
            "comprehensive_experience": "综合经验",
            "model_making": "模型制作",
            "atmosphere_control": "氛围把控",
            "engine_foundation": "引擎基础",
            "business_function": "业务功能",
            "ai_capability": "AI能力"
        }
        
        game_skill_descriptions = []
        for key, value in game_skills.items():
            if value is not None and key in game_skill_names:
                level = self._score_to_level(value)
                game_skill_descriptions.append(f"{game_skill_names[key]}{level}({value}分)")
        
        if game_skill_descriptions:
            parts.append(f"游戏开发技能：{', '.join(game_skill_descriptions)}")
        
        # 3. 性格特质
        if personality_type or team_role:
            personality_parts = []
            if personality_type:
                personality_parts.append(f"性格类型{personality_type}")
            if team_role:
                personality_parts.append(f"团队角色{team_role}")
            parts.append(f"性格特质：{', '.join(personality_parts)}")
        
        # 4. 历史表现
        if task_stats:
            completed = task_stats.get("completed", 0)
            avg_quality = task_stats.get("avg_quality", 0)
            avg_time_ratio = task_stats.get("avg_time_ratio", 1.0)
            
            if completed > 0:
                on_time_rate = max(0, (2.0 - avg_time_ratio) * 100) if avg_time_ratio > 0 else 100
                parts.append(
                    f"历史表现：完成{completed}个任务，平均质量{avg_quality:.1f}分，"
                    f"按时完成率{on_time_rate:.0f}%"
                )
        
        # 5. 当前状态
        if workload:
            current = workload.get("current", 0)
            max_load = workload.get("max", 40)
            ratio = workload.get("ratio", 0)
            task_count = workload.get("task_count", 0)
            
            parts.append(
                f"当前状态：负载{ratio*100:.0f}%({current:.1f}h/{max_load:.1f}h)，"
                f"{task_count}个任务进行中"
            )
        
        return "\n".join(parts)
    
    def _score_to_level(self, score: int) -> str:
        """将评分转换为等级"""
        if score >= 80:
            return "优秀"
        elif score >= 60:
            return "良好"
        elif score >= 40:
            return "合格"
        else:
            return "待提升"
    
    async def upsert_member_vector(
        self,
        member_id: int,
        profile_text: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        插入或更新成员的技能向量
        
        Args:
            member_id: 成员ID
            profile_text: 技能画像文本
            metadata: 附加元数据
            
        Returns:
            向量ID（UUID）
        """
        try:
            # 生成向量
            embedding = await self.generate_embedding(profile_text)
            
            # 生成或获取向量ID
            vector_id = f"member_{member_id}"
            
            # 准备元数据
            meta = metadata or {}
            meta.update({
                "member_id": member_id,
                "profile_text": profile_text[:500]  # 截断保存
            })
            
            # 插入或更新到 ChromaDB
            self.collection.upsert(
                ids=[vector_id],
                embeddings=[embedding],
                metadatas=[meta],
                documents=[profile_text]
            )
            
            logger.info(f"成员 {member_id} 的向量已更新，ID: {vector_id}")
            return vector_id
            
        except Exception as e:
            logger.error(f"更新成员向量失败: {str(e)}")
            raise
    
    def search_similar_members(
        self,
        query_text: str,
        top_k: int = 10,
        filter_metadata: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        检索相似的成员
        
        Args:
            query_text: 查询文本（如项目需求描述）
            top_k: 返回前 K 个结果
            filter_metadata: 元数据筛选条件
            
        Returns:
            匹配的成员列表
        """
        try:
            # 同步生成查询向量（ChromaDB 查询是同步的）
            import asyncio
            loop = asyncio.get_event_loop()
            query_embedding = loop.run_until_complete(
                self.generate_embedding(query_text)
            )
            
            # 执行相似度检索
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k,
                where=filter_metadata
            )
            
            # 解析结果
            members = []
            if results and results['ids']:
                for i, vector_id in enumerate(results['ids'][0]):
                    member_id = int(vector_id.replace("member_", ""))
                    distance = results['distances'][0][i]
                    similarity = 1 - distance  # 转换为相似度
                    
                    members.append({
                        "member_id": member_id,
                        "similarity_score": similarity,
                        "distance": distance,
                        "metadata": results['metadatas'][0][i] if results['metadatas'] else {}
                    })
            
            logger.info(f"检索到 {len(members)} 名相似成员")
            return members
            
        except Exception as e:
            logger.error(f"检索相似成员失败: {str(e)}")
            return []
    
    def delete_member_vector(self, member_id: int) -> bool:
        """
        删除成员的向量
        
        Args:
            member_id: 成员ID
            
        Returns:
            是否删除成功
        """
        try:
            vector_id = f"member_{member_id}"
            self.collection.delete(ids=[vector_id])
            logger.info(f"成员 {member_id} 的向量已删除")
            return True
            
        except Exception as e:
            logger.error(f"删除成员向量失败: {str(e)}")
            return False
    
    def get_collection_stats(self) -> Dict[str, Any]:
        """
        获取集合统计信息
        
        Returns:
            统计数据
        """
        try:
            count = self.collection.count()
            return {
                "collection_name": settings.CHROMA_COLLECTION_NAME,
                "total_vectors": count,
                "status": "active"
            }
        except Exception as e:
            logger.error(f"获取集合统计失败: {str(e)}")
            return {"status": "error", "error": str(e)}


# 全局服务实例
chroma_service = ChromaService()
