import axios from 'axios'

// 创建 axios 实例
const api = axios.create({
  baseURL: '/api/v1',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
})

// 请求拦截器
api.interceptors.request.use(
  (config) => {
    // 可以在这里添加 token
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

// 响应拦截器
api.interceptors.response.use(
  (response) => {
    return response.data
  },
  (error) => {
    // 统一错误处理
    console.error('API Error:', error)
    return Promise.reject(error)
  }
)

// =====================================================
// 成员管理 API
// =====================================================

export const memberApi = {
  // 获取成员列表
  getMembers: (params?: any) => api.get('/members', { params }),
  
  // 获取成员详情
  getMemberDetail: (id: number) => api.get(`/members/${id}`),
  
  // 创建成员
  createMember: (data: any) => api.post('/members', data),
  
  // 更新成员
  updateMember: (id: number, data: any) => api.patch(`/members/${id}`, data),
  
  // 删除成员
  deleteMember: (id: number) => api.delete(`/members/${id}`),
  
  // 获取技能列表
  getSkills: (category?: string) => api.get('/members/skills', { params: { category } }),
  
  // 创建技能
  createSkill: (data: any) => api.post('/members/skills', data),
  
  // 为成员添加技能
  addMemberSkill: (memberId: number, data: any) => 
    api.post(`/members/${memberId}/skills`, data),
  
  // 更新成员技能画像向量（同步到 ChromaDB）
  updateProfileVector: (memberId: number) =>
    api.post(`/members/${memberId}/update-profile-vector`),
  
  // 任务完成时更新成员画像
  updateOnTaskCompletion: (data: any) =>
    api.post('/members/task-completion-update', data),
  
  // 手动更新成员游戏技能
  updateGameSkills: (memberId: number, data: any) =>
    api.patch(`/members/${memberId}/game-skills`, data),
  
  // 根据需求搜索匹配成员（ChromaDB 向量检索）
  searchByRequirement: (requirement: string, topK?: number) =>
    api.post('/members/search-by-requirement', null, {
      params: { requirement, top_k: topK || 10 }
    }),
  
  // 获取 ChromaDB 统计信息
  getChromaStats: () => api.get('/members/chroma/stats'),
}

// =====================================================
// 项目管理 API
// =====================================================

export const projectApi = {
  // 获取项目列表
  getProjects: (params?: any) => api.get('/projects', { params }),
  
  // 获取项目详情
  getProjectDetail: (id: number) => api.get(`/projects/${id}`),
  
  // 创建项目
  createProject: (data: any) => api.post('/projects', data),
  
  // 更新项目
  updateProject: (id: number, data: any) => api.patch(`/projects/${id}`, data),
  
  // 推荐主导人（核心功能）
  recommendLeader: (data: { project_id: number; top_n?: number }) => 
    api.post('/projects/recommend-leader', data),
  
  // 分配主导人
  assignLeader: (projectId: number, leaderId: number) => 
    api.post(`/projects/${projectId}/assign-leader`, null, { 
      params: { leader_id: leaderId } 
    }),
  
  // 重新解析需求
  reparseRequirements: (projectId: number) => 
    api.post(`/projects/${projectId}/reparse-requirements`),
}

export default api
