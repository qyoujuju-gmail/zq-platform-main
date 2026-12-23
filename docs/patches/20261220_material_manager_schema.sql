-- 2026-12-20 材料管理模块基础表（管道材料 + 结构材料）
-- 管道材料来源：F:\惠州三期\管道\数据库\材料表原表.xlsx 的「材料库原表」「材料基础表」两个 sheet（其它 sheet 不取）
-- 结构材料来源：F:\惠州三期\结构\材料\S01构件明细.xlsx 的「S01构件数据库」sheet
-- 命名/公共字段沿用 steel / weld_manager：id varchar(36) 主键 + sys_* 审计字段 + sort。
-- 说明：这两类数据是源 Excel 的明细/基础快照；source_row_no 记录源 Excel 行号（表头为第 1 行）便于回溯。

BEGIN;

CREATE SCHEMA IF NOT EXISTS material_manager;

-- =====================================================================
-- 1. 管道材料基础表（来源：材料表原表.xlsx / 材料基础表）
-- =====================================================================
CREATE TABLE material_manager.pipe_material_base (
    id                     varchar(36) NOT NULL,
    sys_create_datetime    timestamp without time zone,
    sys_update_datetime    timestamp without time zone,
    sys_creator_id         varchar(36),
    sys_modifier_id        varchar(36),
    sys_dept_id            varchar(36),
    sort                   integer DEFAULT 0,
    category               varchar(20) NOT NULL,
    material_code          varchar(64) NOT NULL,
    description            varchar(500),
    material_name          varchar(50),
    material               varchar(100),
    dn1                    varchar(20),
    dn2                    varchar(20),
    sch1                   varchar(20),
    sch2                   varchar(20),
    pressure_class         varchar(20),
    material_category      varchar(20),
    spec                   varchar(100),
    prefab_inch            numeric(16,4),
    size                   varchar(50),
    internal_delivery_qty  numeric(18,4),
    prefab_inch_qty        numeric(18,4),
    purchase_material_code varchar(32),
    support_drawing_no     varchar(50),
    source_row_no          integer,
    CONSTRAINT pipe_material_base_pkey PRIMARY KEY (id),
    CONSTRAINT uq_pipe_material_base_code UNIQUE (material_code)
);

COMMENT ON TABLE material_manager.pipe_material_base IS '管道材料基础表（源：材料表原表.xlsx / 材料基础表；每条材料编码一行）';
COMMENT ON COLUMN material_manager.pipe_material_base.id IS '主键ID';
COMMENT ON COLUMN material_manager.pipe_material_base.sys_create_datetime IS '创建时间';
COMMENT ON COLUMN material_manager.pipe_material_base.sys_update_datetime IS '更新时间';
COMMENT ON COLUMN material_manager.pipe_material_base.sys_creator_id IS '创建人ID';
COMMENT ON COLUMN material_manager.pipe_material_base.sys_modifier_id IS '修改人ID';
COMMENT ON COLUMN material_manager.pipe_material_base.sys_dept_id IS '部门ID';
COMMENT ON COLUMN material_manager.pipe_material_base.sort IS '排序';
COMMENT ON COLUMN material_manager.pipe_material_base.category IS '类别（源表：类别）';
COMMENT ON COLUMN material_manager.pipe_material_base.material_code IS '材料编码（源表：材料编码；唯一）';
COMMENT ON COLUMN material_manager.pipe_material_base.description IS '描述（源表：描述）';
COMMENT ON COLUMN material_manager.pipe_material_base.material_name IS '名称（源表：名称）';
COMMENT ON COLUMN material_manager.pipe_material_base.material IS '材质（源表：材质）';
COMMENT ON COLUMN material_manager.pipe_material_base.dn1 IS 'DN1（源表：DN1，规格代码，例如 1G/0J）';
COMMENT ON COLUMN material_manager.pipe_material_base.dn2 IS 'DN2（源表：DN2）';
COMMENT ON COLUMN material_manager.pipe_material_base.sch1 IS 'SCH1（源表：SCH1）';
COMMENT ON COLUMN material_manager.pipe_material_base.sch2 IS 'SCH2（源表：SCH2）';
COMMENT ON COLUMN material_manager.pipe_material_base.pressure_class IS '压力等级（源表：压力等级）';
COMMENT ON COLUMN material_manager.pipe_material_base.material_category IS '材质类别代号（源表：材质类别代号）';
COMMENT ON COLUMN material_manager.pipe_material_base.spec IS '规格（源表：规格）';
COMMENT ON COLUMN material_manager.pipe_material_base.prefab_inch IS '可预制吋口（数值；源表为空存 NULL）';
COMMENT ON COLUMN material_manager.pipe_material_base.size IS '尺寸（源表：尺寸）';
COMMENT ON COLUMN material_manager.pipe_material_base.internal_delivery_qty IS '内向交货数量（数值；源表 #N/A 存 NULL）';
COMMENT ON COLUMN material_manager.pipe_material_base.prefab_inch_qty IS '可预制吋口量（数值；源表 #N/A 存 NULL）';
COMMENT ON COLUMN material_manager.pipe_material_base.purchase_material_code IS '采购物料码（按文本保存，保留前导 0）';
COMMENT ON COLUMN material_manager.pipe_material_base.support_drawing_no IS '管架图号（源表：管架图号）';
COMMENT ON COLUMN material_manager.pipe_material_base.source_row_no IS '源 Excel 行号（材料基础表，表头行=1）';

