/**
 * 项目经理看板主页面
 * 整合团队负载热力图和任务看板
 */
import React, { useState } from 'react';
import { Tabs, Card } from 'antd';
import { 
  TeamOutlined, 
  ProjectOutlined, 
  DashboardOutlined 
} from '@ant-design/icons';
import TeamLoadHeatmap from '../components/Dashboard/TeamLoadHeatmap';
import TaskBoard from '../components/Dashboard/TaskBoard';

const PMDashboard: React.FC = () => {
  const [activeTab, setActiveTab] = useState('overview');

  const items = [
    {
      key: 'overview',
      label: (
        <span>
          <DashboardOutlined />
          概览
        </span>
      ),
      children: (
        <div>
          <TeamLoadHeatmap />
        </div>
      ),
    },
    {
      key: 'tasks',
      label: (
        <span>
          <ProjectOutlined />
          任务看板
        </span>
      ),
      children: (
        <div>
          <TaskBoard />
        </div>
      ),
    },
  ];

  return (
    <div style={{ padding: 24 }}>
      <Card 
        title={
          <div>
            <TeamOutlined style={{ marginRight: 8 }} />
            项目经理工作台
          </div>
        }
        bordered={false}
      >
        <Tabs
          activeKey={activeTab}
          onChange={setActiveTab}
          items={items}
          size="large"
        />
      </Card>
    </div>
  );
};

export default PMDashboard;
