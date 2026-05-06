/**
 * 任务推荐成员弹窗
 */
import React, { useEffect, useState } from 'react';
import { Modal, List, Avatar, Progress, Button, Tag, Spin, message } from 'antd';
import { UserOutlined, TrophyOutlined, ThunderboltOutlined, ClockCircleOutlined } from '@ant-design/icons';
import { 
  getTaskRecommendations, 
  assignTaskToMember, 
  RecommendedMember 
} from '../../services/pmDashboard';

interface TaskRecommendModalProps {
  visible: boolean;
  taskId: number;
  taskTitle: string;
  onClose: () => void;
  onAssigned: () => void;
}

const TaskRecommendModal: React.FC<TaskRecommendModalProps> = ({
  visible,
  taskId,
  taskTitle,
  onClose,
  onAssigned
}) => {
  const [recommendations, setRecommendations] = useState<RecommendedMember[]>([]);
  const [loading, setLoading] = useState(false);
  const [assigning, setAssigning] = useState<number | null>(null);

  useEffect(() => {
    if (visible && taskId) {
      loadRecommendations();
    }
  }, [visible, taskId]);

  const loadRecommendations = async () => {
    try {
      setLoading(true);
      const data = await getTaskRecommendations(taskId);
      // 取前3位推荐
      setRecommendations(data.slice(0, 3));
    } catch (error) {
      message.error('获取推荐成员失败');
      console.error(error);
    } finally {
      setLoading(false);
    }
  };

  const handleAssign = async (memberId: number, memberName: string) => {
    try {
      setAssigning(memberId);
      await assignTaskToMember(taskId, memberId);
      message.success(`已成功分配给 ${memberName}`);
      onAssigned();
      onClose();
    } catch (error) {
      message.error('分配任务失败');
      console.error(error);
    } finally {
      setAssigning(null);
    }
  };

  const getScoreColor = (score: number): string => {
    if (score >= 90) return '#52c41a';
    if (score >= 75) return '#1890ff';
    if (score >= 60) return '#faad14';
    return '#ff4d4f';
  };

  const getRankMedal = (index: number) => {
    const medals = ['🥇', '🥈', '🥉'];
    return medals[index] || '';
  };

  return (
    <Modal
      title={
        <div>
          <TrophyOutlined style={{ marginRight: 8, color: '#faad14' }} />
          推荐执行人 - {taskTitle}
        </div>
      }
      open={visible}
      onCancel={onClose}
      footer={null}
      width={700}
      destroyOnClose
    >
      {loading ? (
        <div style={{ textAlign: 'center', padding: '40px 0' }}>
          <Spin size="large" />
          <div style={{ marginTop: 16, color: '#999' }}>
            AI正在分析最佳候选人...
          </div>
        </div>
      ) : (
        <>
          <div style={{ 
            backgroundColor: '#f0f5ff', 
            padding: 12, 
            borderRadius: 4,
            marginBottom: 16 
          }}>
            <ThunderboltOutlined style={{ color: '#1890ff', marginRight: 8 }} />
            根据技能匹配度、历史表现、当前负载等多维度智能推荐
          </div>

          <List
            dataSource={recommendations}
            renderItem={(member, index) => (
              <List.Item
                key={member.member_id}
                style={{
                  padding: 16,
                  marginBottom: 12,
                  border: '1px solid #d9d9d9',
                  borderRadius: 8,
                  backgroundColor: index === 0 ? '#fffbe6' : 'white',
                  borderColor: index === 0 ? '#ffc53d' : '#d9d9d9'
                }}
              >
                <List.Item.Meta
                  avatar={
                    <div style={{ position: 'relative' }}>
                      <Avatar size={54} icon={<UserOutlined />} />
                      <div style={{
                        position: 'absolute',
                        top: -8,
                        right: -8,
                        fontSize: 24
                      }}>
                        {getRankMedal(index)}
                      </div>
                    </div>
                  }
                  title={
                    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                      <span style={{ fontSize: 16, fontWeight: 600 }}>
                        {member.member_name}
                      </span>
                      {index === 0 && (
                        <Tag color="gold">最佳匹配</Tag>
                      )}
                    </div>
                  }
                  description={
                    <div>
                      {/* 匹配得分 */}
                      <div style={{ marginBottom: 12 }}>
                        <div style={{ 
                          fontSize: 12, 
                          marginBottom: 4,
                          display: 'flex',
                          justifyContent: 'space-between'
                        }}>
                          <span>综合匹配度</span>
                          <span style={{ 
                            fontWeight: 600,
                            color: getScoreColor(member.match_score)
                          }}>
                            {member.match_score.toFixed(1)} 分
                          </span>
                        </div>
                        <Progress
                          percent={member.match_score}
                          strokeColor={getScoreColor(member.match_score)}
                          showInfo={false}
                          size="small"
                        />
                      </div>

                      {/* 详细得分 */}
                      <div style={{ 
                        display: 'flex', 
                        gap: 16,
                        marginBottom: 12,
                        fontSize: 12
                      }}>
                        <div>
                          <span style={{ color: '#999' }}>技能: </span>
                          <span style={{ fontWeight: 600 }}>
                            {member.skill_match_score.toFixed(0)}
                          </span>
                        </div>
                        <div>
                          <span style={{ color: '#999' }}>历史: </span>
                          <span style={{ fontWeight: 600 }}>
                            {member.history_score.toFixed(0)}
                          </span>
                        </div>
                        <div>
                          <span style={{ color: '#999' }}>负载: </span>
                          <span style={{ fontWeight: 600 }}>
                            {member.workload_score.toFixed(0)}
                          </span>
                        </div>
                      </div>

                      {/* 当前负载 */}
                      <div style={{ 
                        display: 'flex', 
                        alignItems: 'center', 
                        gap: 8,
                        marginBottom: 12,
                        fontSize: 12,
                        color: '#666'
                      }}>
                        <ClockCircleOutlined />
                        <span>当前负载: {member.current_workload.toFixed(1)}%</span>
                      </div>

                      {/* 技能匹配 */}
                      <div style={{ marginBottom: 12 }}>
                        <div style={{ fontSize: 12, color: '#999', marginBottom: 4 }}>
                          匹配技能:
                        </div>
                        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 4 }}>
                          {member.skill_match_details.matched_skills.map((skill) => (
                            <Tag key={skill} color="success" style={{ margin: 0 }}>
                              {skill}
                            </Tag>
                          ))}
                          {member.skill_match_details.missing_skills.length > 0 && (
                            member.skill_match_details.missing_skills.slice(0, 2).map((skill) => (
                              <Tag key={skill} color="default" style={{ margin: 0 }}>
                                {skill}
                              </Tag>
                            ))
                          )}
                        </div>
                      </div>

                      {/* 推荐理由 */}
                      <div style={{
                        backgroundColor: '#f5f5f5',
                        padding: 8,
                        borderRadius: 4,
                        fontSize: 12,
                        lineHeight: 1.6,
                        marginBottom: 12
                      }}>
                        💡 {member.recommendation_reason}
                      </div>

                      {/* 分配按钮 */}
                      <Button
                        type={index === 0 ? 'primary' : 'default'}
                        size="small"
                        loading={assigning === member.member_id}
                        onClick={() => handleAssign(member.member_id, member.member_name)}
                        block
                      >
                        {index === 0 ? '立即分配（推荐）' : '分配给此人'}
                      </Button>
                    </div>
                  }
                />
              </List.Item>
            )}
          />

          {recommendations.length === 0 && !loading && (
            <div style={{ textAlign: 'center', padding: '40px 0', color: '#999' }}>
              暂无推荐成员，请稍后重试
            </div>
          )}
        </>
      )}
    </Modal>
  );
};

export default TaskRecommendModal;
