/**
 * 成员技能画像详情页
 */
import React, { useEffect, useState } from 'react';
import { 
  Card, 
  Row, 
  Col, 
  Descriptions, 
  Timeline, 
  Tag, 
  Spin, 
  message,
  Rate,
  Empty 
} from 'antd';
import { 
  UserOutlined, 
  TrophyOutlined, 
  ClockCircleOutlined,
  CheckCircleOutlined 
} from '@ant-design/icons';
import { 
  Radar, 
  RadarChart, 
  PolarGrid, 
  PolarAngleAxis, 
  PolarRadiusAxis,
  ResponsiveContainer,
  Tooltip 
} from 'recharts';
import { getMemberProfile, MemberSkillProfile } from '../services/pmDashboard';
import { useParams, useNavigate } from 'react-router-dom';

const MemberProfilePage: React.FC = () => {
  const { memberId } = useParams<{ memberId: string }>();
  const navigate = useNavigate();
  const [profile, setProfile] = useState<MemberSkillProfile | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (memberId) {
      loadProfile(parseInt(memberId));
    }
  }, [memberId]);

  const loadProfile = async (id: number) => {
    try {
      setLoading(true);
      const data = await getMemberProfile(id);
      setProfile(data);
    } catch (error) {
      message.error('获取成员信息失败');
      console.error(error);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div style={{ textAlign: 'center', padding: '100px 0' }}>
        <Spin size="large" />
        <div style={{ marginTop: 16 }}>加载成员画像...</div>
      </div>
    );
  }

  if (!profile) {
    return (
      <div style={{ textAlign: 'center', padding: '100px 0' }}>
        <Empty description="未找到成员信息" />
      </div>
    );
  }

  // 转换技能数据为雷达图格式
  const radarData = [
    { skill: '综合经验', value: profile.skills.comprehensive_experience, fullMark: 100 },
    { skill: '模型制作', value: profile.skills.model_making, fullMark: 100 },
    { skill: '氛围控制', value: profile.skills.atmosphere_control, fullMark: 100 },
    { skill: '引擎基础', value: profile.skills.engine_foundation, fullMark: 100 },
    { skill: '业务功能', value: profile.skills.business_function, fullMark: 100 },
    { skill: 'AI能力', value: profile.skills.ai_capability, fullMark: 100 },
  ];

  // 获取状态标签颜色
  const getStatusColor = (status: string) => {
    const colorMap: Record<string, string> = {
      'completed': 'success',
      'in_progress': 'processing',
      'unassigned': 'default',
      'pending': 'warning'
    };
    return colorMap[status] || 'default';
  };

  const getStatusText = (status: string) => {
    const textMap: Record<string, string> = {
      'completed': '已完成',
      'in_progress': '进行中',
      'unassigned': '未分配',
      'pending': '待开始'
    };
    return textMap[status] || status;
  };

  return (
    <div className="member-profile-page" style={{ padding: 24 }}>
      {/* 顶部返回和标题 */}
      <div style={{ marginBottom: 24 }}>
        <a onClick={() => navigate(-1)} style={{ marginRight: 16 }}>
          ← 返回
        </a>
        <span style={{ fontSize: 20, fontWeight: 600 }}>成员技能画像</span>
      </div>

      {/* 基本信息卡片 */}
      <Card style={{ marginBottom: 24 }}>
        <Row gutter={24} align="middle">
          <Col>
            <div style={{
              width: 100,
              height: 100,
              borderRadius: '50%',
              backgroundColor: '#1890ff',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              fontSize: 36,
              color: 'white',
              fontWeight: 600
            }}>
              {profile.name.charAt(0)}
            </div>
          </Col>
          <Col flex={1}>
            <h2 style={{ marginBottom: 8 }}>{profile.name}</h2>
            <Descriptions column={2} size="small">
              <Descriptions.Item label="邮箱">{profile.email}</Descriptions.Item>
              <Descriptions.Item label="部门">{profile.department}</Descriptions.Item>
              <Descriptions.Item label="职位">{profile.position}</Descriptions.Item>
              <Descriptions.Item label="性格类型">
                <Tag color="purple">{profile.personality_type}</Tag>
              </Descriptions.Item>
              <Descriptions.Item label="团队角色">
                <Tag color="blue">{profile.team_role}</Tag>
              </Descriptions.Item>
            </Descriptions>
          </Col>
          <Col>
            <Card size="small" style={{ textAlign: 'center', width: 140 }}>
              <div style={{ fontSize: 12, color: '#999', marginBottom: 4 }}>
                <TrophyOutlined /> 完成任务数
              </div>
              <div style={{ fontSize: 28, fontWeight: 600, color: '#1890ff' }}>
                {profile.total_tasks_completed}
              </div>
            </Card>
          </Col>
        </Row>
      </Card>

      <Row gutter={24}>
        {/* 左侧：技能雷达图 */}
        <Col xs={24} lg={12}>
          <Card 
            title="技能雷达图" 
            style={{ marginBottom: 24, height: 450 }}
          >
            <ResponsiveContainer width="100%" height={350}>
              <RadarChart data={radarData}>
                <PolarGrid />
                <PolarAngleAxis dataKey="skill" />
                <PolarRadiusAxis angle={90} domain={[0, 100]} />
                <Radar
                  name="技能值"
                  dataKey="value"
                  stroke="#1890ff"
                  fill="#1890ff"
                  fillOpacity={0.6}
                />
                <Tooltip />
              </RadarChart>
            </ResponsiveContainer>
          </Card>

          {/* 综合表现 */}
          <Card title="综合表现" style={{ marginBottom: 24 }}>
            <div style={{ marginBottom: 16 }}>
              <div style={{ 
                display: 'flex', 
                justifyContent: 'space-between',
                marginBottom: 8 
              }}>
                <span>平均质量评分</span>
                <span style={{ fontWeight: 600 }}>
                  {profile.average_quality_score?.toFixed(1) || 'N/A'} / 5.0
                </span>
              </div>
              <Rate 
                disabled 
                value={profile.average_quality_score || 0} 
                allowHalf 
              />
            </div>

            <div>
              <div style={{ 
                display: 'flex', 
                justifyContent: 'space-between',
                marginBottom: 8 
              }}>
                <span>平均完成效率</span>
                <span style={{ fontWeight: 600 }}>
                  {((profile.average_completion_time_ratio || 1) * 100).toFixed(0)}%
                </span>
              </div>
              <div style={{ fontSize: 12, color: '#999' }}>
                {profile.average_completion_time_ratio && profile.average_completion_time_ratio < 1 
                  ? '⚡ 通常提前完成任务'
                  : profile.average_completion_time_ratio === 1
                  ? '✓ 按时完成任务'
                  : '⚠️ 偶尔延期'}
              </div>
            </div>
          </Card>
        </Col>

        {/* 右侧：任务历史时间线 */}
        <Col xs={24} lg={12}>
          <Card 
            title={
              <span>
                <ClockCircleOutlined /> 任务历史时间线
              </span>
            }
            style={{ marginBottom: 24, height: 750, overflow: 'auto' }}
          >
            {profile.task_history && profile.task_history.length > 0 ? (
              <Timeline
                items={profile.task_history.map((task) => ({
                  color: getStatusColor(task.status) === 'success' ? 'green' : 'blue',
                  children: (
                    <div>
                      <div style={{ 
                        fontWeight: 600, 
                        marginBottom: 4,
                        display: 'flex',
                        alignItems: 'center',
                        gap: 8
                      }}>
                        {task.task_title}
                        <Tag color={getStatusColor(task.status)} style={{ margin: 0 }}>
                          {getStatusText(task.status)}
                        </Tag>
                      </div>
                      <div style={{ fontSize: 12, color: '#999', marginBottom: 4 }}>
                        项目: {task.project_name}
                      </div>
                      <div style={{ fontSize: 12, color: '#999', marginBottom: 4 }}>
                        时间: {new Date(task.start_date).toLocaleDateString()} 
                        {task.end_date && ` - ${new Date(task.end_date).toLocaleDateString()}`}
                      </div>
                      {task.quality_score && (
                        <div style={{ fontSize: 12, marginTop: 4 }}>
                          <Rate 
                            disabled 
                            value={task.quality_score} 
                            allowHalf 
                            style={{ fontSize: 12 }}
                          />
                          <span style={{ marginLeft: 8, color: '#999' }}>
                            质量评分
                          </span>
                        </div>
                      )}
                    </div>
                  ),
                }))}
              />
            ) : (
              <Empty description="暂无任务历史" />
            )}
          </Card>
        </Col>
      </Row>
    </div>
  );
};

export default MemberProfilePage;
