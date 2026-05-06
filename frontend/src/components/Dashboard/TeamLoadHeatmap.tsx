/**
 * 团队负载热力图组件
 */
import React, { useEffect, useState } from 'react';
import { Card, Row, Col, Progress, Avatar, Tag, Spin, message } from 'antd';
import { UserOutlined, LoadingOutlined } from '@ant-design/icons';
import { getTeamLoad, MemberLoad } from '../../services/pmDashboard';

const TeamLoadHeatmap: React.FC = () => {
  const [members, setMembers] = useState<MemberLoad[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadTeamData();
  }, []);

  const loadTeamData = async () => {
    try {
      setLoading(true);
      const data = await getTeamLoad();
      setMembers(data);
    } catch (error) {
      message.error('获取团队负载数据失败');
      console.error(error);
    } finally {
      setLoading(false);
    }
  };

  const getLoadColor = (percentage: number): string => {
    if (percentage > 90) return '#ff4d4f'; // 红色 - 超载
    if (percentage > 70) return '#faad14'; // 黄色 - 繁忙
    return '#52c41a'; // 绿色 - 空闲
  };

  const getStatusTag = (status: string) => {
    const statusConfig = {
      available: { color: 'success', text: '空闲' },
      busy: { color: 'warning', text: '繁忙' },
      overloaded: { color: 'error', text: '超载' }
    };
    const config = statusConfig[status as keyof typeof statusConfig];
    return <Tag color={config.color}>{config.text}</Tag>;
  };

  if (loading) {
    return (
      <div style={{ textAlign: 'center', padding: '50px' }}>
        <Spin indicator={<LoadingOutlined style={{ fontSize: 48 }} spin />} />
        <div style={{ marginTop: 16 }}>加载团队负载数据...</div>
      </div>
    );
  }

  return (
    <div className="team-load-heatmap">
      <div style={{ marginBottom: 24 }}>
        <h2>团队负载热力图</h2>
        <p style={{ color: '#666' }}>
          实时展示团队成员工作负载状况，快速识别资源瓶颈
        </p>
      </div>

      <Row gutter={[16, 16]}>
        {members.map((member) => (
          <Col xs={24} sm={12} md={8} lg={6} xl={4} key={member.id}>
            <Card
              hoverable
              style={{
                borderLeft: `4px solid ${getLoadColor(member.workload_percentage)}`,
                height: '100%'
              }}
              bodyStyle={{ padding: 16 }}
            >
              {/* 头像和基本信息 */}
              <div style={{ textAlign: 'center', marginBottom: 12 }}>
                <Avatar
                  size={64}
                  icon={<UserOutlined />}
                  src={member.avatar}
                  style={{
                    backgroundColor: getLoadColor(member.workload_percentage),
                    marginBottom: 8
                  }}
                />
                <div style={{ fontWeight: 600, fontSize: 16, marginBottom: 4 }}>
                  {member.name}
                </div>
                <div style={{ fontSize: 12, color: '#999' }}>
                  {member.department}
                </div>
                <div style={{ marginTop: 8 }}>
                  {getStatusTag(member.status)}
                </div>
              </div>

              {/* 任务统计 */}
              <div style={{ 
                fontSize: 12, 
                marginBottom: 12,
                padding: '8px 0',
                borderTop: '1px solid #f0f0f0',
                borderBottom: '1px solid #f0f0f0'
              }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
                  <span>当前任务:</span>
                  <span style={{ fontWeight: 600 }}>
                    {member.current_task_count} / {member.task_capacity}
                  </span>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span>工作时长:</span>
                  <span style={{ fontWeight: 600 }}>
                    {member.current_workload_hours}h / {member.max_workload_hours}h
                  </span>
                </div>
              </div>

              {/* 负载进度条 */}
              <div>
                <div style={{ 
                  fontSize: 12, 
                  marginBottom: 4,
                  display: 'flex',
                  justifyContent: 'space-between'
                }}>
                  <span>负载率</span>
                  <span style={{ fontWeight: 600 }}>
                    {member.workload_percentage.toFixed(1)}%
                  </span>
                </div>
                <Progress
                  percent={member.workload_percentage}
                  strokeColor={getLoadColor(member.workload_percentage)}
                  showInfo={false}
                  size="small"
                />
              </div>
            </Card>
          </Col>
        ))}
      </Row>

      {/* 图例说明 */}
      <Card style={{ marginTop: 24 }} size="small">
        <div style={{ display: 'flex', gap: 24, justifyContent: 'center', flexWrap: 'wrap' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <div style={{ width: 16, height: 16, backgroundColor: '#52c41a', borderRadius: 2 }} />
            <span>空闲 (&le;70%)</span>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <div style={{ width: 16, height: 16, backgroundColor: '#faad14', borderRadius: 2 }} />
            <span>繁忙 (70-90%)</span>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <div style={{ width: 16, height: 16, backgroundColor: '#ff4d4f', borderRadius: 2 }} />
            <span>超载 (&gt;90%)</span>
          </div>
        </div>
      </Card>
    </div>
  );
};

export default TeamLoadHeatmap;
