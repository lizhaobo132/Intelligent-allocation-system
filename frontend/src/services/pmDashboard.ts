/**
 * 项目经理看板 API Service
 */
import axios from 'axios';

const API_BASE = '/api/v1';

// ==================== 类型定义 ====================
export interface MemberLoad {
  id: number;
  name: string;
  email: string;
  department: string;
  avatar?: string;
  current_task_count: number;
  task_capacity: number;
  current_workload_hours: number;
  max_workload_hours: number;
  workload_percentage: number;
  status: 'available' | 'busy' | 'overloaded';
}

export interface TaskCard {
  id: number;
  title: string;
  description: string;
  status: 'unassigned' | 'in_progress' | 'completed';
  priority: number;
  estimated_hours: number;
  required_skills: {
    required: string[];
    optional: string[];
  };
  assigned_member?: {
    id: number;
    name: string;
  };
  deadline?: string;
}

export interface RecommendedMember {
  member_id: number;
  member_name: string;
  match_score: number;
  skill_match_score: number;
  workload_score: number;
  history_score: number;
  recommendation_reason: string;
  current_workload: number;
  skill_match_details: {
    matched_skills: string[];
    missing_skills: string[];
  };
}

export interface MemberSkillProfile {
  id: number;
  name: string;
  email: string;
  department: string;
  position: string;
  skills: {
    comprehensive_experience: number;
    model_making: number;
    atmosphere_control: number;
    engine_foundation: number;
    business_function: number;
    ai_capability: number;
  };
  personality_type: string;
  team_role: string;
  total_tasks_completed: number;
  average_quality_score: number;
  average_completion_time_ratio: number;
  task_history: Array<{
    id: number;
    project_name: string;
    task_title: string;
    start_date: string;
    end_date: string;
    quality_score: number;
    status: string;
  }>;
}

// ==================== API 方法 ====================

/**
 * 获取团队负载数据
 */
export const getTeamLoad = async (): Promise<MemberLoad[]> => {
  const response = await axios.get(`${API_BASE}/members/`);
  return response.data.map((member: any) => ({
    ...member,
    status: 
      member.workload_percentage > 90 ? 'overloaded' :
      member.workload_percentage > 70 ? 'busy' : 'available'
  }));
};

/**
 * 获取项目任务列表（看板数据）
 */
export const getProjectTasks = async (projectId?: number): Promise<TaskCard[]> => {
  const url = projectId 
    ? `${API_BASE}/tasks/?project_id=${projectId}`
    : `${API_BASE}/tasks/`;
  const response = await axios.get(url);
  return response.data;
};

/**
 * 获取任务推荐成员列表
 */
export const getTaskRecommendations = async (taskId: number): Promise<RecommendedMember[]> => {
  const response = await axios.post(`${API_BASE}/tasks/${taskId}/recommend`);
  return response.data.recommendations || [];
};

/**
 * 分配任务给成员
 */
export const assignTaskToMember = async (
  taskId: number, 
  memberId: number
): Promise<void> => {
  await axios.post(`${API_BASE}/tasks/${taskId}/assign`, {
    member_id: memberId
  });
};

/**
 * 获取成员技能画像
 */
export const getMemberProfile = async (memberId: number): Promise<MemberSkillProfile> => {
  const response = await axios.get(`${API_BASE}/members/${memberId}`);
  
  // 模拟任务历史（实际应该从接口获取）
  const taskHistoryResponse = await axios.get(`${API_BASE}/tasks/?member_id=${memberId}`);
  
  return {
    ...response.data,
    task_history: taskHistoryResponse.data.map((task: any) => ({
      id: task.id,
      project_name: task.project_name || '未知项目',
      task_title: task.title,
      start_date: task.created_at,
      end_date: task.updated_at,
      quality_score: 4.5,
      status: task.status
    }))
  };
};

/**
 * 更新任务状态
 */
export const updateTaskStatus = async (
  taskId: number,
  status: 'unassigned' | 'in_progress' | 'completed'
): Promise<void> => {
  await axios.patch(`${API_BASE}/tasks/${taskId}`, { status });
};
