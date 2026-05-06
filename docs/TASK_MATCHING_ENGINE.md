# 任务-成员智能匹配引擎 - 实现文档

## 📋 模块概述

本模块是系统的核心算法引擎，实现了基于多维度评分的任务-成员智能匹配功能。通过综合考虑技能匹配、历史效率、负载均衡和成长性等因素，为每个任务推荐最合适的执行者。

**开发时间**: 2026年4月24日  
**技术栈**: Python + FastAPI + NumPy + React + TypeScript

---

## 🎯 核心功能

### 1. 智能匹配算法

**输入**: 
- 任务对象（包含所需技能、预估工时、优先级）

**输出**:
- 成员匹配度排序列表（Top N）
- 每个成员附带：
  - 综合评分（0-100）
  - 四维评分明细
  - 推荐理由（自然语言）
  - 当前负载状态

### 2. 多维度评分体系

| 维度 | 权重 | 评分范围 | 计算方法 |
|------|------|----------|----------|
| **技能匹配** | 40% | 0-100 | 基于游戏开发6维度技能的加权平均 |
| **历史效率** | 30% | 0-100 | (1 - 延迟率) × 100 + 质量评分 |
| **负载均衡** | 20% | 0-100 | (1 - 负载率) × 100，>80%扣分 |
| **成长性奖励** | 10% | 0-100 | 学习意愿 + 技能提升空间 |

### 3. 自动任务分配

- 创建任务分配记录（TaskAssignment）
- 更新成员负载（current_workload_hours）
- 更新任务状态（assigned）
- 增加成员的进行中任务计数

---

## 🧮 算法详细设计

### 1. 技能匹配分数计算

```python
def _calculate_skill_match_score(member, task):
    """
    技能匹配算法（基于游戏开发6维度技能）
    
    步骤：
    1. 提取任务的必备技能和可选技能
    2. 获取成员对应的技能评分
    3. 计算加权平均：必备技能70% + 可选技能30%
    """
    required_skills = task.required_skills.get("required", [])
    optional_skills = task.required_skills.get("optional", [])
    
    # 技能映射表
    skill_mapping = {
        "综合经验": member.comprehensive_experience,
        "模型制作": member.model_making,
        "氛围控制": member.atmosphere_control,
        "引擎基础": member.engine_foundation,
        "业务功能": member.business_function,
        "AI能力": member.ai_capability
    }
    
    # 计算必备技能平均分
    required_avg = AVG([skill_mapping[skill] for skill in required_skills])
    
    # 计算可选技能平均分
    optional_avg = AVG([skill_mapping[skill] for skill in optional_skills])
    
    # 综合评分
    skill_score = 0.7 * required_avg + 0.3 * optional_avg
    
    return min(skill_score, 100)
```

**示例**：
- 任务需求：必备技能["引擎基础", "业务功能"]，可选技能["AI能力"]
- 成员A：引擎基础90分、业务功能85分、AI能力70分
- 计算：(0.7 × (90+85)/2) + (0.3 × 70) = 82.25分

---

### 2. 历史效率分数计算

```python
def _calculate_efficiency_score(member_id, required_skills):
    """
    历史效率算法
    
    公式：
    延迟率 = (实际工时 - 预估工时) / 预估工时
    效率分 = (1 - 延迟率) × 100 × 0.6 + 平均质量评分 × 0.4
    """
    # 查询成员历史完成的任务
    history_records = TaskAssignment.query.filter(
        member_id=member_id,
        status="completed"
    ).all()
    
    if not history_records:
        return 60.0  # 无历史记录，返回中等分数
    
    # 计算延迟率
    total_estimated = SUM(task.estimated_hours)
    total_actual = SUM(task.actual_hours)
    delay_ratio = (total_actual - total_estimated) / total_estimated
    
    # 查询历史质量评分
    quality_scores = PerformanceRecord.query.filter(
        member_id=member_id
    ).values(efficiency_score)
    avg_quality = AVG(quality_scores)
    
    # 综合计算
    efficiency_score = (1 - delay_ratio) * 100 * 0.6 + avg_quality * 0.4
    
    return min(max(efficiency_score, 0), 100)
```

**示例**：
- 成员B历史10个任务：预估100小时，实际90小时
- 延迟率：(90-100)/100 = -0.1（提前完成）
- 效率分：(1-(-0.1)) × 100 × 0.6 = 66分
- 若平均质量评分85分，则：66 + 85×0.4 = 100分

---

### 3. 负载均衡分数计算

```python
def _calculate_workload_score(member):
    """
    负载均衡算法（分段计分）
    
    规则：
    - 负载率 ≤ 50%: 100分（最优）
    - 50% < 负载率 ≤ 80%: 线性递减到60分
    - 80% < 负载率 ≤ 95%: 惩罚区，降至20分
    - 负载率 > 95%: 0分（拒绝分配）
    """
    workload_rate = member.current_workload / member.max_workload
    
    if workload_rate <= 0.5:
        return 100.0
    elif workload_rate <= 0.8:
        return 100 - (workload_rate - 0.5) / 0.3 * 40
    elif workload_rate <= 0.95:
        return 60 - (workload_rate - 0.8) / 0.15 * 40
    else:
        return 0.0
```

