"""
PPT文件解析服务
使用markitdown提取PPT内容
"""
import tempfile
import os
from pathlib import Path
from typing import Optional, Dict
from loguru import logger
from fastapi import UploadFile, HTTPException
from app.services.glm_service import GLMService


class PPTXParserService:
    """PPT文件解析服务"""
    
    def __init__(self):
        """初始化解析器"""
        try:
            from markitdown import MarkItDown
            self.markitdown = MarkItDown()
            self.glm_service = GLMService()
            logger.info("PPT解析器初始化成功")
        except ImportError:
            logger.error("markitdown库未安装，请运行: pip install 'markitdown[pptx]'")
            self.markitdown = None
            self.glm_service = None
    
    async def parse_pptx_file(self, file: UploadFile, format_with_ai: bool = True) -> Dict[str, any]:
        """
        解析PPT文件并提取文本内容
        
        Args:
            file: 上传的PPT文件
            format_with_ai: 是否使用AI格式化为标准项目需求描述（默认True）
            
        Returns:
            包含提取文本和文件信息的字典：
            {
                "text": str,          # 提取的文本内容（已格式化）
                "file_size": int,     # 文件大小（字节）
                "filename": str       # 文件名
            }
            
        Raises:
            HTTPException: 文件类型错误或解析失败
        """
        if not self.markitdown:
            raise HTTPException(
                status_code=500,
                detail="PPT解析器未初始化，请安装markitdown库"
            )
        
        # 验证文件类型
        if not file.filename:
            raise HTTPException(status_code=400, detail="文件名为空")
        
        file_ext = Path(file.filename).suffix.lower()
        if file_ext not in ['.pptx', '.ppt']:
            raise HTTPException(
                status_code=400,
                detail=f"不支持的文件类型: {file_ext}，仅支持 .pptx 和 .ppt 文件"
            )
        
        # 读取文件内容
        content = await file.read()
        
        # 验证文件大小（200MB限制）
        file_size_mb = len(content) / 1024 / 1024
        if file_size_mb > 200:
            raise HTTPException(
                status_code=400,
                detail=f"文件大小超过限制：{file_size_mb:.2f}MB，最大允许200MB"
            )
        
        # 保存临时文件
        temp_file = None
        try:
            
            # 创建临时文件
            with tempfile.NamedTemporaryFile(
                mode='wb',
                suffix=file_ext,
                delete=False
            ) as temp_file:
                temp_file.write(content)
                temp_file_path = temp_file.name
            
            logger.info(f"开始解析PPT文件: {file.filename} ({len(content)} bytes)")
            
            # 使用markitdown解析
            result = self.markitdown.convert(temp_file_path)
            
            if not result or not result.text_content:
                raise HTTPException(
                    status_code=400,
                    detail="PPT文件解析失败，未能提取到文本内容"
                )
            
            extracted_text = result.text_content.strip()
            
            logger.info(f"PPT解析成功，提取文本长度: {len(extracted_text)} 字符")
            
            # 清理和格式化文本
            cleaned_text = self._clean_text(extracted_text)
            
            # 根据参数决定是否使用AI整理为标准项目需求格式
            if format_with_ai:
                logger.info("开始使用AI格式化文本为标准项目需求描述...")
                final_text = await self.format_to_requirement(cleaned_text)
            else:
                final_text = cleaned_text
            
            return {
                "text": final_text,
                "file_size": len(content),
                "filename": file.filename or "未知文件名"
            }
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"PPT文件解析失败: {str(e)}")
            raise HTTPException(
                status_code=500,
                detail=f"PPT文件解析失败: {str(e)}"
            )
        finally:
            # 清理临时文件
            if temp_file and os.path.exists(temp_file_path):
                try:
                    os.unlink(temp_file_path)
                    logger.debug(f"临时文件已删除: {temp_file_path}")
                except Exception as e:
                    logger.warning(f"删除临时文件失败: {e}")
    
    def _clean_text(self, text: str) -> str:
        """
        清理和格式化提取的文本
        
        Args:
            text: 原始文本
            
        Returns:
            清理后的文本
        """
        # 移除多余的空行
        lines = [line.strip() for line in text.split('\n')]
        lines = [line for line in lines if line]
        
        # 合并成段落
        cleaned = '\n'.join(lines)
        
        # 移除多余的空格
        import re
        cleaned = re.sub(r' +', ' ', cleaned)
        
        return cleaned
    
    async def format_to_requirement(self, raw_text: str) -> str:
        """
        使用AI将PPT原始文本格式化为标准的项目需求描述
        
        Args:
            raw_text: PPT提取的原始文本
            
        Returns:
            格式化后的标准项目需求描述
        """
        if not self.glm_service:
            logger.warning("GLM服务未初始化，返回原始文本")
            return raw_text
        
        try:
            prompt = f"""你是一个专业的项目经理，请将以下从PPT中提取的原始内容整理为标准、清晰的项目需求描述。

**原始内容：**
{raw_text}

**请按照以下格式整理输出：**

## 项目概述
[用1-2段话描述项目的背景、目标和价值]

## 功能需求
[列出主要功能模块和具体需求，使用编号列表]
1. 功能模块1
   - 子功能1
   - 子功能2
2. 功能模块2
   ...

## 技术要求
[列出技术栈、性能要求、兼容性等]
- 技术要求1
- 技术要求2

## 资源需求
[如果有提及美术资源、人力、时间等需求]
- 资源类型：具体需求

## 交付时间与里程碑
[整理时间节点和关键里程碑]
- 里程碑1：时间点 - 交付内容
- 里程碑2：时间点 - 交付内容

## 其他说明
[补充说明、注意事项等]

**注意事项：**
1. 保留原文中的所有关键信息
2. 使用清晰的标题和层级结构
3. 使用专业但易懂的语言
4. 如果某个章节在原文中没有相关内容，可以省略该章节
5. 不要添加原文中没有的内容，保持真实性
"""

            messages = [
                {"role": "system", "content": "你是一个专业的项目需求文档整理助手，擅长将零散的信息整理为结构化的需求文档。"},
                {"role": "user", "content": prompt}
            ]
            
            formatted_text = await self.glm_service.chat_completion(
                messages=messages,
                temperature=0.3,  # 低温度保证输出更稳定
                max_tokens=3000
            )
            
            logger.info(f"文本格式化成功，原始长度: {len(raw_text)}, 格式化后长度: {len(formatted_text)}")
            return formatted_text
            
        except Exception as e:
            logger.error(f"文本格式化失败: {str(e)}，返回原始文本")
            return raw_text


# 单例模式
pptx_parser_service = PPTXParserService()
