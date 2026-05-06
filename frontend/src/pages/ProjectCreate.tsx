import { useState } from 'react'
import { 
  Card, 
  Input, 
  Button, 
  Steps, 
  Space, 
  Alert, 
  Descriptions, 
  Table, 
  Tag, 
  message,
  Spin,
  Modal,
  List,
  Progress,
  Upload,
  Divider
} from 'antd'
import { 
  EditOutlined, 
  RocketOutlined, 
  CheckCircleOutlined,
  UserOutlined,
  TrophyOutlined,
  UploadOutlined,
  FileTextOutlined
} from '@ant-design/icons'
import type { ColumnsType } from 'antd/es/table'
import type { UploadProps } from 'antd'
import axios from 'axios'

const { TextArea } = Input

// 类型定义
interface TaskInfo {
  id: number
  title: string
  description: string
  estimated_hours: number
  priority: number
  required_skills: {
    required: string[]
    optional: string[]
  }
  deadline?: string
}

interface ParsedProject {
  project_id: number
  project_name: string
  description: string
  estimated_hours: number
  core_skills: {
    required: string[]
    optional: string[]
  }
  tasks: TaskInfo[]
  tasks_count: number
}

interface LeaderCandidate {
  member_id: number
  member_name: string
  total_score: number
  skill_score: number
  workload_score: number
  leadership_score: number
  current_workload: number
  led_projects_count: number
  recommendation_reason: string
  skill_match_details: any
}