**负载分数曲线**：
```
100 ┤█████████████████
    │                ╲
 60 ┤                 ╲╲╲╲╲
    │                      ╲╲╲╲╲
 20 ┤                           ╲╲
    │                             ╲
  0 ┤                              █
    └─────────────────────────────────
    0%   50%   80%      95%   100%
```

---

### 4. 成长性奖励分数计算

```python
def _calculate_growth_score(member, task):
    """
    成长性奖励算法
    
    逻辑：
    1. 检查成员角色标签（team_role）是否包含"学习"、"成长"等关键词
    2. 检查任务所需技能中，成员评分在40-70之间（有提升空间）
    3. 根据意愿+空间组合给分
    """
    growth_keywords = ["学习", "成长", "培养", "新人", "junior"]
    
    # 检查学习意愿
    has_growth_intention = any(
        keyword in member.team_role.lower() 
        for keyword in growth_keywords
    )
    
    # 检查技能成长空间
    has_growth_space = any(
        40 <= get_skill_score(member, skill) <= 70
        for skill in task.required_skills.get("required", [])
    )
    
    # 评分矩阵
    if has_growth_intention and has_growth_space:
        return 85.0  # 有意愿且适合成长
    elif has_growth_space:
        return 65.0  # 有成长空间
    elif has_growth_intention:
        return 70.0  # 有学习意愿
    else:
        return 50.0  # 默认
```

---

### 5. 综合评分公式

```python
total_score = (
    0.40 × skill_match_score +      # 技能匹配 40%
    0.30 × efficiency_score +        # 历史效率 30%
    0.20 × workload_score +          # 负载均衡 20%
    0.10 × growth_score              # 成长性 10%
)
```

**评分等级划分**：
- **S级（≥85分）**: 强烈推荐，优先分配
- **A级（75-84分）**: 推荐，适合承接
- **B级（60-74分）**: 可选，合格候选人
- **C级（<60分）**: 备选，需谨慎考虑

---

## 📝 推荐理由生成模板

### 模板1：高分推荐（总分≥80）

```
{name}在{主要技能}方面表现优秀（匹配度{skill_score}分），
已完成{completed_tasks}个任务且交付效率高（历史效率{efficiency_score}分），
当前负载{workload_percent}%，强烈推荐优先分配。
```

**示例**：
> 张三在引擎基础、业务功能方面表现优秀（匹配度92分），已完成15个任务且交付效率高（历史效率88分），当前负载45%，强烈推荐优先分配。

---

### 模板2：中等推荐（60≤总分<80）

```
{name}具备{主要技能}能力（技能{skill_score}分），
已完成{completed_tasks}个类似任务，历史效率{efficiency_score}分，
当前负载{workload_percent}%，适合承接此任务。
```

**示例**：
> 李四具备业务功能能力（技能75分），已完成8个类似任务，历史效率72分，当前负载60%，适合承接此任务。

---

### 模板3：成长型推荐（growth_score>70）

```
{name}在{主要技能}方面有一定基础（{skill_score}分），
表达了对该领域的学习意愿，当前负载{workload_percent}%，
可作为培养型分配考虑，有助于团队梯队建设。
```

**示例**：
> 王五在AI能力方面有一定基础（65分），表达了对该领域的学习意愿，当前负载35%，可作为培养型分配考虑，有助于团队梯队建设。

---

### 模板4：负载警告（workload_rate>80%）

```
{name}技能匹配度{skill_score}分，但当前负载已达{workload_percent}%，
建议优先考虑其他成员或调整工期，避免影响交付质量。
```

**示例**：
> 赵六技能匹配度82分，但当前负载已达85%，建议优先考虑其他成员或调整工期，避免影响交付质量。

---

## 🔌 API接口文档

### 1. 推荐成员接口

**接口**: `GET /api/v1/tasks/{task_id}/recommend`

**参数**:
- `task_id` (路径参数): 任务ID
- `top_n` (查询参数): 返回候选人数量，默认5，范围1-20
- `include_overloaded` (查询参数): 是否包含负载>95%的成员，默认false

**请求示例**:
```bash
GET /api/v1/tasks/1001/recommend?top_n=5&include_overloaded=false
```

**响应示例**:
```json
{
  "task_id": 1001,
  "task_title": "角色控制器开发",
  "estimated_hours": 8.0,
  "required_skills": {
    "required": ["引擎基础", "业务功能"],
    "optional": ["AI能力"]
  },
  "recommendations": [
    {
      "member_id": 5,
      "member_name": "张三",
      "department": "游戏开发部",
      "position": "Unity高级工程师",
      "total_score": 87.5,
      "score_breakdown": {
        "skill_match": 92.0,
        "efficiency": 88.0,
        "workload": 85.0,
        "growth": 70.0
      },
      "current_workload": 72.5,
      "workload_rate": 45.3,
      "tasks_completed": 15,
      "recommendation_reason": "张三在引擎基础、业务功能方面表现优秀（匹配度92分），已完成15个任务且交付效率高（历史效率88分），当前负载45.3%，强烈推荐优先分配。",
      "is_overloaded": false
    }
    // ... 更多候选人
  ],
  "total_candidates": 5
}
```

