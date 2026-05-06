# 成员技能画像系统 - 实现文档

## 📋 模块概述

本模块实现了基于 **ChromaDB 向量数据库** 的成员技能画像系统，支持：
- ✅ 游戏开发专业技能维度评分
- ✅ 技能向量化存储和检索
- ✅ 任务完成时自动更新画像
- ✅ 基于需求的智能成员匹配

---

## 🏗️ 架构设计

### 数据存储架构

```
PostgreSQL（业务数据）
├── members 表（成员基础信息 + 游戏技能评分 + 统计数据）
├── skills 表（硬技能标签库）
├── member_skills 表（成员-技能关联）
└── ...

ChromaDB（向量数据）
└── member_skills 集合（成员技能画像向量）
    ├── Vector ID: member_{id}
    ├── Embedding: 1536维向量
    ├── Document: 技能画像文本描述
    └── Metadata: 成员基本信息
```

### 技术栈

- **向量数据库**: ChromaDB（本地持久化模式）
- **Embedding 模型**: OpenAI text-embedding-3-small（1536维）
- **向量相似度**: 余弦距离
- **后端框架**: FastAPI + SQLAlchemy
- **前端框架**: React + TypeScript

---

## 📊 成员数据模型

### 1. 基础信息（已有）
- `id`, `name`, `email`, `department`, `position`, `status`, `join_date`

### 2. 游戏开发技能评分（新增，0-100分）
| 字段 | 中文名称 | 默认值 |
|------|---------|--------|
| `comprehensive_experience` | 综合经验 | 50 |
| `model_making` | 模型制作 | 50 |
| `atmosphere_control` | 氛围把控 | 50 |
| `engine_foundation` | 引擎基础 | 50 |
| `business_function` | 业务功能 | 50 |
| `ai_capability` | AI能力 | 50 |

### 3. 性格/角色标签（新增）
- `personality_type`: 性格类型（如 INTP）
- `team_role`: 团队角色（技术专家/协调者/执行者等）

### 4. 任务统计（新增）
- `total_tasks_completed`: 历史完成任务数
- `average_quality_score`: 平均质量评分
- `average_completion_time_ratio`: 平均完成时间比率
- `current_task_count`: 当前任务数量
- `task_capacity`: 任务容量上限

### 5. 负载信息（已有）
- `current_workload_hours`: 当前工作时长
- `max_workload_hours`: 最大工作时长

### 6. ChromaDB 关联（新增）
- `chroma_vector_id`: ChromaDB 中的向量 ID

---

## 🔄 数据库迁移

### 执行迁移脚本

```bash
cd database/migrations
psql -U your_username -d allocation_system -f 001_add_member_profile_fields.sql
```

### 迁移内容
- 添加 6 个游戏技能评分字段
- 添加性格/角色标签字段
- 添加任务统计字段
- 添加 ChromaDB 向量 ID 字段
- 创建相关索引

---

## 🤖 技能画像向量化方案

### 向量生成策略

```python
# 技能画像文本示例
"""
成员：张三
硬技能：Python高级(85分), Unity中级(75分), Blender中级(70分)
游戏开发技能：综合经验优秀(85分), 模型制作优秀(80分), 氛围把控良好(70分), 
           引擎基础优秀(82分), 业务功能良好(75分), AI能力优秀(88分)
性格特质：性格类型INTP, 团队角色技术专家
历史表现：完成45个任务，平均质量87.5分，按时完成率95%
当前状态：负载75%(30.0h/40.0h)，3个任务进行中
"""
```

### 向量生成流程

```
1. 查询成员数据（硬技能 + 游戏技能 + 统计数据 + 负载）
2. 构建技能画像文本
3. 调用 OpenAI Embedding API 生成向量
4. 存储到 ChromaDB
   - ID: member_{member_id}
   - Vector: 1536维向量
   - Document: 技能画像文本
   - Metadata: name, department, position
5. 保存向量ID到 PostgreSQL
```

---

## 🔧 API 接口说明

### 1. 创建成员（增强版）

**接口**: `POST /api/v1/members`

**请求体**:
```json
{
  "name": "张三",
  "email": "zhangsan@game.com",
  "department": "游戏研发部",
  "position": "高级工程师",
  "skills": [
    {"skill_id": 1, "proficiency_score": 85}
  ],
  "comprehensive_experience": 85,
  "model_making": 80,
  "atmosphere_control": 70,
  "engine_foundation": 82,
  "business_function": 75,
  "ai_capability": 88,
  "personality_type": "INTP",
  "team_role": "技术专家",
  "task_capacity": 5
}
```