CREATE INDEX idx_pmb_category ON material_manager.pipe_material_base (category);
CREATE INDEX idx_pmb_material ON material_manager.pipe_material_base (material);
CREATE INDEX idx_pmb_support_drawing ON material_manager.pipe_material_base (support_drawing_no);

-- =====================================================================
-- 2. 管道材料库明细（来源：材料表原表.xlsx / 材料库原表）
-- =====================================================================
CREATE TABLE material_manager.pipe_material_item (
    id                    varchar(36) NOT NULL,
    sys_create_datetime   timestamp without time zone,
    sys_update_datetime   timestamp without time zone,
    sys_creator_id        varchar(36),
    sys_modifier_id       varchar(36),
    sys_dept_id           varchar(36),
    sort                  integer DEFAULT 0,
    area_no               varchar(10) NOT NULL,
    page_no               integer NOT NULL,
    line_no               varchar(50) NOT NULL,
    seq_no                integer NOT NULL,
    category              varchar(20),
    description           varchar(500),
    size                  varchar(50),
    material_code         varchar(64),
    qty                   numeric(18,4),
    material_category     varchar(20),
    instrument_tag        varchar(100),
    support_type          varchar(50),
    support_match_note    varchar(100),
    pipe_class            varchar(20),
    remark                varchar(255),
    status                varchar(20),
    buried_mark           varchar(20),
    source_row_no         integer,
    CONSTRAINT pipe_material_item_pkey PRIMARY KEY (id)
);

COMMENT ON TABLE material_manager.pipe_material_item IS '管道材料库明细/材料表原表（源：材料表原表.xlsx / 材料库原表；逐行明细）';
COMMENT ON COLUMN material_manager.pipe_material_item.id IS '主键ID';
COMMENT ON COLUMN material_manager.pipe_material_item.sys_create_datetime IS '创建时间';
COMMENT ON COLUMN material_manager.pipe_material_item.sys_update_datetime IS '更新时间';
COMMENT ON COLUMN material_manager.pipe_material_item.sys_creator_id IS '创建人ID';
COMMENT ON COLUMN material_manager.pipe_material_item.sys_modifier_id IS '修改人ID';
COMMENT ON COLUMN material_manager.pipe_material_item.sys_dept_id IS '部门ID';
COMMENT ON COLUMN material_manager.pipe_material_item.sort IS '排序';
COMMENT ON COLUMN material_manager.pipe_material_item.area_no IS '区号（源表：区号，保留前导 0）';
COMMENT ON COLUMN material_manager.pipe_material_item.page_no IS '页码（源表：页码）';
COMMENT ON COLUMN material_manager.pipe_material_item.line_no IS '管道编号/管线号（源表：管道编号）';
COMMENT ON COLUMN material_manager.pipe_material_item.seq_no IS '序号（源表：序号）';
COMMENT ON COLUMN material_manager.pipe_material_item.category IS '类别（源表：类别：管子/管件/法兰/垫片/螺栓/阀门/仪表/管架/特殊件）';
COMMENT ON COLUMN material_manager.pipe_material_item.description IS '描述（源表：描述）';
COMMENT ON COLUMN material_manager.pipe_material_item.size IS '尺寸（源表：尺寸，例如 40X20）';
COMMENT ON COLUMN material_manager.pipe_material_item.material_code IS '材料编码（源表：材料编码；可空，部分仪表/特殊件无编码；逻辑关联 pipe_material_base.material_code）';
COMMENT ON COLUMN material_manager.pipe_material_item.qty IS '数量（源表：数量）';
COMMENT ON COLUMN material_manager.pipe_material_item.material_category IS '材质类别代号（源表：材质类别代号）';
COMMENT ON COLUMN material_manager.pipe_material_item.instrument_tag IS '仪表位号（源表：仪表位号）';
COMMENT ON COLUMN material_manager.pipe_material_item.support_type IS '管架类别（源表：管架类别）';
COMMENT ON COLUMN material_manager.pipe_material_item.support_match_note IS '管架类别匹配说明（源表：管架类别匹配说明）';
COMMENT ON COLUMN material_manager.pipe_material_item.pipe_class IS '管道等级（源表：管道等级）';
COMMENT ON COLUMN material_manager.pipe_material_item.remark IS '备注（源表：备注）';
COMMENT ON COLUMN material_manager.pipe_material_item.status IS '状态（源表：状态，当前只有 作废）';
COMMENT ON COLUMN material_manager.pipe_material_item.buried_mark IS '地管标记（源表：地管标记）';
COMMENT ON COLUMN material_manager.pipe_material_item.source_row_no IS '源 Excel 行号（材料库原表，表头行=1）';