---

### 2. 分配任务接口

**接口**: `POST /api/v1/tasks/assign`

**请求体**:
```json
{
  "task_id": 1001,
  "member_id": 5,
  "assigned_by": 1,
  "match_score": 87.5
}
```

**响应示例**:
```json
{
  "assignment_id": 2001,
  "task_id": 1001,
  "task_title": "角色控制器开发",
  "member_id": 5,
  "member_name": "张三",
  "estimated_hours": 8.0,
  "new_workload": 80.5,
  "workload_rate": 50.3,
  "assigned_at": "2026-04-24T15:30:00",
  "status": "success",
  "message": "任务已成功分配给张三"
}
```

---

### 3. 获取任务详情接口

**接口**: `GET /api/v1/tasks/{task_id}`

**响应示例**:
```json
{
  "id": 1001,
  "title": "角色控制器开发",
  "description": "实现角色移动、跳跃、物理碰撞检测...",
  "required_skills": {
    "required": ["引擎基础", "业务功能"],
    "optional": ["AI能力"]
  },
  "status": "unassigned",
  "estimated_hours": 8.0,
  "actual_hours": null,
  "priority": 1,
  "deadline": "2026-04-25",
  "project_id": 101,
  "created_at": "2026-04-24T10:00:00"
}
```

---

### 4. 获取任务列表接口

**接口**: `GET /api/v1/tasks/`

**参数**:
- `skip`: 跳过数量（分页），默认0
- `limit`: 限制数量，默认20，范围1-100
- `status_filter`: 状态筛选（unassigned, assigned, in_progress, completed）
- `project_id`: 项目ID筛选

**请求示例**:
```bash
GET /api/v1/tasks/?status_filter=unassigned&limit=10
```

---

## 🎨 前端界面实现

### 页面组件: `TaskAllocation.tsx`

**功能模块**：

1. **任务列表表格**
   - 显示任务标题、状态、优先级、工时、所需技能
   - 支持状态筛选（未分配、已分配、进行中、已完成）
   - "推荐成员"按钮（仅未分配任务可用）

2. **成员推荐Modal**
   - 任务信息展示（工时、优先级、技能要求）
   - 推荐成员卡片列表（按匹配度排序）
   - 每张卡片包含：
     - 成员基本信息（姓名、部门、职位）
     - 综合评分（大号显示）
     - 四维评分进度条（技能、效率、负载、成长）
     - 负载统计（当前负载、负载率、已完成任务数）
     - 推荐理由（Alert组件）
   - 点击选中成员（蓝色边框高亮）
   - "确认分配"按钮

3. **交互特性**
   - 负载>80%的成员显示"负载高"徽章
   - 总分≥80的推荐显示为成功状态（绿色）
   - 负载过高的推荐显示为警告状态（橙色）
   - 分配成功后弹出确认框并刷新列表

---

## 🧪 测试场景

### 场景1：高技能匹配成员推荐

**任务**: 角色控制器开发（引擎基础+业务功能）  
**成员A**: 引擎基础90分，业务功能85分，负载45%，已完成15个任务  
**预期**: 技能分92分，总分≥85分，推荐排名第一

### 场景2：负载均衡优先

**成员B**: 技能85分，负载30%  
**成员C**: 技能90分，负载85%  
**预期**: 成员B排名更高（负载惩罚生效）

### 场景3：成长型推荐

**任务**: AI寻路系统（AI能力）  
**成员D**: AI能力65分，team_role="培养对象"，负载40%  
**预期**: 成长分85分，推荐理由包含"培养型分配"

### 场景4：负载拒绝

**成员E**: 技能95分，负载98%  
**预期**: 不出现在推荐列表（被过滤）

---

## 📊 性能指标

- **推荐计算时间**: <500ms（15个候选人）
- **数据库查询次数**: 3次（任务、成员列表、历史记录）
- **API响应时间**: <1秒
- **前端渲染时间**: <300ms

---

## 🔍 算法优化建议

1. **缓存历史效率数据**: 定期预计算每个成员的效率分数，避免实时查询
2. **向量化计算**: 使用NumPy批量处理多个候选人的评分
3. **异步推荐**: 对于大规模团队（>50人），使用后台队列处理
4. **学习优化**: 收集分配结果反馈，使用机器学习微调权重
5. **协同过滤**: 参考"相似任务"的成功分配案例

---

## 📝 扩展功能规划

1. **团队协作推荐**: 推荐最佳搭档组合（2-3人小组）
2. **时间窗口优化**: 考虑成员的空闲时段和任务紧急度
3. **技能培养路径**: 为成长型分配生成技能提升建议
4. **负载预测**: 基于历史数据预测未来2周的负载趋势
5. **智能排期**: 自动生成项目的最优任务分配时间表

---

## 👥 联系方式

如有问题或建议，请联系项目团队。

**开发完成时间**: 2026年4月24日  
**总代码量**: 约1500行（后端1000 + 前端500）
