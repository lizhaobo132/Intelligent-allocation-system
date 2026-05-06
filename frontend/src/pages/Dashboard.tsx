import { Card, Row, Col, Statistic } from 'antd'
import { UserOutlined, ProjectOutlined, CheckCircleOutlined, LoadingOutlined } from '@ant-design/icons'

export default function Dashboard() {
  return (
    <div style={{ padding: '24px' }}>
      <h1 style={{ marginBottom: '24px' }}>仪表盘</h1>
      
      <Row gutter={[16, 16]}>
        <Col xs={24} sm={12} md={6}>
          <Card>
            <Statistic
              title="团队成员"
              value={0}
              prefix={<UserOutlined />}
              valueStyle={{ color: '#3f8600' }}
            />
          </Card>
        </Col>
        
        <Col xs={24} sm={12} md={6}>
          <Card>
            <Statistic
              title="进行中项目"
              value={0}
              prefix={<ProjectOutlined />}
              valueStyle={{ color: '#1890ff' }}
            />
          </Card>
        </Col>
        
        <Col xs={24} sm={12} md={6}>
          <Card>
            <Statistic
              title="已完成任务"
              value={0}
              prefix={<CheckCircleOutlined />}
              valueStyle={{ color: '#52c41a' }}
            />
          </Card>
        </Col>
        
        <Col xs={24} sm={12} md={6}>
          <Card>
            <Statistic
              title="等待分配"
              value={0}
              prefix={<LoadingOutlined />}
              valueStyle={{ color: '#faad14' }}
            />
          </Card>
        </Col>
      </Row>

      <Card style={{ marginTop: '24px' }}>
        <h2>欢迎使用智能分配系统</h2>
        <p>这是一个基于AI的项目主导与任务智能分配系统</p>
        <ul>
          <li>成员管理：管理团队成员和技能画像</li>
          <li>项目管理：创建项目并获取AI推荐的主导人</li>
          <li>任务分配：智能推荐任务执行者</li>
        </ul>
      </Card>
    </div>
  )
}
