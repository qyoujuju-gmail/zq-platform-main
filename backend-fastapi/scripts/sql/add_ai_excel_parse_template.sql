-- Excel 解析模板表（AI 工作流 excel_parse 节点）
-- PostgreSQL / 兼容方言请按需调整 JSON 类型

CREATE TABLE IF NOT EXISTS ai_excel_parse_template (
    id VARCHAR(21) PRIMARY KEY,
    sort INTEGER DEFAULT 0,
    is_deleted BOOLEAN DEFAULT FALSE,
    sys_create_datetime TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    sys_update_datetime TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    sys_creator_id VARCHAR(21),
    sys_modifier_id VARCHAR(21),
    sys_dept_id VARCHAR(21),
    name VARCHAR(100) NOT NULL,
    code VARCHAR(100) NOT NULL UNIQUE,
    description TEXT DEFAULT '',
    config JSONB DEFAULT '{}',
    sample_file_id VARCHAR(36)
);

CREATE INDEX IF NOT EXISTS ix_ai_excel_parse_template_is_deleted ON ai_excel_parse_template (is_deleted);
CREATE INDEX IF NOT EXISTS ix_ai_excel_parse_template_sys_create_datetime ON ai_excel_parse_template (sys_create_datetime);
CREATE INDEX IF NOT EXISTS ix_ai_excel_parse_template_sys_creator_id ON ai_excel_parse_template (sys_creator_id);
CREATE INDEX IF NOT EXISTS ix_ai_excel_parse_template_sys_dept_id ON ai_excel_parse_template (sys_dept_id);

COMMENT ON TABLE ai_excel_parse_template IS 'Excel 解析模板';
COMMENT ON COLUMN ai_excel_parse_template.name IS '模板名称';
COMMENT ON COLUMN ai_excel_parse_template.code IS '模板编码';
COMMENT ON COLUMN ai_excel_parse_template.description IS '描述';
COMMENT ON COLUMN ai_excel_parse_template.config IS '解析配置 JSON';
COMMENT ON COLUMN ai_excel_parse_template.sample_file_id IS '样例文件 ID';