export default function ProjectCreate() {
  const [current, setCurrent] = useState(0)
  const [loading, setLoading] = useState(false)
  const [uploadLoading, setUploadLoading] = useState(false)
  const [requirementText, setRequirementText] = useState('')
  const [parsedProject, setParsedProject] = useState<ParsedProject | null>(null)
  const [candidates, setCandidates] = useState<LeaderCandidate[]>([])
  const [selectedLeader, setSelectedLeader] = useState<number | null>(null)

  // 处理PPT文件上传
  const handlePPTUpload: UploadProps['customRequest'] = async (options) => {
    const { file, onSuccess, onError } = options
    
    setUploadLoading(true)
    const formData = new FormData()
    formData.append('file', file as File)

    // 显示正在处理的消息
    const hideLoading = message.loading('正在解析PPT文件并整理项目需求描述...', 0)

    try {
      const response = await axios.post('/api/v1/projects/parse/upload-pptx', formData, {
        headers: {
          'Content-Type': 'multipart/form-data'
        }
      })

      const { extracted_text, filename, text_length } = response.data
      
      // 关闭加载提示
      hideLoading()
      
      // 自动填充到需求文本框
      setRequirementText(extracted_text)
      
      message.success(`✅ PPT解析成功！"${filename}"的内容已整理为标准项目需求格式（${text_length}字符）`, 5)
      
      if (onSuccess) {
        onSuccess(response.data)
      }
    } catch (error: any) {
      hideLoading()
      message.error(error.response?.data?.detail || 'PPT文件上传失败')
      if (onError) {
        onError(error)
      }
    } finally {
      setUploadLoading(false)
    }
  }

  // 上传前验证
  const beforeUpload = (file: File) => {
    const isPPT = file.type === 'application/vnd.openxmlformats-officedocument.presentationml.presentation' ||
                  file.type === 'application/vnd.ms-powerpoint' ||
                  file.name.toLowerCase().endsWith('.pptx') ||
                  file.name.toLowerCase().endsWith('.ppt')
    
    if (!isPPT) {
      message.error('只能上传 PPT 文件（.pptx 或 .ppt）')
      return false
    }

    const isLt200M = file.size / 1024 / 1024 < 200
    if (!isLt200M) {
      message.error('文件大小不能超过 200MB')
      return false
    }

    return true
  }

  // Step 1: 输入需求并解析
  const handleParse = async () => {
    if (!requirementText.trim() || requirementText.trim().length < 20) {
      message.warning('请输入至少20字的项目需求描述')
      return
    }

    setLoading(true)
    try {
      const response = await axios.post('/api/v1/projects/parse/', {
        requirement_text: requirementText,
        creator_id: 1, // TODO: 从用户登录信息获取
        auto_deadline: true
      })

      setParsedProject(response.data)
      message.success('项目解析成功！')
      setCurrent(1)
    } catch (error: any) {
      message.error(error.response?.data?.detail || '解析失败，请重试')
    } finally {
      setLoading(false)
    }
  }

  // Step 2: 推荐主导人
  const handleRecommendLeader = async () => {
    if (!parsedProject) return

    setLoading(true)
    try {
      const response = await axios.post('/api/v1/projects/parse/recommend-leader', {
        project_id: parsedProject.project_id,
        top_n: 5
      })

      setCandidates(response.data.candidates)
      message.success(`找到 ${response.data.total_candidates} 名推荐候选人`)
      setCurrent(2)
    } catch (error: any) {
      message.error(error.response?.data?.detail || '推荐失败，请重试')
    } finally {
      setLoading(false)
    }
  }

  // Step 3: 确认并分配主导人
  const handleConfirm = async () => {
    if (!parsedProject || !selectedLeader) {
      message.warning('请选择一位主导人')
      return
    }

    setLoading(true)
    try {
      await axios.post(
        `/api/v1/projects/parse/${parsedProject.project_id}/assign-leader/${selectedLeader}`,
        null,
        {
          params: {
            recommendation_score: candidates.find(c => c.member_id === selectedLeader)?.total_score || 0
          }
        }
      )

      Modal.success({
        title: '项目创建成功！',
        content: `项目"${parsedProject.project_name}"已创建，共拆解为 ${parsedProject.tasks_count} 个任务`,
        onOk: () => {
          // 重置表单
          setRequirementText('')
          setParsedProject(null)
          setCandidates([])
          setSelectedLeader(null)
          setCurrent(0)
        }
      })
    } catch (error: any) {
      message.error(error.response?.data?.detail || '分配主导人失败')
    } finally {
      setLoading(false)
    }
  }

  // 任务表格列定义
  const taskColumns: ColumnsType<TaskInfo> = [
    {
      title: '任务名称',
      dataIndex: 'title',
      key: 'title',
      width: '25%',
    },
    {
      title: '描述',
      dataIndex: 'description',
      key: 'description',
      width: '35%',
      ellipsis: true,
    },
    {
      title: '工时',
      dataIndex: 'estimated_hours',
      key: 'estimated_hours',
      width: '10%',
      render: (hours: number) => `${hours}h`,
    },
    {
      title: '优先级',
      dataIndex: 'priority',
      key: 'priority',
      width: '10%',
      render: (priority: number) => (
        <Tag color={priority <= 2 ? 'red' : priority <= 3 ? 'orange' : 'blue'}>
          P{priority}
        </Tag>
      ),
    },
    {
      title: '必备技能',
      dataIndex: ['required_skills', 'required'],
      key: 'required',
      width: '20%',
      render: (skills: string[]) => (
        <>
          {skills.map(skill => (
            <Tag key={skill} color="blue">{skill}</Tag>
          ))}
        </>
      ),
    },
  ]

  const steps = [
    {
      title: '输入需求',
      icon: <EditOutlined />,
    },
    {
      title: '解析结果',
      icon: <RocketOutlined />,
    },
    {
      title: '选择主导人',
      icon: <UserOutlined />,
    },
  ]

  return (
    <div style={{ padding: '24px', maxWidth: '1400px', margin: '0 auto' }}>
      <h1>创建项目 - 智能解析</h1>

      <Steps current={current} items={steps} style={{ marginBottom: '32px' }} />

      {/* Step 0: 输入需求 */}
      {current === 0 && (
        <Card>
          <Space direction="vertical" style={{ width: '100%' }} size="large">
            <div>
              <h3>📝 项目需求描述</h3>
              <Alert
                message="支持上传PPT文件，AI将自动整理为标准项目需求格式，然后智能解析并拆解为可执行任务"
                type="info"
                style={{ marginBottom: '16px' }}
                showIcon
              />

              {/* PPT文件上传 */}
              <div style={{ marginBottom: '16px' }}>
                <Upload
                  customRequest={handlePPTUpload}
                  beforeUpload={beforeUpload}
                  showUploadList={false}
                  accept=".ppt,.pptx"
                  disabled={uploadLoading}
                >
                  <Button
                    icon={<UploadOutlined />}
                    loading={uploadLoading}
                    style={{ marginRight: '12px' }}
                  >
                    {uploadLoading ? '解析中...' : '上传PPT文件'}
                  </Button>
                </Upload>
                <span style={{ color: '#8c8c8c', fontSize: '13px' }}>
                  <FileTextOutlined /> 支持 .pptx 和 .ppt 格式，最大200MB，AI自动整理为标准项目需求格式
                </span>
              </div>

              <Divider style={{ margin: '12px 0' }}>或手动输入</Divider>

              <TextArea
                rows={12}
                placeholder={`请详细描述项目需求，包括：
1. 项目概述（核心玩法、技术要求）
2. 功能需求（需要实现哪些系统）
3. 美术需求（风格、资源）
4. 时间和工时估算

示例：
【项目需求】制作一款2D横版动作冒险游戏原型
核心玩法：玩家控制角色在地牢中探索，使用近战武器和魔法技能击败敌人...
技术要求：Unity 2D开发，包含基础战斗系统、简单AI...`}
                value={requirementText}
                onChange={(e) => setRequirementText(e.target.value)}
              />
            </div>

            <Button
              type="primary"
              size="large"
              icon={<RocketOutlined />}
              onClick={handleParse}
              loading={loading}
              disabled={requirementText.trim().length < 20}
              block
            >
              智能解析需求
            </Button>
          </Space>
        </Card>
      )}

      {/* Step 1: 解析结果 */}
      {current === 1 && parsedProject && (
        <Spin spinning={loading}>
          <Space direction="vertical" style={{ width: '100%' }} size="large">
            <Card title="📊 项目基本信息">
              <Descriptions column={2} bordered>
                <Descriptions.Item label="项目名称" span={2}>
                  <strong>{parsedProject.project_name}</strong>
                </Descriptions.Item>
                <Descriptions.Item label="项目描述" span={2}>
                  {parsedProject.description}
                </Descriptions.Item>
                <Descriptions.Item label="预估总工时">
                  {parsedProject.estimated_hours} 小时
                </Descriptions.Item>
                <Descriptions.Item label="任务数量">
                  {parsedProject.tasks_count} 个任务
                </Descriptions.Item>
                <Descriptions.Item label="必备技能" span={2}>
                  {parsedProject.core_skills.required.map(skill => (
                    <Tag key={skill} color="red">{skill}</Tag>
                  ))}
                </Descriptions.Item>
                <Descriptions.Item label="可选技能" span={2}>
                  {parsedProject.core_skills.optional.map(skill => (
                    <Tag key={skill} color="orange">{skill}</Tag>
                  ))}
                </Descriptions.Item>
              </Descriptions>
            </Card>

            <Card title="📋 任务拆解列表">
              <Table
                columns={taskColumns}
                dataSource={parsedProject.tasks}
                rowKey="id"
                pagination={{ pageSize: 10 }}
                size="small"
              />
            </Card>

            <Space style={{ width: '100%', justifyContent: 'space-between' }}>
              <Button onClick={() => setCurrent(0)}>返回修改</Button>
              <Button
                type="primary"
                icon={<UserOutlined />}
                onClick={handleRecommendLeader}
                loading={loading}
              >
                推荐项目主导人
              </Button>
            </Space>
          </Space>
        </Spin>
      )}

      {/* Step 2: 选择主导人 */}
      {current === 2 && (
        <Spin spinning={loading}>
          <Space direction="vertical" style={{ width: '100%' }} size="large">
            <Card title="👥 主导人推荐（按综合评分排序）">
              <List
                grid={{ gutter: 16, xs: 1, sm: 1, md: 2, lg: 2, xl: 3 }}
                dataSource={candidates}
                renderItem={(candidate) => (
                  <List.Item>
                    <Card
                      hoverable
                      onClick={() => setSelectedLeader(candidate.member_id)}
                      style={{
                        border: selectedLeader === candidate.member_id ? '2px solid #1890ff' : '1px solid #d9d9d9'
                      }}
                    >
                      <Space direction="vertical" style={{ width: '100%' }} size="small">
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                          <strong style={{ fontSize: '16px' }}>{candidate.member_name}</strong>
                          {selectedLeader === candidate.member_id && (
                            <CheckCircleOutlined style={{ color: '#1890ff', fontSize: '20px' }} />
                          )}
                        </div>

                        <div>
                          <TrophyOutlined style={{ color: '#faad14' }} /> 综合评分：
                          <strong style={{ fontSize: '18px', color: '#1890ff', marginLeft: '8px' }}>
                            {candidate.total_score.toFixed(1)}
                          </strong> / 100
                        </div>

                        <div>
                          <Progress
                            percent={candidate.skill_score}
                            size="small"
                            format={() => `技能 ${candidate.skill_score.toFixed(0)}`}
                            strokeColor="#52c41a"
                          />
                          <Progress
                            percent={candidate.workload_score}
                            size="small"
                            format={() => `负载 ${candidate.workload_score.toFixed(0)}`}
                            strokeColor="#1890ff"
                          />
                          <Progress
                            percent={candidate.leadership_score}
                            size="small"
                            format={() => `经验 ${candidate.leadership_score.toFixed(0)}`}
                            strokeColor="#faad14"
                          />
                        </div>

                        <div style={{ fontSize: '12px', color: '#888' }}>
                          主导项目：{candidate.led_projects_count} 个 | 
                          当前负载：{candidate.current_workload.toFixed(1)}h
                        </div>

                        <Alert
                          message="推荐理由"
                          description={candidate.recommendation_reason}
                          type="info"
                          showIcon
                          style={{ fontSize: '12px' }}
                        />
                      </Space>
                    </Card>
                  </List.Item>
                )}
              />
            </Card>

            <Space style={{ width: '100%', justifyContent: 'space-between' }}>
              <Button onClick={() => setCurrent(1)}>返回上一步</Button>
              <Button
                type="primary"
                icon={<CheckCircleOutlined />}
                onClick={handleConfirm}
                loading={loading}
                disabled={!selectedLeader}
              >
                确认创建项目
              </Button>
            </Space>
          </Space>
        </Spin>
      )}
    </div>
  )
}