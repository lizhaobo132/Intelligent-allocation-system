-- 数据库迁移脚本：添加项目智能解析相关字段
-- 创建时间：2026-04-24
-- 描述：支持项目核心技能存储和主导人记录

-- 1. 为projects表添加core_skills字段（存储必备和可选技能）
ALTER TABLE projects ADD COLUMN IF NOT EXISTS core_skills JSONB;

-- 添加注释
COMMENT ON COLUMN projects.core_skills IS '项目核心技能要求，格式：{"required": ["技能1", "技能2"], "optional": ["技能3", "技能4"]}';

-- 2. 为performance_records表添加is_leader字段
ALTER TABLE performance_records ADD COLUMN IF NOT EXISTS is_leader BOOLEAN DEFAULT FALSE;

-- 添加注释
COMMENT ON COLUMN performance_records.is_leader IS '是否担任该项目的主导人';

-- 3. 为projects表添加索引（优化core_skills查询）
CREATE INDEX IF NOT EXISTS idx_projects_core_skills ON projects USING GIN (core_skills);

-- 4. 更新已有项目的默认值（如果需要）
UPDATE projects SET core_skills = '{"required": [], "optional": []}'::jsonb WHERE core_skills IS NULL;

-- 验证查询
-- SELECT id, name, core_skills FROM projects LIMIT 5;
-- SELECT id, is_leader FROM performance_records WHERE is_leader = TRUE LIMIT 5;
