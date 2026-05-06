import { useState, useEffect } from 'react'
import {
  Card,
  Table,
  Button,
  Space,
  Tag,
  Modal,
  Descriptions,
  Progress,
  Alert,
  Select,
  message,
  Row,
  Col,
  Statistic,
  Tooltip,
  Badge
} from 'antd'
import {
  ThunderboltOutlined,
  UserAddOutlined,
  CheckCircleOutlined,
  ClockCircleOutlined,
  TrophyOutlined,
  QuestionCircleOutlined
} from '@ant-design/icons'
import type { ColumnsType } from 'antd/es/table'
import axios from 'axios'

const API_BASE = 'http://localhost:8000/api/v1'

// 类型定义
interface Task {
  id: number
  title: string
  description: string
  status: string
  estimated_hours: number
  priority: number
  deadline: string
  project_id: number
  required_skills?: {
    required: string[]
    optional: string[]
  }
}

interface MemberRecommendation {
  member_id: number
  member_name: string
  department: string
  position: string
  total_score: number
  score_breakdown: {
    skill_match: number
    efficiency: number
    workload: number
    growth: number
  }
  current_workload: number
  workload_rate: number
  tasks_completed: number
  recommendation_reason: string
  is_overloaded: boolean
}

export default function TaskAllocation() {
  const [tasks, setTasks] = useState<Task[]>([])
  const [loading, setLoading] = useState(false)
  const [selectedTask, setSelectedTask] = useState<Task | null>(null)
  const [recommendations, setRecommendations] = useState<MemberRecommendation[]>([])
  const [isRecommendModalOpen, setIsRecommendModalOpen] = useState(false)
  const [selectedMember, setSelectedMember] = useState<number | null>(null)
  const [statusFilter, setStatusFilter] = useState<string>('unassigned')

  // 加载任务列表
  const loadTasks = async (status?: string) => {
    setLoading(true)
    try {
      const params: any = {}
      if (status) {
        params.status_filter = status
      }
      const response = await axios.get(`${API_BASE}/tasks/`, { params })
      setTasks(response.data.tasks || [])
    } catch (error: any) {
      message.error('加载任务列表失败')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadTasks(statusFilter)
  }, [statusFilter])

  // 推荐成员
  const handleRecommend = async (task: Task) => {
    setSelectedTask(task)
    setLoading(true)
    try {
      const response = await axios.get(
        `${API_BASE}/tasks/${task.id}/recommend?top_n=5`
      )
      setRecommendations(response.data.recommendations || [])
      setIsRecommendModalOpen(true)
    } catch (error: any) {
      message.error(error.response?.data?.detail || '推荐失败')
    } finally {
      setLoading(false)
    }
  }

  // 确认分配
  const handleAssign = async () => {
    if (!selectedTask || !selectedMember) {
      message.warning('请选择一位成员')
      return
    }

    const selectedRecommendation = recommendations.find(
      r => r.member_id === selectedMember
    )

    try {
      await axios.post(`${API_BASE}/tasks/assign`, {
        task_id: selectedTask.id,
        member_id: selectedMember,
        assigned_by: 1, // TODO: 从用户登录信息获取
        match_score: selectedRecommendation?.total_score || 0
      })

      Modal.success({
        title: '分配成功！',
        content: `任务"${selectedTask.title}"已成功分配给${selectedRecommendation?.member_name}`,
        onOk: () => {
          setIsRecommendModalOpen(false)
          setSelectedMember(null)
          loadTasks(statusFilter)
        }
      })
    } catch (error: any) {
      message.error(error.response?.data?.detail || '分配失败')
    }
  }

  // 获取状态标签
  const getStatusTag = (status: string) => {
    const statusMap: Record<string, { color: string; text: string }> = {
      unassigned: { color: 'default', text: '未分配' },
      assigned: { color: 'blue', text: '已分配' },
      in_progress: { color: 'processing', text: '进行中' },
      completed: { color: 'success', text: '已完成' },
      blocked: { color: 'error', text: '受阻' }
    }
    const config = statusMap[status] || { color: 'default', text: status }
    return <Tag color={config.color}>{config.text}</Tag>
  }

  // 获取优先级标签
  const getPriorityTag = (priority: number) => {
    if (priority <= 2) return <Tag color="red">P{priority} 紧急</Tag>
    if (priority === 3) return <Tag color="orange">P{priority} 重要</Tag>
    return <Tag color="blue">P{priority} 普通</Tag>
  }

  // 任务表格列定义
  const taskColumns: ColumnsType<Task> = [
    {
      title: '任务标题',
      dataIndex: 'title',
      key: 'title',
      width: '30%',
      render: (text: string) => <strong>{text}</strong>
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      width: '10%',
      render: (status: string) => getStatusTag(status)
    },
    {
      title: '优先级',
      dataIndex: 'priority',
      key: 'priority',
      width: '10%',
      render: (priority: number) => getPriorityTag(priority)
    },
    {
      title: '预估工时',
      dataIndex: 'estimated_hours',
      key: 'estimated_hours',
      width: '10%',
      render: (hours: number) => `${hours}小时`
    },
    {
      title: '所需技能',
      dataIndex: 'required_skills',
      key: 'required_skills',
      width: '20%',
      render: (skills: any) => {
        if (!skills || !skills.required) return '-'
        return (
          <>
            {skills.required.slice(0, 2).map((skill: string) => (
              <Tag key={skill} color="blue">{skill}</Tag>
            ))}
            {skills.required.length > 2 && (
              <Tag>+{skills.required.length - 2}</Tag>
            )}
          </>
        )
      }
    },
    {
      title: '操作',
      key: 'action',
      width: '15%',
      render: (_: any, record: Task) => (
        <Button
          type="primary"
          icon={<ThunderboltOutlined />}
          size="small"
          onClick={() => handleRecommend(record)}
          disabled={record.status !== 'unassigned'}
        >
          推荐成员
        </Button>
      )
    }
  ]

  return (
    <div style={{ padding: '24px' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
        <h1>任务智能分配</h1>
        <Space>
          <span>任务状态：</span>
          <Select
            value={statusFilter}
            onChange={setStatusFilter}
            style={{ width: 150 }}
            options={[
              { label: '未分配', value: 'unassigned' },
              { label: '已分配', value: 'assigned' },
              { label: '进行中', value: 'in_progress' },
              { label: '已完成', value: 'completed' },
              { label: '全部', value: '' }
            ]}
          />
        </Space>
      </div>

      <Card>
        <Table
          columns={taskColumns}
          dataSource={tasks}
          rowKey="id"
          loading={loading}
          pagination={{
            pageSize: 10,
            showTotal: (total) => `共 ${total} 个任务`
          }}
        />
      </Card>

      {/* 成员推荐Modal */}
      <Modal
        title={
          <Space>
            <ThunderboltOutlined style={{ color: '#1890ff' }} />
            <span>智能推荐成员 - {selectedTask?.title}</span>
          </Space>
        }
        open={isRecommendModalOpen}
        onCancel={() => {
          setIsRecommendModalOpen(false)
          setSelectedMember(null)
        }}
        width={1000}
        footer={
          <Space>
            <Button onClick={() => setIsRecommendModalOpen(false)}>取消</Button>
            <Button
              type="primary"
              icon={<UserAddOutlined />}
              onClick={handleAssign}
              disabled={!selectedMember}
            >
              确认分配
            </Button>
          </Space>
        }
      >
        {selectedTask && (
          <>
            <Alert
              message="任务信息"
              description={
                <Descriptions column={2} size="small">
                  <Descriptions.Item label="预估工时">
                    {selectedTask.estimated_hours} 小时
                  </Descriptions.Item>
                  <Descriptions.Item label="优先级">
                    {getPriorityTag(selectedTask.priority)}
                  </Descriptions.Item>
                  <Descriptions.Item label="必备技能" span={2}>
                    {selectedTask.required_skills?.required?.map(skill => (
                      <Tag key={skill} color="red">{skill}</Tag>
                    ))}
                  </Descriptions.Item>
                  <Descriptions.Item label="可选技能" span={2}>
                    {selectedTask.required_skills?.optional?.map(skill => (
                      <Tag key={skill} color="orange">{skill}</Tag>
                    ))}
                  </Descriptions.Item>
                </Descriptions>
              }
              type="info"
              style={{ marginBottom: '24px' }}
            />

            <h3 style={{ marginBottom: '16px' }}>
              推荐成员列表（按匹配度排序）
              <Tooltip title="算法权重：技能40% + 效率30% + 负载20% + 成长10%">
                <QuestionCircleOutlined style={{ marginLeft: '8px', color: '#999' }} />
              </Tooltip>
            </h3>

            <Row gutter={[16, 16]}>
              {recommendations.map((rec) => (
                <Col span={24} key={rec.member_id}>
                  <Card
                    hoverable
                    onClick={() => setSelectedMember(rec.member_id)}
                    style={{
                      border: selectedMember === rec.member_id ? '2px solid #1890ff' : '1px solid #d9d9d9',
                      cursor: 'pointer'
                    }}
                    bodyStyle={{ padding: '16px' }}
                  >
                    <Row gutter={16}>
                      <Col span={6}>
                        <div style={{ display: 'flex', alignItems: 'center', height: '100%' }}>
                          <div>
                            <div style={{ display: 'flex', alignItems: 'center', marginBottom: '8px' }}>
                              <strong style={{ fontSize: '16px' }}>{rec.member_name}</strong>
                              {selectedMember === rec.member_id && (
                                <CheckCircleOutlined style={{ color: '#1890ff', fontSize: '20px', marginLeft: '8px' }} />
                              )}
                              {rec.is_overloaded && (
                                <Badge count="负载高" style={{ backgroundColor: '#ff4d4f', marginLeft: '8px' }} />
                              )}
                            </div>
                            <div style={{ fontSize: '12px', color: '#666' }}>
                              {rec.department} | {rec.position}
                            </div>
                            <div style={{ marginTop: '8px' }}>
                              <TrophyOutlined style={{ color: '#faad14' }} /> 综合评分：
                              <strong style={{ fontSize: '20px', color: '#1890ff', marginLeft: '8px' }}>
                                {rec.total_score.toFixed(1)}
                              </strong> / 100
                            </div>
                          </div>
                        </div>
                      </Col>

                      <Col span={10}>
                        <div style={{ fontSize: '12px', marginBottom: '8px' }}>评分明细：</div>
                        <Space direction="vertical" style={{ width: '100%' }} size="small">
                          <div>
                            <span style={{ display: 'inline-block', width: '60px' }}>技能匹配</span>
                            <Progress
                              percent={rec.score_breakdown.skill_match}
                              size="small"
                              strokeColor="#52c41a"
                              style={{ width: '200px', display: 'inline-block' }}
                            />
                          </div>
                          <div>
                            <span style={{ display: 'inline-block', width: '60px' }}>历史效率</span>
                            <Progress
                              percent={rec.score_breakdown.efficiency}
                              size="small"
                              strokeColor="#1890ff"
                              style={{ width: '200px', display: 'inline-block' }}
                            />
                          </div>
                          <div>
                            <span style={{ display: 'inline-block', width: '60px' }}>负载均衡</span>
                            <Progress
                              percent={rec.score_breakdown.workload}
                              size="small"
                              strokeColor="#faad14"
                              style={{ width: '200px', display: 'inline-block' }}
                            />
                          </div>
                          <div>
                            <span style={{ display: 'inline-block', width: '60px' }}>成长潜力</span>
                            <Progress
                              percent={rec.score_breakdown.growth}
                              size="small"
                              strokeColor="#722ed1"
                              style={{ width: '200px', display: 'inline-block' }}
                            />
                          </div>
                        </Space>
                      </Col>

                      <Col span={8}>
                        <Space direction="vertical" style={{ width: '100%' }} size="small">
                          <Statistic
                            title="当前负载"
                            value={rec.workload_rate}
                            suffix="%"
                            precision={1}
                            valueStyle={{ 
                              fontSize: '16px',
                              color: rec.workload_rate > 80 ? '#ff4d4f' : '#52c41a'
                            }}
                          />
                          <div style={{ fontSize: '12px', color: '#666' }}>
                            <ClockCircleOutlined /> {rec.current_workload.toFixed(1)} 小时
                          </div>
                          <div style={{ fontSize: '12px', color: '#666' }}>
                            <CheckCircleOutlined /> 已完成 {rec.tasks_completed} 个任务
                          </div>
                        </Space>
                      </Col>
                    </Row>

                    <Alert
                      message="推荐理由"
                      description={rec.recommendation_reason}
                      type={rec.total_score >= 80 ? 'success' : rec.is_overloaded ? 'warning' : 'info'}
                      showIcon
                      style={{ marginTop: '16px', fontSize: '13px' }}
                    />
                  </Card>
                </Col>
              ))}
            </Row>
          </>
        )}
      </Modal>
    </div>
  )
}