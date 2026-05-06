/**
 * 成员技能画像 - 示例组件
 * 展示游戏开发技能评分的雷达图
 */
import React from 'react'
import { Card, Progress, Tag, Row, Col, Space } from 'antd'
import {
  UserOutlined,
  TrophyOutlined,
  ThunderboltOutlined,
  LoadingOutlined
} from '@ant-design/icons'
import type { MemberDetailResponse, GameSkills } from '@/types/member'
import { GAME_SKILL_NAMES, getSkillLevelColor, scoreToStars } from '@/types/member'

interface Props {
  member: MemberDetailResponse
}

/**
 * 成员技能画像卡片
 */
export const MemberProfileCard: React.FC<Props> = ({ member }) => {
  // 计算游戏技能平均分
  const gameSkillsArray = Object.entries(GAME_SKILL_NAMES).map(([key, name]) => ({
    key,
    name,
    score: member[key as keyof GameSkills] || 50
  }))
  
  const avgGameSkill = gameSkillsArray.reduce((sum, item) => sum + item.score, 0) / gameSkillsArray.length

  return (
    <Card
      title={
        <Space>
          <UserOutlined />
          {member.name} - 技能画像
        </Space>
      }
      extra={<Tag color={getSkillLevelColor(avgGameSkill)}>综合评分: {avgGameSkill.toFixed(0)}</Tag>}
    >
      {/* 基本信息 */}
      <Row gutter={16} style={{ marginBottom: 24 }}>
        <Col span={8}>
          <div>
            <span style={{ color: '#666' }}>部门：</span>
            {member.department || '-'}
          </div>
        </Col>
        <Col span={8}>
          <div>
            <span style={{ color: '#666' }}>职位：</span>
            {member.position || '-'}
          </div>
        </Col>
        <Col span={8}>
          <div>
            <span style={{ color: '#666' }}>性格类型：</span>
            {member.personality_type || '-'}
          </div>
        </Col>
      </Row>

      {/* 游戏开发技能评分 */}
      <div style={{ marginBottom: 24 }}>
        <h4 style={{ marginBottom: 16 }}>
          <TrophyOutlined /> 游戏开发技能
        </h4>
        <Row gutter={[16, 16]}>
          {gameSkillsArray.map((skill) => (
            <Col key={skill.key} span={12}>
              <div style={{ display: 'flex', alignItems: 'center', marginBottom: 8 }}>
                <span style={{ width: 100, color: '#666' }}>{skill.name}</span>
                <span style={{ width: 40, textAlign: 'right', marginRight: 8 }}>
                  {skill.score}分
                </span>
              </div>
              <Progress
                percent={skill.score}
                strokeColor={{
                  '0%': '#108ee9',
                  '100%': '#87d068',
                }}
                showInfo={false}
              />
            </Col>
          ))}
        </Row>
      </div>

      {/* 任务统计 */}
      <div style={{ marginBottom: 24 }}>
        <h4 style={{ marginBottom: 16 }}>
          <ThunderboltOutlined /> 任务统计
        </h4>
        <Row gutter={16}>
          <Col span={6}>
            <div style={{ textAlign: 'center' }}>
              <div style={{ fontSize: 24, fontWeight: 'bold', color: '#1890ff' }}>
                {member.total_tasks_completed}
              </div>
              <div style={{ color: '#666', fontSize: 12 }}>已完成任务</div>
            </div>
          </Col>
          <Col span={6}>
            <div style={{ textAlign: 'center' }}>
              <div style={{ fontSize: 24, fontWeight: 'bold', color: '#52c41a' }}>
                {member.average_quality_score?.toFixed(1) || '-'}
              </div>
              <div style={{ color: '#666', fontSize: 12 }}>平均质量分</div>
            </div>
          </Col>
          <Col span={6}>
            <div style={{ textAlign: 'center' }}>
              <div style={{ fontSize: 24, fontWeight: 'bold', color: '#faad14' }}>
                {member.current_task_count} / {member.task_capacity}
              </div>
              <div style={{ color: '#666', fontSize: 12 }}>当前任务</div>
            </div>
          </Col>
          <Col span={6}>
            <div style={{ textAlign: 'center' }}>
              <div style={{ fontSize: 24, fontWeight: 'bold', color: '#f5222d' }}>
                {member.workload_percentage.toFixed(0)}%
              </div>
              <div style={{ color: '#666', fontSize: 12 }}>工作负载</div>
            </div>
          </Col>
        </Row>
      </div>

      {/* 按时完成率 */}
      {member.average_completion_time_ratio && (
        <div>
          <h4 style={{ marginBottom: 8 }}>按时完成率</h4>
          <Progress
            percent={Math.max(0, (2.0 - member.average_completion_time_ratio) * 100)}
            status={member.average_completion_time_ratio <= 1.1 ? 'success' : 'exception'}
            format={(percent) => `${percent?.toFixed(0)}%`}
          />
          <div style={{ fontSize: 12, color: '#666', marginTop: 4 }}>
            平均耗时: {member.average_completion_time_ratio.toFixed(2)}x 预估时间
          </div>
        </div>
      )}

      {/* ChromaDB 向量ID（调试用） */}
      {member.chroma_vector_id && (
        <div style={{ marginTop: 16, padding: 8, background: '#f5f5f5', borderRadius: 4 }}>
          <div style={{ fontSize: 12, color: '#999' }}>
            向量ID: {member.chroma_vector_id}
          </div>
        </div>
      )}
    </Card>
  )
}

export default MemberProfileCard
