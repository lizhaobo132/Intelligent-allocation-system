/**
 * 项目任务看板（Kanban风格）
 */
import React, { useEffect, useState } from 'react';
import { Card, Tag, Button, Empty, Spin, message, Space, Tooltip } from 'antd';
import { 
  UserOutlined, 
  ClockCircleOutlined, 
  ThunderboltOutlined,
  CheckCircleOutlined,
  LoadingOutlined 
} from '@ant-design/icons';
import { getProjectTasks, updateTaskStatus, TaskCard } from '../../services/pmDashboard';
import TaskRecommendModal from './TaskRecommendModal';

interface TaskBoardProps {
  projectId?: number;
}

const TaskBoard: React.FC<TaskBoardProps> = ({ projectId }) => {
  const [tasks, setTasks] = useState<TaskCard[]>([]);
  const [loading, setLoading] = useState(true);
  const [recommendModalVisible, setRecommendModalVisible] = useState(false);
  const [selectedTask, setSelectedTask] = useState<TaskCard | null>(null);

  useEffect(() => {
    loadTasks();
  }, [projectId]);

  const loadTasks = async () => {
    try {
      setLoading(true);
      const data = await getProjectTasks(projectId);
      setTasks(data);
    } catch (error) {
      message.error('获取任务列表失败');
      console.error(error);
    } finally {
      setLoading(false);
    }
  };

  const handleShowRecommend = (task: TaskCard) => {
    setSelectedTask(task);
    setRecommendModalVisible(true);
  };

  const handleTaskAssigned = () => {
    loadTasks();
  };

  const handleStatusChange = async (taskId: number, newStatus: TaskCard['status']) => {
    try {
      await updateTaskStatus(taskId, newStatus);
      message.success('任务状态已更新');
      loadTasks();
    } catch (error) {
      message.error('更新任务状态失败');
      console.error(error);
    }
  };

  const getPriorityColor = (priority: number): string => {
    if (priority >= 5) return 'red';
    if (priority >= 3) return 'orange';
    return 'blue';
  };

  const getPriorityText = (priority: number): string => {
    if (priority >= 5) return '紧急';
    if (priority >= 3) return '重要';
    return '普通';
  };

  // 按状态分组任务
  const tasksByStatus = {
    unassigned: tasks.filter(t => t.status === 'unassigned'),
    in_progress: tasks.filter(t => t.status === 'in_progress'),
    completed: tasks.filter(t => t.status === 'completed')
  };

  // 看板列配置
  const columns = [
    {
      key: 'unassigned',
      title: '待分配',
      icon: <UserOutlined />,
      color: '#d9d9d9',
      tasks: tasksByStatus.unassigned
    },
    {
      key: 'in_progress',
      title: '进行中',
      icon: <LoadingOutlined />,
      color: '#1890ff',
      tasks: tasksByStatus.in_progress
    },
    {
      key: 'completed',
      title: '已完成',
      icon: <CheckCircleOutlined />,
      color: '#52c41a',
      tasks: tasksByStatus.completed
    }
  ];

  if (loading) {
    return (
      <div style={{ textAlign: 'center', padding: '50px' }}>
        <Spin size="large" />
        <div style={{ marginTop: 16 }}>加载任务看板...</div>
      </div>
    );
  }

  return (
    <div className="task-board">
      <div style={{ marginBottom: 24 }}>
        <h2>任务看板</h2>
        <p style={{ color: '#666' }}>
          拖拽管理项目任务，智能推荐最佳执行人
        </p>
      </div>

      <div style={{ 
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit, minmax(350px, 1fr))',
        gap: 16
      }}>
        {columns.map((column) => (
          <div key={column.key} style={{ minHeight: 400 }}>
            {/* 列头 */}
            <div style={{
              padding: '12px 16px',
              backgroundColor: column.color,
              color: 'white',
              borderRadius: '8px 8px 0 0',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              fontWeight: 600
            }}>
              <Space>
                {column.icon}
                <span>{column.title}</span>
              </Space>
              <Tag color="white" style={{ color: column.color, fontWeight: 600 }}>
                {column.tasks.length}
              </Tag>
            </div>

            {/* 任务列表 */}
            <div style={{
              backgroundColor: '#f5f5f5',
              padding: 12,
              minHeight: 350,
              borderRadius: '0 0 8px 8px',
              border: `1px solid ${column.color}`,
              borderTop: 'none'
            }}>
              {column.tasks.length === 0 ? (
                <Empty 
                  description="暂无任务" 
                  image={Empty.PRESENTED_IMAGE_SIMPLE}
                  style={{ marginTop: 50 }}
                />
              ) : (
                <Space direction="vertical" style={{ width: '100%' }} size={12}>
                  {column.tasks.map((task) => (
                    <Card
                      key={task.id}
                      size="small"
                      hoverable
                      style={{
                        borderLeft: `4px solid ${getPriorityColor(task.priority)}`,
                        cursor: 'move'
                      }}
                      bodyStyle={{ padding: 12 }}
                    >
                      {/* 任务标题和优先级 */}
                      <div style={{ 
                        display: 'flex', 
                        alignItems: 'flex-start',
                        justifyContent: 'space-between',
                        marginBottom: 8
                      }}>
                        <div style={{ flex: 1, fontWeight: 600, fontSize: 14 }}>
                          {task.title}
                        </div>
                        <Tag 
                          color={getPriorityColor(task.priority)}
                          style={{ margin: 0 }}
                        >
                          {getPriorityText(task.priority)}
                        </Tag>
                      </div>

                      {/* 任务描述 */}
                      <div style={{ 
                        fontSize: 12, 
                        color: '#666',
                        marginBottom: 8,
                        overflow: 'hidden',
                        textOverflow: 'ellipsis',
                        whiteSpace: 'nowrap'
                      }}>
                        {task.description}
                      </div>

                      {/* 技能标签 */}
                      <div style={{ marginBottom: 8 }}>
                        <div style={{ fontSize: 11, color: '#999', marginBottom: 4 }}>
                          所需技能:
                        </div>
                        <Space size={4} wrap>
                          {task.required_skills.required.slice(0, 3).map((skill) => (
                            <Tag key={skill} color="blue" style={{ fontSize: 11, margin: 0 }}>
                              {skill}
                            </Tag>
                          ))}
                          {task.required_skills.required.length > 3 && (
                            <Tooltip title={task.required_skills.required.slice(3).join(', ')}>
                              <Tag style={{ fontSize: 11, margin: 0 }}>
                                +{task.required_skills.required.length - 3}
                              </Tag>
                            </Tooltip>
                          )}
                        </Space>
                      </div>

                      {/* 工时和截止日期 */}
                      <div style={{ 
                        display: 'flex',
                        justifyContent: 'space-between',
                        fontSize: 11,
                        color: '#999',
                        marginBottom: 8
                      }}>
                        <span>
                          <ClockCircleOutlined /> {task.estimated_hours}h
                        </span>
                        {task.deadline && (
                          <span>📅 {new Date(task.deadline).toLocaleDateString()}</span>
                        )}
                      </div>

                      {/* 执行人或推荐按钮 */}
                      {task.assigned_member ? (
                        <div style={{
                          backgroundColor: '#e6f7ff',
                          padding: '4px 8px',
                          borderRadius: 4,
                          fontSize: 12,
                          display: 'flex',
                          alignItems: 'center',
                          gap: 4
                        }}>
                          <UserOutlined />
                          <span>执行人: {task.assigned_member.name}</span>
                        </div>
                      ) : column.key === 'unassigned' && (
                        <Button
                          type="primary"
                          size="small"
                          icon={<ThunderboltOutlined />}
                          onClick={() => handleShowRecommend(task)}
                          block
                          ghost
                        >
                          智能推荐执行人
                        </Button>
                      )}
                    </Card>
                  ))}
                </Space>
              )}
            </div>
          </div>
        ))}
      </div>

      {/* 推荐弹窗 */}
      {selectedTask && (
        <TaskRecommendModal
          visible={recommendModalVisible}
          taskId={selectedTask.id}
          taskTitle={selectedTask.title}
          onClose={() => {
            setRecommendModalVisible(false);
            setSelectedTask(null);
          }}
          onAssigned={handleTaskAssigned}
        />
      )}
    </div>
  );
};

export default TaskBoard;
