-- 成员技能画像系统 - 数据库迁移脚本
-- 添加游戏开发技能评分字段和任务统计字段

-- 1. 添加游戏开发专业技能评分字段
ALTER TABLE members ADD COLUMN comprehensive_experience INTEGER DEFAULT 50 CHECK (comprehensive_experience BETWEEN 0 AND 100);
ALTER TABLE members ADD COLUMN model_making INTEGER DEFAULT 50 CHECK (model_making BETWEEN 0 AND 100);
ALTER TABLE members ADD COLUMN atmosphere_control INTEGER DEFAULT 50 CHECK (atmosphere_control BETWEEN 0 AND 100);
ALTER TABLE members ADD COLUMN engine_foundation INTEGER DEFAULT 50 CHECK (engine_foundation BETWEEN 0 AND 100);
ALTER TABLE members ADD COLUMN business_function INTEGER DEFAULT 50 CHECK (business_function BETWEEN 0 AND 100);
ALTER TABLE members ADD COLUMN ai_capability INTEGER DEFAULT 50 CHECK (ai_capability BETWEEN 0 AND 100);

-- 添加注释
COMMENT ON COLUMN members.comprehensive_experience IS '综合经验(0-100)';
COMMENT ON COLUMN members.model_making IS '模型制作(0-100)';
COMMENT ON COLUMN members.atmosphere_control IS '氛围把控(0-100)';
COMMENT ON COLUMN members.engine_foundation IS '引擎基础(0-100)';
COMMENT ON COLUMN members.business_function IS '业务功能(0-100)';
COMMENT ON COLUMN members.ai_capability IS 'AI能力(0-100)';

-- 2. 添加性格/角色标签字段
ALTER TABLE members ADD COLUMN personality_type VARCHAR(20);
ALTER TABLE members ADD COLUMN team_role VARCHAR(50);

COMMENT ON COLUMN members.personality_type IS '性格类型（如INTP）';
COMMENT ON COLUMN members.team_role IS '团队角色（技术专家/协调者/执行者等）';

-- 3. 添加任务统计字段
ALTER TABLE members ADD COLUMN total_tasks_completed INTEGER DEFAULT 0;
ALTER TABLE members ADD COLUMN average_quality_score DECIMAL(5,2);
ALTER TABLE members ADD COLUMN average_completion_time_ratio DECIMAL(5,2);
ALTER TABLE members ADD COLUMN current_task_count INTEGER DEFAULT 0;
ALTER TABLE members ADD COLUMN task_capacity INTEGER DEFAULT 5 CHECK (task_capacity >= 1);

COMMENT ON COLUMN members.total_tasks_completed IS '历史完成任务数';
COMMENT ON COLUMN members.average_quality_score IS '平均质量评分';
COMMENT ON COLUMN members.average_completion_time_ratio IS '平均完成时间比率(实际/预估)';
COMMENT ON COLUMN members.current_task_count IS '当前任务数量';
COMMENT ON COLUMN members.task_capacity IS '任务容量上限';

-- 4. 添加ChromaDB向量ID字段
ALTER TABLE members ADD COLUMN chroma_vector_id VARCHAR(100) UNIQUE;

COMMENT ON COLUMN members.chroma_vector_id IS 'ChromaDB中的向量ID';

-- 5. 创建索引
CREATE INDEX idx_members_comprehensive_experience ON members(comprehensive_experience);
CREATE INDEX idx_members_chroma_vector_id ON members(chroma_vector_id);
CREATE INDEX idx_members_total_tasks ON members(total_tasks_completed);

-- 完成
SELECT 'Migration completed successfully!' AS status;