### 2. 更新技能画像向量

**接口**: `POST /api/v1/members/{member_id}/update-profile-vector`

**功能**: 手动触发成员技能画像向量更新（同步到 ChromaDB）

**使用场景**:
- 成员信息变更后
- 技能更新后
- 定期批量同步

**响应**:
```json
{
  "message": "技能画像向量更新成功",
  "vector_id": "member_1",
  "profile_text": "成员：张三\n硬技能：..."
}
```

### 3. 任务完成时自动更新画像 ⭐

**接口**: `POST /api/v1/members/task-completion-update`

**功能**: 任务完成后自动更新成员技能评分、统计数据和向量

**请求体**:
```json
{
  "member_id": 1,
  "task_id": 101,
  "quality_score": 92,
  "estimated_hours": 40.0,
  "actual_hours": 38.5,
  "task_skills": ["Python", "Unity", "Blender"]
}
```

**自动更新内容**:
1. **任务统计**:
   - `total_tasks_completed` += 1
   - 更新 `average_quality_score` 和 `average_completion_time_ratio`

2. **游戏技能调整**:
   - 高质量完成（>=90分）→ 综合经验+2，AI能力+1
   - 提前完成（<0.9倍预估）→ 引擎基础+2，业务功能+1
   - 按时高质（0.9-1.1倍 + >=80分）→ 多维度+1
   - 超时严重（>1.3倍）→ 引擎基础-1，业务功能-1
   - 质量差（<60分）→ 综合经验-1

3. **硬技能调整**:
   - 根据 `task_skills` 更新相关硬技能熟练度
   - 高质量（>=90分）→ +2分
   - 良好（>=80分）→ +1分
   - 质量差（<60分）→ -1分

4. **负载调整**:
   - `current_workload_hours` -= `actual_hours`
   - `current_task_count` -= 1

5. **向量更新**:
   - 重新生成技能画像文本
   - 更新 ChromaDB 向量

### 4. 手动更新游戏技能

**接口**: `PATCH /api/v1/members/{member_id}/game-skills`

**功能**: 手动调整成员的游戏开发技能评分

**请求体**:
```json
{
  "comprehensive_experience": 90,
  "ai_capability": 92,
  "personality_type": "INTJ",
  "team_role": "架构师"
}
```

### 5. 基于需求搜索成员 ⭐

**接口**: `POST /api/v1/members/search-by-requirement`

**功能**: 根据需求描述使用 ChromaDB 向量检索匹配成员

**请求参数**:
- `requirement`: 需求描述文本
- `top_k`: 返回前 K 个结果（默认 10）

**示例**:
```bash
POST /api/v1/members/search-by-requirement?requirement=需要熟悉Unity和Blender的3D建模专家&top_k=5
```

**响应**:
```json
{
  "query": "需要熟悉Unity和Blender的3D建模专家",
  "total_results": 5,
  "members": [
    {
      "member": {
        "id": 1,
        "name": "张三",
        "model_making": 85,
        "engine_foundation": 82,
        ...
      },
      "similarity_score": 92.5,
      "match_reason": "技能向量相似度 92.50%"
    }
  ]
}
```

### 6. 获取 ChromaDB 统计

**接口**: `GET /api/v1/members/chroma/stats`

**响应**:
```json
{
  "collection_name": "member_skills",
  "total_vectors": 15,
  "status": "active"
}
```

---

## 🚀 部署与使用

### 1. 安装 ChromaDB

```bash
pip install chromadb==0.4.22
```

### 2. 更新环境变量

在 `.env` 文件中添加：
```env
# ChromaDB 配置
CHROMA_HOST=localhost
CHROMA_PORT=8000
CHROMA_COLLECTION_NAME=member_skills
```

### 3. 执行数据库迁移

```bash
psql -d allocation_system -f database/migrations/001_add_member_profile_fields.sql
```

### 4. 启动服务

```bash
cd backend
python -m uvicorn app.main:app --reload
```

### 5. 初始化数据

**创建成员并自动生成向量**:
```python
import requests

# 创建成员
response = requests.post("http://localhost:8000/api/v1/members", json={
    "name": "李四",
    "email": "lisi@game.com",
    "comprehensive_experience": 75,
    "model_making": 80,
    "ai_capability": 70
})
member_id = response.json()["id"]

# 触发向量更新
requests.post(f"http://localhost:8000/api/v1/members/{member_id}/update-profile-vector")
```

