-- =====================================================
-- 智能分配系统数据库表结构设计
-- 数据库: PostgreSQL 14+
-- 扩展: pgvector (用于向量检索)
-- =====================================================

-- 启用 pgvector 扩展
CREATE EXTENSION IF NOT EXISTS vector;

-- =====================================================
-- 1. 成员管理模块
-- =====================================================

-- 成员基础信息表
CREATE TABLE members (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,                    -- 姓名
    email VARCHAR(255) UNIQUE NOT NULL,            -- 邮箱（唯一标识）
    department VARCHAR(100),                        -- 部门
    position VARCHAR(100),                          -- 职位
    status VARCHAR(20) DEFAULT 'active',            -- 状态: active/inactive/on_leave
    join_date DATE DEFAULT CURRENT_DATE,            -- 入职日期
    skill_embedding vector(1536),                   -- 技能向量（OpenAI embedding维度）
    current_workload_hours DECIMAL(5,2) DEFAULT 0,  -- 当前工作负载（小时/周）
    max_workload_hours DECIMAL(5,2) DEFAULT 40,     -- 最大工作容量（小时/周）
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 技能标签库表（预定义技能清单）
CREATE TABLE skills (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) UNIQUE NOT NULL,              -- 技能名称（如：Python、需求分析）
    category VARCHAR(50),                            -- 技能分类（技术/业务/管理）
    description TEXT,                                -- 技能描述
    embedding vector(1536),                          -- 技能向量表示
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 成员技能关联表（多对多关系 + 评分）
CREATE TABLE member_skills (
    id SERIAL PRIMARY KEY,
    member_id INTEGER REFERENCES members(id) ON DELETE CASCADE,
    skill_id INTEGER REFERENCES skills(id) ON DELETE CASCADE,
    proficiency_score INTEGER CHECK (proficiency_score BETWEEN 0 AND 100), -- 技能熟练度（0-100）
    last_used_date DATE,                             -- 最后使用日期
    certification VARCHAR(255),                      -- 相关认证（可选）
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(member_id, skill_id)                      -- 防止重复关联
);

-- 历史表现记录表
CREATE TABLE performance_records (
    id SERIAL PRIMARY KEY,
    member_id INTEGER REFERENCES members(id) ON DELETE CASCADE,
    project_id INTEGER,                              -- 关联项目ID（外键后面定义）
    role VARCHAR(50),                                 -- 在项目中的角色（主导/参与）
    quality_score INTEGER CHECK (quality_score BETWEEN 0 AND 100), -- 质量评分
    efficiency_score INTEGER CHECK (efficiency_score BETWEEN 0 AND 100), -- 效率评分
    collaboration_score INTEGER CHECK (collaboration_score BETWEEN 0 AND 100), -- 协作评分
    overall_score DECIMAL(5,2),                      -- 综合评分（自动计算）
    feedback TEXT,                                   -- 文字反馈
    evaluated_by INTEGER REFERENCES members(id),     -- 评价人
    evaluated_at DATE DEFAULT CURRENT_DATE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- =====================================================
-- 2. 项目管理模块
-- =====================================================

-- 项目表
CREATE TABLE projects (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,                      -- 项目名称
    description TEXT,                                 -- 项目描述
    requirement_text TEXT,                           -- 原始需求文本（用于LLM解析）
    parsed_requirements JSONB,                       -- LLM解析后的结构化需求
    status VARCHAR(50) DEFAULT 'planning',           -- planning/in_progress/completed/cancelled
    priority INTEGER DEFAULT 1,                      -- 优先级（1-5）
    start_date DATE,
    deadline DATE,
    estimated_hours DECIMAL(6,2),                    -- 预估总工时
    leader_id INTEGER REFERENCES members(id),        -- 项目主导人
    requirement_embedding vector(1536),              -- 需求向量（用于匹配）
    created_by INTEGER REFERENCES members(id),       -- 创建人（项目经理）
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 项目技能需求表（项目需要哪些技能）
CREATE TABLE project_requirements (
    id SERIAL PRIMARY KEY,
    project_id INTEGER REFERENCES projects(id) ON DELETE CASCADE,
    skill_id INTEGER REFERENCES skills(id),
    required_level INTEGER CHECK (required_level BETWEEN 0 AND 100), -- 要求熟练度
    priority VARCHAR(20) DEFAULT 'medium',           -- high/medium/low
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 任务表
CREATE TABLE tasks (
    id SERIAL PRIMARY KEY,
    project_id INTEGER REFERENCES projects(id) ON DELETE CASCADE,
    title VARCHAR(255) NOT NULL,                     -- 任务标题
    description TEXT,                                 -- 任务描述
    required_skills JSONB,                           -- 所需技能（JSON数组）
    status VARCHAR(50) DEFAULT 'unassigned',         -- unassigned/assigned/in_progress/completed
    estimated_hours DECIMAL(5,2),                    -- 预估工时
    actual_hours DECIMAL(5,2),                       -- 实际工时
    priority INTEGER DEFAULT 1,
    deadline DATE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 任务分配表
CREATE TABLE task_assignments (
    id SERIAL PRIMARY KEY,
    task_id INTEGER REFERENCES tasks(id) ON DELETE CASCADE,
    member_id INTEGER REFERENCES members(id) ON DELETE CASCADE,
    assigned_by INTEGER REFERENCES members(id),      -- 分配人
    match_score DECIMAL(5,2),                        -- 匹配度分数（AI推荐时生成）
    recommendation_reason TEXT,                      -- 推荐理由
    status VARCHAR(50) DEFAULT 'pending',            -- pending/accepted/rejected/completed
    assigned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP,
    UNIQUE(task_id, member_id)                       -- 同一任务不重复分配给同一人
);

-- =====================================================
-- 3. 推荐记录表（用于审计和优化）
-- =====================================================

CREATE TABLE recommendation_logs (
    id SERIAL PRIMARY KEY,
    project_id INTEGER REFERENCES projects(id),
    recommendation_type VARCHAR(50),                 -- leader/task_assignment
    candidates JSONB,                                -- 推荐候选人列表（JSON）
    selected_member_id INTEGER REFERENCES members(id), -- 最终选择的成员
    algorithm_version VARCHAR(50),                   -- 算法版本号
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- =====================================================
-- 4. 索引优化（提升查询性能）
-- =====================================================

-- 向量相似度检索索引（使用 IVFFlat 算法）
CREATE INDEX idx_members_skill_embedding ON members USING ivfflat (skill_embedding vector_cosine_ops);
CREATE INDEX idx_skills_embedding ON skills USING ivfflat (embedding vector_cosine_ops);
CREATE INDEX idx_projects_requirement_embedding ON projects USING ivfflat (requirement_embedding vector_cosine_ops);

-- 常用查询索引
CREATE INDEX idx_members_status ON members(status);
CREATE INDEX idx_members_email ON members(email);
CREATE INDEX idx_projects_status ON projects(status);
CREATE INDEX idx_tasks_status ON tasks(status);
CREATE INDEX idx_tasks_project_id ON tasks(project_id);
CREATE INDEX idx_member_skills_member_id ON member_skills(member_id);
CREATE INDEX idx_performance_records_member_id ON performance_records(member_id);

-- =====================================================
-- 5. 触发器（自动更新逻辑）
-- =====================================================

-- 自动更新 updated_at 时间戳
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER update_members_updated_at BEFORE UPDATE ON members
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_projects_updated_at BEFORE UPDATE ON projects
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_tasks_updated_at BEFORE UPDATE ON tasks
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- 自动计算综合评分
CREATE OR REPLACE FUNCTION calculate_overall_score()
RETURNS TRIGGER AS $$
BEGIN
    NEW.overall_score := (NEW.quality_score * 0.4 + NEW.efficiency_score * 0.3 + NEW.collaboration_score * 0.3);
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER calculate_performance_overall_score BEFORE INSERT OR UPDATE ON performance_records
    FOR EACH ROW EXECUTE FUNCTION calculate_overall_score();

-- =====================================================
-- 6. 初始化示例数据（可选）
-- =====================================================

-- 插入常见技能标签
INSERT INTO skills (name, category, description) VALUES
('Python', '技术', '后端开发语言'),
('FastAPI', '技术', 'Python Web框架'),
('React', '技术', '前端框架'),
('Vue.js', '技术', '前端框架'),
('PostgreSQL', '技术', '关系型数据库'),
('需求分析', '业务', '业务需求理解与分析能力'),
('项目管理', '管理', '项目规划与执行管理'),
('UI设计', '技术', '用户界面设计'),
('测试', '技术', '软件测试与质量保证'),
('DevOps', '技术', '持续集成与部署');

-- =====================================================
-- 说明文档
-- =====================================================

COMMENT ON TABLE members IS '成员基础信息表，存储团队成员档案';
COMMENT ON TABLE skills IS '技能标签库，预定义的技能清单';
COMMENT ON TABLE member_skills IS '成员技能关联表，记录成员掌握的技能及熟练度';
COMMENT ON TABLE performance_records IS '历史表现记录，用于计算成员历史平均分';
COMMENT ON TABLE projects IS '项目表，存储项目基本信息和需求';
COMMENT ON TABLE project_requirements IS '项目技能需求表，定义项目所需技能';
COMMENT ON TABLE tasks IS '任务表，项目下的具体任务';
COMMENT ON TABLE task_assignments IS '任务分配表，记录任务分配关系和推荐理由';
COMMENT ON TABLE recommendation_logs IS '推荐记录表，用于审计和算法优化';
