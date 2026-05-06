# API 接口文档

## 基础信息

- **Base URL**: `http://localhost:8000/api/v1`
- **认证方式**: JWT Token（后续版本）
- **数据格式**: JSON

---

## 📁 1. 成员管理模块

### 1.1 获取成员列表

**接口**: `GET /members`

**参数**:
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| skip | int | 否 | 跳过记录数，默认 0 |
| limit | int | 否 | 返回记录数，默认 20 |
| status_filter | string | 否 | 状态筛选（active/inactive） |
| department | string | 否 | 部门筛选 |

**响应示例**:
```json
[
  {
    "id": 1,
    "name": "张三",
    "email": "zhangsan@example.com",
    "department": "研发部",
    "position": "高级工程师",
    "status": "active",
    "join_date": "2024-01-01",
    "current_workload_hours": 25.5,
    "max_workload_hours": 40.0,
    "workload_percentage": 63.75,
    "created_at": "2024-01-01T10:00:00"
  }
]
```

### 1.2 获取成员详情

**接口**: `GET /members/{member_id}`

**响应示例**:
```json
{
  "id": 1,
  "name": "张三",
  "email": "zhangsan@example.com",
  "skills": [
    {
      "id": 1,
      "skill_id": 1,
      "skill_name": "Python",
      "proficiency_score": 85,
      "last_used_date": "2024-03-01",
      "created_at": "2024-01-01T10:00:00"
    }
  ],
  "average_performance_score": 88.5
}
```

### 1.3 创建成员

**接口**: `POST /members`

**请求体**:
```json
{
  "name": "李四",
  "email": "lisi@example.com",
  "department": "研发部",
  "position": "工程师",
  "skills": [
    {
      "skill_id": 1,
      "proficiency_score": 75
    }
  ],
  "max_workload_hours": 40.0
}
```

**响应**: 同 1.1

### 1.4 更新成员信息

**接口**: `PATCH /members/{member_id}`

**请求体**:
```json
{
  "department": "技术部",
  "position": "高级工程师"
}
```

### 1.5 删除成员（软删除）

**接口**: `DELETE /members/{member_id}`

**响应**: 204 No Content

---

## 📝 2. 技能管理

### 2.1 获取技能列表

**接口**: `GET /members/skills`

**参数**:
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| category | string | 否 | 技能分类筛选 |

**响应示例**:
```json
[
  {
    "id": 1,
    "name": "Python",
    "category": "技术",
    "description": "后端开发语言",
    "created_at": "2024-01-01T10:00:00"
  }
]
```

### 2.2 创建技能

**接口**: `POST /members/skills`

**请求体**:
```json
{
  "name": "Go",
  "category": "技术",
  "description": "高性能后端语言"
}
```

### 2.3 为成员添加技能

**接口**: `POST /members/{member_id}/skills`

**请求体**:
```json
{
  "skill_id": 2,
  "proficiency_score": 80,
  "certification": "Go语言认证"
}
```

---

## 🚀 3. 项目管理模块

### 3.1 获取项目列表

**接口**: `GET /projects`

**参数**:
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| skip | int | 否 | 跳过记录数 |
| limit | int | 否 | 返回记录数 |
| status_filter | string | 否 | 状态筛选 |

**响应示例**:
```json
[
  {
    "id": 1,
    "name": "电商后台系统",
    "description": "开发电商管理后台",
    "requirement_text": "需要Python后端和Vue前端开发...",
    "parsed_requirements": {
      "summary": "开发电商后台管理系统",
      "required_skills": [
        {
          "skill": "Python",
          "level": "高级",
          "priority": "high"
        }
      ],
      "estimated_duration": "6周"
    },
    "status": "planning",
    "priority": 1,
    "leader_id": null,
    "leader_name": null,
    "created_at": "2024-03-01T10:00:00"
  }
]
```

### 3.2 创建项目

**接口**: `POST /projects`

**请求体**:
```json
{
  "name": "电商后台系统",
  "description": "为公司开发电商管理后台",
  "requirement_text": "需要开发一个电商后台管理系统，包括商品管理、订单管理、用户管理等功能。技术栈要求Python后端和Vue前端。",
  "priority": 1,
  "deadline": "2024-06-01",
  "estimated_hours": 240,
  "created_by": 1
}
```

**响应**: 同 3.1（自动包含 LLM 解析后的需求）

### 3.3 更新项目

**接口**: `PATCH /projects/{project_id}`

**请求体**:
```json
{
  "status": "in_progress",
  "leader_id": 1
}
```