CREATE INDEX idx_pmi_area_line ON material_manager.pipe_material_item (area_no, line_no, page_no, seq_no);
CREATE INDEX idx_pmi_line ON material_manager.pipe_material_item (line_no);
CREATE INDEX idx_pmi_material_code ON material_manager.pipe_material_item (material_code);
CREATE INDEX idx_pmi_category ON material_manager.pipe_material_item (category);
CREATE INDEX idx_pmi_pipe_class ON material_manager.pipe_material_item (pipe_class);
CREATE INDEX idx_pmi_status ON material_manager.pipe_material_item (status);

-- =====================================================================
-- 3. 结构材料明细（来源：S01构件明细.xlsx / S01构件数据库）
-- =====================================================================
CREATE TABLE material_manager.structure_material_item (
    id                       varchar(36) NOT NULL,
    sys_create_datetime      timestamp without time zone,
    sys_update_datetime      timestamp without time zone,
    sys_creator_id           varchar(36),
    sys_modifier_id          varchar(36),
    sys_dept_id              varchar(36),
    sort                     integer DEFAULT 0,
    main_category            varchar(20),
    category                 varchar(20),
    component_name           varchar(50),
    component_no             varchar(50),
    category_code            varchar(20),
    plane_position           varchar(100),
    bottom_elevation         numeric(12,3),
    top_elevation            numeric(12,3),
    main_section             varchar(50),
    length_mm                numeric(12,2),
    component_weight_kg      numeric(14,2),
    coord_xy                 varchar(100),
    grid_position            varchar(100),
    floor_label              varchar(30),
    source_row_no            integer,
    CONSTRAINT structure_material_item_pkey PRIMARY KEY (id)
);

COMMENT ON TABLE material_manager.structure_material_item IS '结构材料 S01 构件明细（源：S01构件明细.xlsx / S01构件数据库；一个构件位置一行）';
COMMENT ON COLUMN material_manager.structure_material_item.id IS '主键ID';
COMMENT ON COLUMN material_manager.structure_material_item.sys_create_datetime IS '创建时间';
COMMENT ON COLUMN material_manager.structure_material_item.sys_update_datetime IS '更新时间';
COMMENT ON COLUMN material_manager.structure_material_item.sys_creator_id IS '创建人ID';
COMMENT ON COLUMN material_manager.structure_material_item.sys_modifier_id IS '修改人ID';
COMMENT ON COLUMN material_manager.structure_material_item.sys_dept_id IS '部门ID';
COMMENT ON COLUMN material_manager.structure_material_item.sort IS '排序';
COMMENT ON COLUMN material_manager.structure_material_item.main_category IS '主类别（源表：主类别：次梁/附件/主框架/劳动保护）';
COMMENT ON COLUMN material_manager.structure_material_item.category IS '类别（源表：类别）';
COMMENT ON COLUMN material_manager.structure_material_item.component_name IS '构件名称（源表：构件名称）';
COMMENT ON COLUMN material_manager.structure_material_item.component_no IS '构件编号（源表：构件编号，同一编号可多条位置行，不唯一）';
COMMENT ON COLUMN material_manager.structure_material_item.category_code IS '构件类别代码（源表：构件类别代码）';
COMMENT ON COLUMN material_manager.structure_material_item.plane_position IS '平面位置（源表：平面位置）';
COMMENT ON COLUMN material_manager.structure_material_item.bottom_elevation IS '底标高（源表：底标高）';
COMMENT ON COLUMN material_manager.structure_material_item.top_elevation IS '顶标高（源表：顶标高）';
COMMENT ON COLUMN material_manager.structure_material_item.main_section IS '主零件截面（源表：主零件截面）';
COMMENT ON COLUMN material_manager.structure_material_item.length_mm IS '长度 mm（源表：长度）';
COMMENT ON COLUMN material_manager.structure_material_item.component_weight_kg IS '构件重量 kg（源表：构件重量）';
COMMENT ON COLUMN material_manager.structure_material_item.coord_xy IS '坐标 X,Y 原文（源表：坐标(X,Y)；源有 65 行是除法公式结果，按 Excel 计算值保留）';
COMMENT ON COLUMN material_manager.structure_material_item.grid_position IS '平面位置（轴网）（源表：平面位置（轴网））';
COMMENT ON COLUMN material_manager.structure_material_item.floor_label IS '层数（源表：层数，可能为 三层~四层 等区间）';
COMMENT ON COLUMN material_manager.structure_material_item.source_row_no IS '源 Excel 行号（S01构件数据库，表头行=1）';

CREATE INDEX idx_smi_component_no ON material_manager.structure_material_item (component_no);
CREATE INDEX idx_smi_main_category ON material_manager.structure_material_item (main_category);
CREATE INDEX idx_smi_category ON material_manager.structure_material_item (category);
CREATE INDEX idx_smi_floor ON material_manager.structure_material_item (floor_label);
CREATE INDEX idx_smi_section ON material_manager.structure_material_item (main_section);

COMMIT;
