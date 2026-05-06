/**
 * 成员技能画像系统 - TypeScript 类型定义
 */

// =====================================================
// 基础类型
// =====================================================

/**
 * 成员基础信息
 */
export interface MemberBase {
  name: string
  email: string
  department?: string
  position?: string
  status?: 'active' | 'inactive' | 'on_leave'
}

/**
 * 游戏开发技能评分（0-100）
 */
export interface GameSkills {
  comprehensive_experience?: number  // 综合经验
  model_making?: number              // 模型制作
  atmosphere_control?: number        // 氛围把控
  engine_foundation?: number         // 引擎基础
  business_function?: number         // 业务功能
  ai_capability?: number             // AI能力
}

/**
 * 任务统计信息
 */
export interface TaskStatistics {
  total_tasks_completed: number           // 历史完成任务数
  average_quality_score?: number          // 平均质量评分
  average_completion_time_ratio?: number  // 平均完成时间比率
  current_task_count: number              // 当前任务数量
  task_capacity: number                   // 任务容量上限
}

/**
 * 性格/角色信息
 */
export interface PersonalityInfo {
  personality_type?: string  // 性格类型（如INTP）
  team_role?: string        // 团队角色（技术专家/协调者等）
}

/**
 * 负载信息
 */
export interface WorkloadInfo {
  current_workload_hours: number  // 当前工作时长
  max_workload_hours: number      // 最大工作时长
  workload_percentage: number     // 负载百分比
}

// =====================================================
// 技能相关类型
// =====================================================

/**
 * 技能标签
 */
export interface Skill {
  id: number
  name: string
  category?: string
  description?: string
  created_at: string
}

/**
 * 成员技能关联
 */
export interface MemberSkill {
  id: number
  skill_id: number
  skill_name: string
  proficiency_score: number  // 熟练度（0-100）
  level?: '初级' | '中级' | '高级'
  last_used_date?: string
  certification?: string
  created_at: string
}

/**
 * 创建成员技能请求
 */
export interface MemberSkillCreate {
  skill_id: number
  proficiency_score: number
  last_used_date?: string
  certification?: string
}

// =====================================================
// 成员相关类型
// =====================================================

/**
 * 创建成员请求
 */
export interface MemberCreate extends MemberBase, GameSkills, PersonalityInfo {
  skills?: MemberSkillCreate[]
  max_workload_hours?: number
  task_capacity?: number
}

/**
 * 更新成员请求
 */
export interface MemberUpdate {
  name?: string
  department?: string
  position?: string
  status?: string
  max_workload_hours?: number
}

/**
 * 成员响应（基础）
 */
export interface MemberResponse extends MemberBase, GameSkills, PersonalityInfo, TaskStatistics, WorkloadInfo {
  id: number
  join_date: string
  chroma_vector_id?: string
  created_at: string
}

/**
 * 成员详情响应（包含技能列表）
 */
export interface MemberDetailResponse extends MemberResponse {
  skills: MemberSkill[]
  average_performance_score?: number
}

/**
 * 成员列表查询参数
 */
export interface MemberListParams {
  status?: string
  department?: string
  skill_id?: number
  min_proficiency?: number
  skip?: number
  limit?: number
}

// =====================================================
// 技能画像更新相关类型
// =====================================================

/**
 * 任务完成更新请求
 */
export interface TaskCompletionUpdate {
  member_id: number
  task_id: number
  quality_score: number        // 交付质量评分（0-100）
  estimated_hours: number      // 预估工时
  actual_hours: number         // 实际工时
  task_skills?: string[]       // 任务涉及的技能名称列表
}

/**
 * 成员画像手动更新请求
 */
export interface MemberProfileUpdate extends GameSkills, PersonalityInfo {}

/**
 * 技能画像向量更新响应
 */
export interface ProfileVectorUpdateResponse {
  message: string
  vector_id: string
  profile_text: string
}

// =====================================================
// 搜索相关类型
// =====================================================

/**
 * 成员搜索结果
 */
export interface MemberSearchResult {
  member: MemberResponse
  similarity_score: number  // 相似度分数（0-100）
  match_reason: string      // 匹配理由
}

/**
 * 需求搜索响应
 */
export interface RequirementSearchResponse {
  query: string
  total_results: number
  members: MemberSearchResult[]
}

// =====================================================
// ChromaDB 统计类型
// =====================================================

/**
 * ChromaDB 集合统计
 */
export interface ChromaStats {
  collection_name: string
  total_vectors: number
  status: 'active' | 'error'
  error?: string
}

// =====================================================
// 通用响应类型
// =====================================================

/**
 * 通用消息响应
 */
export interface MessageResponse {
  message: string
  data?: any
}

/**
 * 分页响应
 */
export interface PaginatedResponse<T> {
  total: number
  skip: number
  limit: number
  items: T[]
}

// =====================================================
// 技能等级枚举
// =====================================================

export enum SkillLevel {
  JUNIOR = '初级',
  INTERMEDIATE = '中级',
  SENIOR = '高级'
}

// =====================================================
// 游戏技能名称映射
// =====================================================

export const GAME_SKILL_NAMES: Record<keyof GameSkills, string> = {
  comprehensive_experience: '综合经验',
  model_making: '模型制作',
  atmosphere_control: '氛围把控',
  engine_foundation: '引擎基础',
  business_function: '业务功能',
  ai_capability: 'AI能力'
}

// =====================================================
// 工具函数类型
// =====================================================

/**
 * 将评分转换为等级
 */
export function scoreToLevel(score: number): SkillLevel {
  if (score >= 80) return SkillLevel.SENIOR
  if (score >= 60) return SkillLevel.INTERMEDIATE
  return SkillLevel.JUNIOR
}

/**
 * 将评分转换为星级（0-5星）
 */
export function scoreToStars(score: number): number {
  return Math.round((score / 100) * 5 * 10) / 10
}

/**
 * 获取技能等级颜色
 */
export function getSkillLevelColor(score: number): string {
  if (score >= 80) return 'success'  // 绿色
  if (score >= 60) return 'warning'  // 黄色
  if (score >= 40) return 'default'  // 灰色
  return 'error'  // 红色
}

/**
 * 获取负载状态
 */
export function getWorkloadStatus(percentage: number): {
  status: 'success' | 'warning' | 'error'
  label: string
} {
  if (percentage < 60) {
    return { status: 'success', label: '负载正常' }
  } else if (percentage < 80) {
    return { status: 'warning', label: '负载偏高' }
  } else {
    return { status: 'error', label: '负载过高' }
  }
}
