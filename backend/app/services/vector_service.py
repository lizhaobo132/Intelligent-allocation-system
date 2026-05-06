"""
向量检索服务（基于 pgvector）
用于技能相似度匹配和人才检索
"""
from typing import List, Dict, Any, Optional
import numpy as np
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, text
from loguru import logger
from openai import AsyncOpenAI

from app.core.config import settings
from app.models import Member, Skill


class EmbeddingService:
    """Embedding 生成服务"""
    
    def __init__(self):
        """初始化 OpenAI 客户端"""
        self.client = AsyncOpenAI(
            api_key=settings.OPENAI_API_KEY,
            base_url=settings.OPENAI_BASE_URL
        )
        self.model = settings.OPENAI_EMBEDDING_MODEL
    
    async def generate_embedding(self, text: str) -> List[float]:
        """
        生成文本的向量表示
        
        Args:
            text: 输入文本
            
        Returns:
            向量列表（维度为 1536）
        """
        try:
            response = await self.client.embeddings.create(
                model=self.model,
                input=text,
                encoding_format="float"
            )
            
            embedding = response.data[0].embedding
            logger.debug(f"生成 Embedding 成功，维度: {len(embedding)}")
            return embedding
            
        except Exception as e:
            logger.error(f"生成 Embedding 失败: {str(e)}")
            # 返回零向量作为兜底
            return [0.0] * 1536
    
    async def batch_generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """
        批量生成多个文本的向量表示
        
        Args:
            texts: 文本列表
            
        Returns:
            向量列表
        """
        try:
            response = await self.client.embeddings.create(
                model=self.model,
                input=texts,
                encoding_format="float"
            )
            
            embeddings = [item.embedding for item in response.data]
            logger.info(f"批量生成 {len(embeddings)} 个 Embedding 成功")
            return embeddings
            
        except Exception as e:
            logger.error(f"批量生成 Embedding 失败: {str(e)}")
            return [[0.0] * 1536 for _ in texts]


class VectorSearchService:
    """向量检索服务"""
    
    def __init__(self):
        self.embedding_service = EmbeddingService()
    
    async def search_similar_members(
        self,
        db: AsyncSession,
        requirement_text: str,
        top_k: int = 10,
        status_filter: Optional[str] = "active"
    ) -> List[Dict[str, Any]]:
        """
        根据项目需求检索最匹配的成员
        
        Args:
            db: 数据库会话
            requirement_text: 需求描述文本
            top_k: 返回前 K 个结果
            status_filter: 成员状态筛选
            
        Returns:
            匹配的成员列表，包含相似度分数
        """
        # 1. 生成需求向量
        query_embedding = await self.embedding_service.generate_embedding(requirement_text)
        
        # 2. 使用 pgvector 进行相似度检索（余弦相似度）
        # 注意：pgvector 使用 <=> 运算符表示余弦距离（值越小越相似）
        query = text("""
            SELECT 
                m.id,
                m.name,
                m.email,
                m.department,
                m.position,
                m.current_workload_hours,
                m.max_workload_hours,
                (1 - (m.skill_embedding <=> :query_vector)) as similarity_score
            FROM members m
            WHERE m.status = :status
                AND m.skill_embedding IS NOT NULL
            ORDER BY m.skill_embedding <=> :query_vector
            LIMIT :top_k
        """)
        
        result = await db.execute(
            query,
            {
                "query_vector": str(query_embedding),
                "status": status_filter,
                "top_k": top_k
            }
        )
        
        rows = result.fetchall()
        
        # 3. 转换为字典列表
        members = []
        for row in rows:
            members.append({
                "id": row.id,
                "name": row.name,
                "email": row.email,
                "department": row.department,
                "position": row.position,
                "current_workload_hours": float(row.current_workload_hours or 0),
                "max_workload_hours": float(row.max_workload_hours or 40),
                "similarity_score": float(row.similarity_score)
            })
        
        logger.info(f"检索到 {len(members)} 名匹配成员，最高相似度: {members[0]['similarity_score'] if members else 0:.3f}")
        return members
    
    async def search_similar_skills(
        self,
        db: AsyncSession,
        skill_text: str,
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """
        检索相似的技能标签
        
        Args:
            db: 数据库会话
            skill_text: 技能描述文本
            top_k: 返回前 K 个结果
            
        Returns:
            相似技能列表
        """
        # 生成查询向量
        query_embedding = await self.embedding_service.generate_embedding(skill_text)
        
        query = text("""
            SELECT 
                id,
                name,
                category,
                description,
                (1 - (embedding <=> :query_vector)) as similarity_score
            FROM skills
            WHERE embedding IS NOT NULL
            ORDER BY embedding <=> :query_vector
            LIMIT :top_k
        """)
        
        result = await db.execute(
            query,
            {"query_vector": str(query_embedding), "top_k": top_k}
        )
        
        rows = result.fetchall()
        
        skills = [
            {
                "id": row.id,
                "name": row.name,
                "category": row.category,
                "description": row.description,
                "similarity_score": float(row.similarity_score)
            }
            for row in rows
        ]
        
        logger.info(f"检索到 {len(skills)} 个相似技能")
        return skills
    
    async def update_member_embedding(
        self,
        db: AsyncSession,
        member_id: int,
        skills_text: str
    ) -> bool:
        """
        更新成员的技能向量
        
        Args:
            db: 数据库会话
            member_id: 成员ID
            skills_text: 技能描述文本（如："Python 高级, React 中级, 需求分析 高级"）
            
        Returns:
            是否更新成功
        """
        try:
            # 生成新的 Embedding
            embedding = await self.embedding_service.generate_embedding(skills_text)
            
            # 更新数据库
            query = text("""
                UPDATE members
                SET skill_embedding = :embedding,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = :member_id
            """)
            
            await db.execute(
                query,
                {"embedding": str(embedding), "member_id": member_id}
            )
            await db.commit()
            
            logger.info(f"成员 {member_id} 的技能向量更新成功")
            return True
            
        except Exception as e:
            logger.error(f"更新成员技能向量失败: {str(e)}")
            await db.rollback()
            return False
    
    async def update_skill_embedding(
        self,
        db: AsyncSession,
        skill_id: int,
        skill_name: str,
        skill_description: str = ""
    ) -> bool:
        """
        更新技能标签的向量
        
        Args:
            db: 数据库会话
            skill_id: 技能ID
            skill_name: 技能名称
            skill_description: 技能描述
            
        Returns:
            是否更新成功
        """
        try:
            # 组合文本
            text = f"{skill_name} {skill_description}".strip()
            embedding = await self.embedding_service.generate_embedding(text)
            
            query = text("""
                UPDATE skills
                SET embedding = :embedding
                WHERE id = :skill_id
            """)
            
            await db.execute(
                query,
                {"embedding": str(embedding), "skill_id": skill_id}
            )
            await db.commit()
            
            logger.info(f"技能 {skill_id} 的向量更新成功")
            return True
            
        except Exception as e:
            logger.error(f"更新技能向量失败: {str(e)}")
            await db.rollback()
            return False


# 全局服务实例
vector_search_service = VectorSearchService()
embedding_service = EmbeddingService()
