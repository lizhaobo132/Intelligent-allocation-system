import { useState, useEffect } from 'react'
import {
  Card,
  Table,
  Button,
  Space,
  Tag,
  Modal,
  Form,
  Input,
  InputNumber,
  Select,
  message,
  Drawer,
  Descriptions,
  Progress,
  Tooltip,
  Popconfirm
} from 'antd'
import {
  PlusOutlined,
  EditOutlined,
  EyeOutlined,
  TrophyOutlined,
  UserOutlined,
  DeleteOutlined
} from '@ant-design/icons'
import type { ColumnsType } from 'antd/es/table'
import axios from 'axios'

const API_BASE = '/api/v1'

// 类型定义
interface Member {
  id: number
  name: string
  email: string
  department: string
  position: string
  status: string
  comprehensive_experience: number
  model_making: number
  atmosphere_control: number
  engine_foundation: number
  business_function: number
  ai_capability: number
  current_workload_hours: number
  max_workload_hours: number
  tasks_completed: number
  tasks_in_progress: number
}

interface GameSkills {
  comprehensive_experience: number
  model_making: number
  atmosphere_control: number
  engine_foundation: number
  business_function: number
  ai_capability: number
}

export default function MemberManagement() {
  const [members, setMembers] = useState<Member[]>([])
  const [loading, setLoading] = useState(false)
  const [isAddModalOpen, setIsAddModalOpen] = useState(false)
  const [isEditModalOpen, setIsEditModalOpen] = useState(false)
  const [isSkillDrawerOpen, setIsSkillDrawerOpen] = useState(false)
  const [selectedMember, setSelectedMember] = useState<Member | null>(null)
  const [form] = Form.useForm()
  const [editForm] = Form.useForm()
  const [skillForm] = Form.useForm()

  // 加载成员列表
  const loadMembers = async () => {
    setLoading(true)
    try {
      const response = await axios.get(`${API_BASE}/members/`)
      setMembers(response.data)
    } catch (error: any) {
      message.error('加载成员列表失败')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadMembers()
  }, [])

  // 添加成员
  const handleAddMember = async (values: any) => {
    try {
      await axios.post(`${API_BASE}/members/`, {
        name: values.name,
        email: values.email,
        department: values.department || '未分配',
        position: values.position || '成员',
        status: 'active',
        max_workload_hours: values.max_workload_hours || 160,
        comprehensive_experience: values.comprehensive_experience || 50,
        model_making: values.model_making || 50,
        atmosphere_control: values.atmosphere_control || 50,
        engine_foundation: values.engine_foundation || 50,
        business_function: values.business_function || 50,
        ai_capability: values.ai_capability || 50,
        personality_type: values.personality_type,
        team_role: values.team_role,
        task_capacity: values.task_capacity || 5,
        skills: []
      })
      message.success('成员添加成功')
      setIsAddModalOpen(false)
      form.resetFields()
      loadMembers()
    } catch (error: any) {
      message.error(error.response?.data?.detail || '添加失败')
    }
  }

  // 更新成员游戏技能
  const handleUpdateSkills = async (values: GameSkills) => {
    if (!selectedMember) return

    try {
      await axios.patch(`${API_BASE}/members/${selectedMember.id}/game-skills`, values)
      message.success('技能更新成功')
      setIsSkillDrawerOpen(false)
      loadMembers()
    } catch (error: any) {
      message.error(error.response?.data?.detail || '更新失败')
    }
  }

  // 打开编辑成员对话框
  const openEditModal = (member: Member) => {
    setSelectedMember(member)
    editForm.setFieldsValue({
      name: member.name,
      email: member.email,
      department: member.department,
      position: member.position,
      status: member.status,
      max_workload_hours: member.max_workload_hours
    })
    setIsEditModalOpen(true)
  }

  // 更新成员基本信息
  const handleEditMember = async (values: any) => {
    if (!selectedMember) return

    try {
      await axios.patch(`${API_BASE}/members/${selectedMember.id}`, values)
      message.success('成员信息更新成功')
      setIsEditModalOpen(false)
      loadMembers()
    } catch (error: any) {
      message.error(error.response?.data?.detail || '更新失败')
    }
  }

  // 删除成员
  const handleDeleteMember = async (memberId: number, memberName: string) => {
    try {
      await axios.delete(`${API_BASE}/members/${memberId}`)
      message.success(`成员"${memberName}"已删除`)
      loadMembers()
    } catch (error: any) {
      message.error(error.response?.data?.detail || '删除失败')
    }
  }

  // 打开技能编辑抽屉
  const openSkillDrawer = (member: Member) => {
    setSelectedMember(member)
    skillForm.setFieldsValue({
      comprehensive_experience: member.comprehensive_experience,
      model_making: member.model_making,
      atmosphere_control: member.atmosphere_control,
      engine_foundation: member.engine_foundation,
      business_function: member.business_function,
      ai_capability: member.ai_capability
    })
    setIsSkillDrawerOpen(true)
  }

  // 获取技能等级颜色
  const getSkillColor = (score: number): string => {
    if (score >= 80) return '#52c41a'
    if (score >= 60) return '#1890ff'
    if (score >= 40) return '#faad14'
    return '#ff4d4f'
  }

  // 表格列定义
  const columns: ColumnsType<Member> = [
    {
      title: '姓名',
      dataIndex: 'name',
      key: 'name',
      fixed: 'left',
      width: 120,
      render: (text: string) => (
        <Space>
          <UserOutlined />
          <strong>{text}</strong>
        </Space>
      )
    },
    {
      title: '邮箱',
      dataIndex: 'email',
      key: 'email',
      width: 200
    },
    {
      title: '部门',
      dataIndex: 'department',
      key: 'department',
      width: 120,
      render: (dept: string) => <Tag color="blue">{dept}</Tag>
    },
    {
      title: '职位',
      dataIndex: 'position',
      key: 'position',
      width: 120
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      width: 100,
      render: (status: string) => (
        <Tag color={status === 'active' ? 'green' : 'red'}>
          {status === 'active' ? '在职' : '离职'}
        </Tag>
      )
    },
    {
      title: '综合经验',
      dataIndex: 'comprehensive_experience',
      key: 'comprehensive_experience',
      width: 120,
      render: (score: number) => (
        <Progress
          percent={score}
          size="small"
          strokeColor={getSkillColor(score)}
          format={() => `${score}`}
        />
      )
    },
    {
      title: '引擎基础',
      dataIndex: 'engine_foundation',
      key: 'engine_foundation',
      width: 120,
      render: (score: number) => (
        <Progress
          percent={score}
          size="small"
          strokeColor={getSkillColor(score)}
          format={() => `${score}`}
        />
      )
    },
    {
      title: '业务功能',
      dataIndex: 'business_function',
      key: 'business_function',
      width: 120,
      render: (score: number) => (
        <Progress
          percent={score}
          size="small"
          strokeColor={getSkillColor(score)}
          format={() => `${score}`}
        />
      )
    },
    {
      title: '当前负载',
      dataIndex: 'current_workload_hours',
      key: 'workload',
      width: 120,
      render: (current: number, record: Member) => {
        const percentage = (current / record.max_workload_hours) * 100
        return (
          <Tooltip title={`${current}h / ${record.max_workload_hours}h`}>
            <Progress
              percent={percentage}
              size="small"
              status={percentage > 80 ? 'exception' : 'normal'}
              format={() => `${current}h`}
            />
          </Tooltip>
        )
      }
    },
    {
      title: '任务统计',
      key: 'tasks',
      width: 120,
      render: (_: any, record: Member) => (
        <Space>
          <Tag color="green">已完成: {record.tasks_completed}</Tag>
          <Tag color="blue">进行中: {record.tasks_in_progress}</Tag>
        </Space>
      )
    },
    {
      title: '操作',
      key: 'action',
      fixed: 'right',
      width: 280,
      render: (_: any, record: Member) => (
        <Space size="small">
          <Tooltip title="编辑基本信息">
            <Button
              icon={<EditOutlined />}
              size="small"
              onClick={() => openEditModal(record)}
            >
              编辑
            </Button>
          </Tooltip>
          <Tooltip title="编辑技能">
            <Button
              type="primary"
              icon={<TrophyOutlined />}
              size="small"
              onClick={() => openSkillDrawer(record)}
            >
              技能
            </Button>
          </Tooltip>
          <Tooltip title="查看详情">
            <Button icon={<EyeOutlined />} size="small">
              详情
            </Button>
          </Tooltip>
          <Popconfirm
            title="确认删除"
            description={`确定要删除成员"${record.name}"吗？此操作将把成员状态设为离职。`}
            onConfirm={() => handleDeleteMember(record.id, record.name)}
            okText="确定"
            cancelText="取消"
            okButtonProps={{ danger: true }}
          >
            <Tooltip title="删除">
              <Button
                danger
                icon={<DeleteOutlined />}
                size="small"
              />
            </Tooltip>
          </Popconfirm>
        </Space>
      )
    }
  ]

  return (
    <div style={{ padding: '24px' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
        <h1>成员管理</h1>
        <Button
          type="primary"
          icon={<PlusOutlined />}
          size="large"
          onClick={() => setIsAddModalOpen(true)}
        >
          添加成员
        </Button>
      </div>

      <Card>
        <Table
          columns={columns}
          dataSource={members}
          rowKey="id"
          loading={loading}
          scroll={{ x: 1500 }}
          pagination={{
            pageSize: 10,
            showTotal: (total) => `共 ${total} 名成员`,
            showSizeChanger: true
          }}
        />
      </Card>

      {/* 添加成员对话框 */}
      <Modal
        title="添加新成员"
        open={isAddModalOpen}
        onCancel={() => {
          setIsAddModalOpen(false)
          form.resetFields()
        }}
        onOk={() => form.submit()}
        width={800}
        okText="确认添加"
        cancelText="取消"
      >
        <Form
          form={form}
          layout="vertical"
          onFinish={handleAddMember}
        >
          <h3>📝 基本信息</h3>
          <Form.Item
            label="姓名"
            name="name"
            rules={[{ required: true, message: '请输入姓名' }]}
          >
            <Input placeholder="请输入成员姓名" />
          </Form.Item>

          <Form.Item
            label="邮箱"
            name="email"
            rules={[
              { required: true, message: '请输入邮箱' },
              { type: 'email', message: '请输入有效的邮箱地址' }
            ]}
          >
            <Input placeholder="example@company.com" />
          </Form.Item>

          <Space style={{ width: '100%' }} size="large">
            <Form.Item label="部门" name="department" style={{ width: 200 }}>
              <Input placeholder="如：游戏开发部" />
            </Form.Item>

            <Form.Item label="职位" name="position" style={{ width: 200 }}>
              <Input placeholder="如：Unity工程师" />
            </Form.Item>

            <Form.Item label="最大工作时长" name="max_workload_hours" style={{ width: 150 }}>
              <InputNumber
                min={1}
                max={300}
                placeholder="160"
                addonAfter="小时/月"
              />
            </Form.Item>
          </Space>

          <h3 style={{ marginTop: '24px' }}>🎮 游戏开发技能评分（0-100分）</h3>
          <Space style={{ width: '100%' }} wrap>
            <Form.Item label="综合经验" name="comprehensive_experience">
              <InputNumber min={0} max={100} defaultValue={50} />
            </Form.Item>

            <Form.Item label="模型制作" name="model_making">
              <InputNumber min={0} max={100} defaultValue={50} />
            </Form.Item>

            <Form.Item label="氛围把控" name="atmosphere_control">
              <InputNumber min={0} max={100} defaultValue={50} />
            </Form.Item>

            <Form.Item label="引擎基础" name="engine_foundation">
              <InputNumber min={0} max={100} defaultValue={50} />
            </Form.Item>

            <Form.Item label="业务功能" name="business_function">
              <InputNumber min={0} max={100} defaultValue={50} />
            </Form.Item>

            <Form.Item label="AI能力" name="ai_capability">
              <InputNumber min={0} max={100} defaultValue={50} />
            </Form.Item>
          </Space>

          <h3 style={{ marginTop: '24px' }}>👤 其他信息（可选）</h3>
          <Space style={{ width: '100%' }} size="large">
            <Form.Item label="性格类型" name="personality_type">
              <Input placeholder="如：INTP" />
            </Form.Item>

            <Form.Item label="团队角色" name="team_role">
              <Input placeholder="如：技术专家" />
            </Form.Item>

            <Form.Item label="任务容量" name="task_capacity">
              <InputNumber min={1} max={20} defaultValue={5} />
            </Form.Item>
          </Space>
        </Form>
      </Modal>

      {/* 编辑成员对话框 */}
      <Modal
        title="编辑成员信息"
        open={isEditModalOpen}
        onCancel={() => {
          setIsEditModalOpen(false)
          editForm.resetFields()
          setSelectedMember(null)
        }}
        onOk={() => editForm.submit()}
        width={600}
        okText="确认更新"
        cancelText="取消"
      >
        <Form
          form={editForm}
          layout="vertical"
          onFinish={handleEditMember}
        >
          <Form.Item
            label="姓名"
            name="name"
            rules={[{ required: true, message: '请输入姓名' }]}
          >
            <Input placeholder="请输入成员姓名" />
          </Form.Item>

          <Form.Item
            label="邮箱"
            name="email"
            rules={[
              { required: true, message: '请输入邮箱' },
              { type: 'email', message: '请输入有效的邮箱地址' }
            ]}
          >
            <Input placeholder="example@company.com" />
          </Form.Item>

          <Form.Item label="部门" name="department">
            <Input placeholder="如：游戏开发部" />
          </Form.Item>

          <Form.Item label="职位" name="position">
            <Input placeholder="如：Unity工程师" />
          </Form.Item>

          <Form.Item label="状态" name="status">
            <Select>
              <Select.Option value="active">在职</Select.Option>
              <Select.Option value="inactive">离职</Select.Option>
            </Select>
          </Form.Item>

          <Form.Item label="最大工作时长（小时/月）" name="max_workload_hours">
            <InputNumber
              min={1}
              max={300}
              style={{ width: '100%' }}
              addonAfter="小时"
            />
          </Form.Item>
        </Form>
      </Modal>

      {/* 技能编辑抽屉 */}
      <Drawer
        title={
          <Space>
            <TrophyOutlined style={{ color: '#faad14' }} />
            <span>编辑 {selectedMember?.name} 的游戏技能评分</span>
          </Space>
        }
        open={isSkillDrawerOpen}
        onClose={() => setIsSkillDrawerOpen(false)}
        width={500}
        footer={
          <Space style={{ float: 'right' }}>
            <Button onClick={() => setIsSkillDrawerOpen(false)}>取消</Button>
            <Button type="primary" onClick={() => skillForm.submit()}>
              保存更新
            </Button>
          </Space>
        }
      >
        {selectedMember && (
          <>
            <Descriptions column={1} bordered size="small" style={{ marginBottom: '24px' }}>
              <Descriptions.Item label="姓名">{selectedMember.name}</Descriptions.Item>
              <Descriptions.Item label="部门">{selectedMember.department}</Descriptions.Item>
              <Descriptions.Item label="职位">{selectedMember.position}</Descriptions.Item>
            </Descriptions>

            <Form
              form={skillForm}
              layout="vertical"
              onFinish={handleUpdateSkills}
            >
              <Form.Item
                label="综合经验"
                name="comprehensive_experience"
                tooltip="游戏设计整体把控、系统架构能力"
              >
                <InputNumber
                  min={0}
                  max={100}
                  style={{ width: '100%' }}
                  addonAfter="分"
                />
              </Form.Item>

              <Form.Item
                label="模型制作"
                name="model_making"
                tooltip="3D建模、角色设计、场景美术"
              >
                <InputNumber
                  min={0}
                  max={100}
                  style={{ width: '100%' }}
                  addonAfter="分"
                />
              </Form.Item>

              <Form.Item
                label="氛围把控"
                name="atmosphere_control"
                tooltip="UI/UX设计、音效配乐、视觉特效"
              >
                <InputNumber
                  min={0}
                  max={100}
                  style={{ width: '100%' }}
                  addonAfter="分"
                />
              </Form.Item>

              <Form.Item
                label="引擎基础"
                name="engine_foundation"
                tooltip="Unity/Unreal核心功能、性能优化、底层逻辑"
              >
                <InputNumber
                  min={0}
                  max={100}
                  style={{ width: '100%' }}
                  addonAfter="分"
                />
              </Form.Item>

              <Form.Item
                label="业务功能"
                name="business_function"
                tooltip="游戏逻辑实现、系统开发、数据流设计"
              >
                <InputNumber
                  min={0}
                  max={100}
                  style={{ width: '100%' }}
                  addonAfter="分"
                />
              </Form.Item>

              <Form.Item
                label="AI能力"
                name="ai_capability"
                tooltip="敌人AI、寻路算法、程序化生成、机器学习应用"
              >
                <InputNumber
                  min={0}
                  max={100}
                  style={{ width: '100%' }}
                  addonAfter="分"
                />
              </Form.Item>
            </Form>
          </>
        )}
      </Drawer>
    </div>
  )
}