---

## 🎯 4. 智能推荐模块（核心功能）

### 4.1 推荐项目主导人

**接口**: `POST /projects/recommend-leader`

**请求体**:
```json
{
  "project_id": 1,
  "top_n": 3
}
```

**响应示例**:
```json
{
  "project_id": 1,
  "project_name": "电商后台系统",
  "candidates": [
    {
      "member_id": 1,
      "member_name": "张三",
      "total_score": 85.5,
      "skill_match_score": 92.3,
      "history_score": 88.0,
      "workload_score": 45.0,
      "recommendation_reason": "张三在Python和FastAPI方面有深厚积累（匹配度92%），历史项目平均评分88分，当前负载仅30%，是最佳选择。",
      "skills_matched": ["Python", "FastAPI", "Vue.js"],
      "current_workload": 30.0
    },
    {
      "member_id": 2,
      "member_name": "李四",
      "total_score": 78.2,
      "skill_match_score": 85.0,
      "history_score": 82.0,
      "workload_score": 50.0,
      "recommendation_reason": "李四的Python技能扎实（匹配度85%），历史表现良好，当前负载较低。",
      "skills_matched": ["Python", "Django"],
      "current_workload": 25.0
    }
  ],
  "algorithm_version": "v1.0"
}
```

**推荐算法说明**:
- **总分计算**: `total_score = 0.6 × skill_match + 0.3 × history + 0.1 × workload`
- **skill_match_score**: 基于向量相似度计算，范围 0-100
- **history_score**: 历史项目表现平均分，范围 0-100
- **workload_score**: `(1 - 当前负载率) × 100`，负载越低分数越高

### 4.2 分配项目主导人

**接口**: `POST /projects/{project_id}/assign-leader`

**参数**:
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| leader_id | int | 是 | 主导人ID（Query参数） |

**请求示例**:
```
POST /projects/1/assign-leader?leader_id=1
```

**响应**:
```json
{
  "message": "项目主导人已分配：张三",
  "data": {
    "project_id": 1,
    "leader_id": 1
  }
}
```

### 4.3 重新解析项目需求

**接口**: `POST /projects/{project_id}/reparse-requirements`

**用途**: 当需求文本更新后，重新调用 LLM 解析

**响应**: 返回更新后的项目对象

---

## 📊 5. 数据统计（待实现）

### 5.1 团队工作负载统计

**接口**: `GET /stats/workload`

### 5.2 技能分布统计

**接口**: `GET /stats/skills`

---

## ⚙️ 6. 系统接口

### 6.1 健康检查

**接口**: `GET /health`

**响应**:
```json
{
  "status": "healthy",
  "app_name": "智能分配系统",
  "version": "0.1.0"
}
```

---

## 🔒 7. 错误响应格式

所有错误响应遵循统一格式：

```json
{
  "detail": "错误描述信息"
}
```

**常见 HTTP 状态码**:
- **200**: 成功
- **201**: 创建成功
- **204**: 删除成功（无内容）
- **400**: 请求参数错误
- **404**: 资源不存在
- **500**: 服务器内部错误

---

## 📝 使用示例（Python）

```python
import requests

BASE_URL = "http://localhost:8000/api/v1"

# 1. 获取成员列表
response = requests.get(f"{BASE_URL}/members")
members = response.json()

# 2. 创建项目
project_data = {
    "name": "测试项目",
    "requirement_text": "需要Python和React开发者",
    "created_by": 1
}
response = requests.post(f"{BASE_URL}/projects", json=project_data)
project = response.json()

# 3. 推荐主导人
recommend_data = {
    "project_id": project["id"],
    "top_n": 3
}
response = requests.post(f"{BASE_URL}/projects/recommend-leader", json=recommend_data)
recommendations = response.json()

print(f"推荐候选人: {recommendations['candidates'][0]['member_name']}")
print(f"综合评分: {recommendations['candidates'][0]['total_score']}")
```

---

## 🧪 在线测试

访问 Swagger UI 进行交互式测试：
- **开发环境**: http://localhost:8000/api/docs
- **ReDoc 文档**: http://localhost:8000/api/redoc

---

## 📌 注意事项

1. **向量生成**: 创建成员和技能时会自动生成 Embedding 向量
2. **异步处理**: 推荐接口可能需要 2-5 秒处理时间（调用 LLM）
3. **API 限流**: 生产环境建议配置限流策略
4. **缓存策略**: 推荐结果可缓存 5-10 分钟

---

更新时间: 2026-04-23