---

## 📝 使用示例

### 场景 1: 任务完成后自动更新画像

```python
import requests

# 任务完成
update_data = {
    "member_id": 1,
    "task_id": 101,
    "quality_score": 92,  # 高质量完成
    "estimated_hours": 40.0,
    "actual_hours": 38.5,  # 提前完成
    "task_skills": ["Unity", "Blender"]
}

response = requests.post(
    "http://localhost:8000/api/v1/members/task-completion-update",
    json=update_data
)

# 自动更新结果
# - 综合经验 +2
# - AI能力 +1
# - 引擎基础 +2
# - 业务功能 +1
# - Unity、Blender 技能熟练度 +2
# - 负载减少 38.5h
# - 向量已更新
```

### 场景 2: 搜索匹配成员

```python
# 搜索熟悉3D建模的成员
response = requests.post(
    "http://localhost:8000/api/v1/members/search-by-requirement",
    params={
        "requirement": "需要熟悉Unity和Blender的3D建模专家，有丰富的模型制作经验",
        "top_k": 5
    }
)

results = response.json()
for member_result in results["members"]:
    print(f"{member_result['member']['name']}: "
          f"相似度 {member_result['similarity_score']}%")
```

### 场景 3: 前端React组件示例

```typescript
// 搜索成员组件
import { useState } from 'react'
import { memberApi } from '@/services/api'
import type { RequirementSearchResponse } from '@/types/member'

export function MemberSearch() {
  const [requirement, setRequirement] = useState('')
  const [results, setResults] = useState<RequirementSearchResponse | null>(null)

  const handleSearch = async () => {
    const data = await memberApi.searchByRequirement(requirement, 10)
    setResults(data)
  }

  return (
    <div>
      <input
        value={requirement}
        onChange={(e) => setRequirement(e.target.value)}
        placeholder="输入需求描述..."
      />
      <button onClick={handleSearch}>搜索匹配成员</button>

      {results && (
        <div>
          {results.members.map((result) => (
            <div key={result.member.id}>
              <h3>{result.member.name}</h3>
              <p>相似度: {result.similarity_score}%</p>
              <p>综合经验: {result.member.comprehensive_experience}</p>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
```

---

## 🔍 技术细节

### ChromaDB 配置

```python
# 本地持久化模式（默认）
client = chromadb.Client(Settings(
    chroma_db_impl="duckdb+parquet",
    persist_directory="./chroma_data"  # 数据持久化目录
))

# 获取或创建集合
collection = client.get_or_create_collection(
    name="member_skills",
    metadata={"description": "成员技能画像向量"}
)
```

### 向量插入/更新

```python
# Upsert (插入或更新)
collection.upsert(
    ids=["member_1"],
    embeddings=[[0.1, 0.2, ..., 0.5]],  # 1536维向量
    metadatas=[{"name": "张三", "department": "研发部"}],
    documents=["成员：张三\n硬技能：..."]
)
```

### 向量检索

```python
# 相似度检索
results = collection.query(
    query_embeddings=[[0.1, 0.2, ..., 0.5]],  # 查询向量
    n_results=10,  # Top 10
    where={"department": "研发部"}  # 元数据筛选（可选）
)
```

---

## 📊 性能指标

- **向量生成时间**: 约 200-500ms（OpenAI API）
- **向量检索时间**: < 50ms（本地 ChromaDB）
- **画像更新时间**: 约 1-2秒（包含向量生成）
- **存储占用**: 约 6KB/成员（1536维向量 + 元数据）

---

## 🔄 后续优化方向

1. **批量向量更新**: 支持批量同步成员向量
2. **向量缓存**: Redis 缓存频繁查询的向量结果
3. **向量维度优化**: 尝试降维至 768 或 512 维提升性能
4. **自定义 Embedding**: 训练游戏开发领域的专用 Embedding 模型
5. **A/B 测试**: 对比不同向量生成策略的效果

---

## 🎉 完成状态

✅ 成员数据模型扩展  
✅ ChromaDB 集成  
✅ 向量生成和检索服务  
✅ 技能画像自动更新机制  
✅ API 接口完整实现  
✅ TypeScript 类型定义  
✅ 数据库迁移脚本  
✅ 文档完善  

---

**模块开发完成！🚀**  
现在可以开始测试和集成到前端界面。
