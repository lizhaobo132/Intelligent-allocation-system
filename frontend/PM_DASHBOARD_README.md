# 项目经理可视化看板 - 使用文档

## 📋 功能概览

已实现三大核心功能模块：

### 1. 团队负载热力图 (`TeamLoadHeatmap`)
- 实时展示所有成员的工作负载状况
- 三色预警系统：绿色（空闲）、黄色（繁忙）、红色（超载）
- 显示任务数、工时、负载百分比等关键指标

### 2. 项目任务看板 (`TaskBoard`)
- Kanban风格三列式看板：待分配、进行中、已完成
- 任务卡片展示：标题、描述、技能标签、优先级
- "智能推荐执行人"按钮，一键获取AI推荐

### 3. 成员技能画像 (`MemberProfile`)
- 六维技能雷达图：综合经验、模型制作、氛围控制等
- 任务历史时间线
- 综合表现评分（质量评分、完成效率）

## 🚀 快速开始

### 访问路由

```bash
# 项目经理工作台（整合页面）
http://localhost:3000/pm-dashboard

# 成员技能画像详情
http://localhost:3000/members/:memberId
```

### 菜单导航

启动前端后，在左侧菜单找到：
- **项目经理工作台** - 访问看板主页
- **成员管理** - 点击成员姓名可跳转详情页

## 📦 已创建的文件

### API Service层
```
src/services/pmDashboard.ts
```
封装了所有后端API调用：
- `getTeamLoad()` - 获取团队负载
- `getProjectTasks()` - 获取任务列表
- `getTaskRecommendations()` - 获取推荐成员
- `assignTaskToMember()` - 分配任务
- `getMemberProfile()` - 获取成员画像

### 核心组件
```
src/components/Dashboard/
├── TeamLoadHeatmap.tsx        # 团队负载热力图
├── TaskBoard.tsx              # 任务看板
└── TaskRecommendModal.tsx     # 推荐弹窗
```

### 页面组件
```
src/pages/
├── PMDashboard.tsx           # 项目经理工作台主页
└── MemberProfile.tsx         # 成员技能画像页
```

## 🔌 API接口对接

### 当前使用的接口：

1. **获取成员列表**
   ```
   GET /api/v1/members/
   ```

2. **获取任务列表**
   ```
   GET /api/v1/tasks/
   GET /api/v1/tasks/?project_id={id}
   ```

3. **获取任务推荐**
   ```
   POST /api/v1/tasks/{taskId}/recommend
   ```

4. **分配任务**
   ```
   POST /api/v1/tasks/{taskId}/assign
   Body: { "member_id": number }
   ```

5. **更新任务状态**
   ```
   PATCH /api/v1/tasks/{taskId}
   Body: { "status": "unassigned" | "in_progress" | "completed" }
   ```

6. **获取成员详情**
   ```
   GET /api/v1/members/{memberId}
   ```

## 🎨 组件使用示例

### 1. 在任意页面中使用团队负载热力图

```tsx
import TeamLoadHeatmap from '../components/Dashboard/TeamLoadHeatmap';

function MyPage() {
  return (
    <div>
      <TeamLoadHeatmap />
    </div>
  );
}
```

### 2. 在任意页面中使用任务看板

```tsx
import TaskBoard from '../components/Dashboard/TaskBoard';

function MyPage() {
  return (
    <div>
      {/* 显示所有任务 */}
      <TaskBoard />
      
      {/* 或者只显示特定项目的任务 */}
      <TaskBoard projectId={123} />
    </div>
  );
}
```

### 3. 跳转到成员详情页

```tsx
import { useNavigate } from 'react-router-dom';

function MyComponent() {
  const navigate = useNavigate();
  
  const handleViewProfile = (memberId: number) => {
    navigate(`/members/${memberId}`);
  };
  
  return (
    <button onClick={() => handleViewProfile(1)}>
      查看成员画像
    </button>
  );
}
```

## 🎯 核心功能演示

### 推荐流程：

1. 在任务看板中，未分配的任务卡片会显示"智能推荐执行人"按钮
2. 点击按钮，弹出推荐弹窗
3. 弹窗展示前3位推荐成员，包括：
   - 综合匹配度分数
   - 技能匹配、历史表现、负载得分
   - 当前负载百分比
   - 匹配技能标签
   - AI生成的推荐理由
4. 点击"立即分配"或"分配给此人"完成分配

### 负载监控：

- 负载率 ≤70%：绿色卡片，状态"空闲"
- 负载率 70-90%：黄色卡片，状态"繁忙"
- 负载率 >90%：红色卡片，状态"超载"

## 🛠️ 自定义和扩展

### 修改颜色主题

在组件内修改 `getLoadColor` 函数：

```tsx
const getLoadColor = (percentage: number): string => {
  if (percentage > 90) return '#ff4d4f'; // 红色
  if (percentage > 70) return '#faad14'; // 黄色
  return '#52c41a'; // 绿色
};
```

### 调整推荐成员数量

在 `TaskRecommendModal.tsx` 中：

```tsx
// 当前显示前3位，可修改为5位
setRecommendations(data.slice(0, 5));
```

### 添加更多技能维度

在 `MemberProfile.tsx` 的 `radarData` 中添加：

```tsx
const radarData = [
  { skill: '综合经验', value: profile.skills.comprehensive_experience },
  // ... 添加更多技能维度
  { skill: '新技能', value: profile.skills.new_skill },
];
```

## ⚡ 性能优化建议

1. **使用React Query缓存**：
   ```tsx
   import { useQuery } from '@tanstack/react-query';
   
   const { data } = useQuery({
     queryKey: ['teamLoad'],
     queryFn: getTeamLoad,
     staleTime: 30000, // 30秒缓存
   });
   ```

2. **虚拟滚动**：任务列表数量大时使用 `react-window`

3. **懒加载**：使用 React.lazy() 按需加载组件

## 📱 响应式设计

所有组件已适配不同屏幕尺寸：
- 团队负载热力图使用 Grid 自动换行
- 任务看板在小屏幕下单列显示
- 成员画像在移动端切换为单列布局

## 🐛 常见问题

### Q: 推荐弹窗加载失败
**A:** 检查后端接口 `/api/v1/tasks/{taskId}/recommend` 是否正常返回数据

### Q: 团队负载数据不显示
**A:** 确认后端 `/api/v1/members/` 接口返回包含 `workload_percentage` 字段

### Q: 雷达图不显示
**A:** 检查成员的技能数据是否包含所需的6个维度

## 📞 技术支持

如遇问题，请检查：
1. 浏览器控制台是否有错误信息
2. Network标签查看API请求状态
3. 后端服务是否正常运行（http://127.0.0.1:8000）

---

**版本**: 1.0.0  
**创建日期**: 2026-04-28  
**技术栈**: React 18 + Ant Design 5 + Recharts + TypeScript
