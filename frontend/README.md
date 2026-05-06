# 智能分配系统 - 前端

基于 React + TypeScript + Vite + Ant Design 构建的现代化前端应用。

## 📦 技术栈

- **React 18** - UI 框架
- **TypeScript** - 类型安全
- **Vite** - 构建工具
- **Ant Design 5** - UI 组件库
- **React Router 6** - 路由管理
- **React Query** - 数据获取和缓存
- **Zustand** - 状态管理
- **Axios** - HTTP 客户端
- **Recharts** - 数据可视化

## 📂 目录结构

```
frontend/
├── src/
│   ├── components/       # 可复用组件
│   │   ├── Layout/      # 布局组件
│   │   ├── Member/      # 成员相关组件
│   │   └── Project/     # 项目相关组件
│   ├── pages/           # 页面组件
│   │   ├── Dashboard.tsx          # 仪表盘
│   │   ├── MemberManagement.tsx   # 成员管理
│   │   ├── ProjectList.tsx        # 项目列表
│   │   ├── ProjectCreate.tsx      # 创建项目
│   │   └── TaskAllocation.tsx     # 任务分配
│   ├── services/        # API 服务
│   │   └── api.ts
│   ├── stores/          # 状态管理
│   ├── types/           # TypeScript 类型定义
│   ├── utils/           # 工具函数
│   ├── App.tsx          # 根组件
│   └── main.tsx         # 入口文件
├── public/              # 静态资源
├── index.html
├── package.json
├── tsconfig.json
└── vite.config.ts
```

## 🚀 快速开始

### 1. 安装依赖

```bash
cd frontend
npm install
# 或使用 pnpm
pnpm install
```

### 2. 启动开发服务器

```bash
npm run dev
```

访问 http://localhost:3000

### 3. 构建生产版本

```bash
npm run build
```

构建产物在 `dist/` 目录

## 🎯 核心功能页面

### 1. 成员管理 (`/members`)
- 成员列表展示（表格）
- 添加/编辑成员信息
- 技能标签管理
- 技能熟练度评分

### 2. 项目创建 (`/projects/create`)
- 项目基本信息录入
- 需求文本输入（自动调用 LLM 解析）
- 展示解析后的技能需求
- 主导人推荐（调用后端推荐接口）
- 推荐结果可视化展示

### 3. 项目列表 (`/projects`)
- 项目列表（卡片或表格）
- 项目状态筛选
- 查看项目详情

### 4. 任务分配 (`/tasks`)
- 任务列表
- 智能推荐执行者
- 工作负载可视化

### 5. 仪表盘 (`/`)
- 团队成员工作负载统计
- 项目进度概览
- 技能分布雷达图

## 🔌 API 集成

所有 API 请求通过 `src/services/api.ts` 统一管理：

```typescript
import { memberApi, projectApi } from '@/services/api'

// 获取成员列表
const members = await memberApi.getMembers({ status: 'active' })

// 推荐主导人
const recommendations = await projectApi.recommendLeader({
  project_id: 1,
  top_n: 3
})
```

## 📝 待实现的组件（模板）

由于篇幅限制，以下组件需要根据实际需求实现：

1. **MainLayout.tsx** - 主布局（侧边栏导航 + 头部）
2. **MemberManagement.tsx** - 成员管理页面
3. **ProjectCreate.tsx** - 项目创建页面（含推荐流程）
4. **ProjectList.tsx** - 项目列表页面
5. **Dashboard.tsx** - 仪表盘页面
6. **TaskAllocation.tsx** - 任务分配页面

## 🎨 UI 设计建议

### 推荐结果展示设计
推荐主导人时，建议展示：
- 候选人卡片（排序展示）
- 综合评分（进度条）
- 技能匹配度（进度环）
- 历史表现（星级评分）
- 当前负载（进度条）
- AI 生成的推荐理由（文字）

### 技能雷达图
使用 Recharts 的 Radar 图展示成员的多维度技能：
```typescript
import { Radar, RadarChart, PolarGrid, PolarAngleAxis } from 'recharts'
```

## 🔧 环境变量（可选）

创建 `.env` 文件：

```
VITE_API_BASE_URL=http://localhost:8000/api/v1
```

## 📖 开发规范

1. 使用 TypeScript 严格模式
2. 组件使用函数式组件 + Hooks
3. API 调用使用 React Query
4. 样式使用 Ant Design 主题系统
5. 遵循 ESLint 规则

## 🚧 后续扩展

- [ ] 用户认证与权限管理
- [ ] 实时通知（WebSocket）
- [ ] 数据导出功能
- [ ] 移动端适配
- [ ] 暗色主题
- [ ] 国际化支持
