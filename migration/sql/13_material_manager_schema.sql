--
-- PostgreSQL database dump
--

\restrict MFLsPtpbFxT2ZbmivekAwR2JXefyAJC1QrI9Z2t6kIA7RMOGIvfk0KQB4ho8GdJ

-- Dumped from database version 17.12 (Debian 17.12-0+deb13u1)
-- Dumped by pg_dump version 17.12 (Debian 17.12-0+deb13u1)

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- Name: material_manager; Type: SCHEMA; Schema: -; Owner: -
--

CREATE SCHEMA material_manager;


SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: pipe_material_base; Type: TABLE; Schema: material_manager; Owner: -
--

CREATE TABLE material_manager.pipe_material_base (
    id character varying(36) NOT NULL,
    sys_create_datetime timestamp without time zone,
    sys_update_datetime timestamp without time zone,
    sys_creator_id character varying(36),
    sys_modifier_id character varying(36),
    sys_dept_id character varying(36),
    sort integer DEFAULT 0,
    category character varying(20) NOT NULL,
    material_code character varying(64) NOT NULL,
    description character varying(500),
    material_name character varying(50),
    material character varying(100),
    dn1 character varying(20),
    dn2 character varying(20),
    sch1 character varying(20),
    sch2 character varying(20),
    pressure_class character varying(20),
    material_category character varying(20),
    spec character varying(100),
    prefab_inch numeric(16,4),
    size character varying(50),
    internal_delivery_qty numeric(18,4),
    prefab_inch_qty numeric(18,4),
    purchase_material_code character varying(32),
    support_drawing_no character varying(50),
    source_row_no integer
);


--
-- Name: TABLE pipe_material_base; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON TABLE material_manager.pipe_material_base IS '管道材料基础表（源：材料表原表.xlsx / 材料基础表；每条材料编码一行）';


--
-- Name: COLUMN pipe_material_base.id; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_base.id IS '主键ID';


--
-- Name: COLUMN pipe_material_base.sys_create_datetime; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_base.sys_create_datetime IS '创建时间';


--
-- Name: COLUMN pipe_material_base.sys_update_datetime; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_base.sys_update_datetime IS '更新时间';


--
-- Name: COLUMN pipe_material_base.sys_creator_id; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_base.sys_creator_id IS '创建人ID';


--
-- Name: COLUMN pipe_material_base.sys_modifier_id; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_base.sys_modifier_id IS '修改人ID';


--
-- Name: COLUMN pipe_material_base.sys_dept_id; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_base.sys_dept_id IS '部门ID';


--
-- Name: COLUMN pipe_material_base.sort; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_base.sort IS '排序';


--
-- Name: COLUMN pipe_material_base.category; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_base.category IS '类别（源表：类别）';


--
-- Name: COLUMN pipe_material_base.material_code; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_base.material_code IS '材料编码（源表：材料编码；唯一）';


--
-- Name: COLUMN pipe_material_base.description; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_base.description IS '描述（源表：描述）';


--
-- Name: COLUMN pipe_material_base.material_name; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_base.material_name IS '名称（源表：名称）';


--
-- Name: COLUMN pipe_material_base.material; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_base.material IS '材质（源表：材质）';


--
-- Name: COLUMN pipe_material_base.dn1; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_base.dn1 IS 'DN1（源表：DN1，规格代码，例如 1G/0J）';


--
-- Name: COLUMN pipe_material_base.dn2; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_base.dn2 IS 'DN2（源表：DN2）';


--
-- Name: COLUMN pipe_material_base.sch1; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_base.sch1 IS 'SCH1（源表：SCH1）';


--
-- Name: COLUMN pipe_material_base.sch2; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_base.sch2 IS 'SCH2（源表：SCH2）';


--
-- Name: COLUMN pipe_material_base.pressure_class; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_base.pressure_class IS '压力等级（源表：压力等级）';


--
-- Name: COLUMN pipe_material_base.material_category; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_base.material_category IS '材质类别代号（源表：材质类别代号）';


--
-- Name: COLUMN pipe_material_base.spec; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_base.spec IS '规格（源表：规格）';


--
-- Name: COLUMN pipe_material_base.prefab_inch; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_base.prefab_inch IS '可预制吋口（数值；源表为空存 NULL）';


--
-- Name: COLUMN pipe_material_base.size; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_base.size IS '尺寸（源表：尺寸）';


--
-- Name: COLUMN pipe_material_base.internal_delivery_qty; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_base.internal_delivery_qty IS '内向交货数量（数值；源表 #N/A 存 NULL）';


--
-- Name: COLUMN pipe_material_base.prefab_inch_qty; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_base.prefab_inch_qty IS '可预制吋口量（数值；源表 #N/A 存 NULL）';


--
-- Name: COLUMN pipe_material_base.purchase_material_code; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_base.purchase_material_code IS '采购物料码（按文本保存，保留前导 0）';


--
-- Name: COLUMN pipe_material_base.support_drawing_no; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_base.support_drawing_no IS '管架图号（源表：管架图号）';


--
-- Name: COLUMN pipe_material_base.source_row_no; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_base.source_row_no IS '源 Excel 行号（材料基础表，表头行=1）';


--
-- Name: pipe_material_item; Type: TABLE; Schema: material_manager; Owner: -
--

CREATE TABLE material_manager.pipe_material_item (
    id character varying(36) NOT NULL,
    sys_create_datetime timestamp without time zone,
    sys_update_datetime timestamp without time zone,
    sys_creator_id character varying(36),
    sys_modifier_id character varying(36),
    sys_dept_id character varying(36),
    sort integer DEFAULT 0,
    area_no character varying(10) NOT NULL,
    page_no integer NOT NULL,
    line_no character varying(50) NOT NULL,
    seq_no integer NOT NULL,
    category character varying(20),
    description character varying(500),
    size character varying(50),
    material_code character varying(64),
    qty numeric(18,4),
    material_category character varying(20),
    instrument_tag character varying(100),
    support_type character varying(50),
    support_match_note character varying(100),
    pipe_class character varying(20),
    remark character varying(255),
    status character varying(20),
    buried_mark character varying(20),
    source_row_no integer
);


--
-- Name: TABLE pipe_material_item; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON TABLE material_manager.pipe_material_item IS '管道材料库明细/材料表原表（源：材料表原表.xlsx / 材料库原表；逐行明细）';


--
-- Name: COLUMN pipe_material_item.id; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_item.id IS '主键ID';


--
-- Name: COLUMN pipe_material_item.sys_create_datetime; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_item.sys_create_datetime IS '创建时间';


--
-- Name: COLUMN pipe_material_item.sys_update_datetime; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_item.sys_update_datetime IS '更新时间';


--
-- Name: COLUMN pipe_material_item.sys_creator_id; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_item.sys_creator_id IS '创建人ID';


--
-- Name: COLUMN pipe_material_item.sys_modifier_id; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_item.sys_modifier_id IS '修改人ID';


--
-- Name: COLUMN pipe_material_item.sys_dept_id; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_item.sys_dept_id IS '部门ID';


--
-- Name: COLUMN pipe_material_item.sort; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_item.sort IS '排序';


--
-- Name: COLUMN pipe_material_item.area_no; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_item.area_no IS '区号（源表：区号，保留前导 0）';


--
-- Name: COLUMN pipe_material_item.page_no; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_item.page_no IS '页码（源表：页码）';


--
-- Name: COLUMN pipe_material_item.line_no; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_item.line_no IS '管道编号/管线号（源表：管道编号）';


--
-- Name: COLUMN pipe_material_item.seq_no; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_item.seq_no IS '序号（源表：序号）';


--
-- Name: COLUMN pipe_material_item.category; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_item.category IS '类别（源表：类别：管子/管件/法兰/垫片/螺栓/阀门/仪表/管架/特殊件）';


--
-- Name: COLUMN pipe_material_item.description; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_item.description IS '描述（源表：描述）';


--
-- Name: COLUMN pipe_material_item.size; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_item.size IS '尺寸（源表：尺寸，例如 40X20）';


--
-- Name: COLUMN pipe_material_item.material_code; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_item.material_code IS '材料编码（源表：材料编码；可空，部分仪表/特殊件无编码；逻辑关联 pipe_material_base.material_code）';


--
-- Name: COLUMN pipe_material_item.qty; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_item.qty IS '数量（源表：数量）';


--
-- Name: COLUMN pipe_material_item.material_category; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_item.material_category IS '材质类别代号（源表：材质类别代号）';


--
-- Name: COLUMN pipe_material_item.instrument_tag; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_item.instrument_tag IS '仪表位号（源表：仪表位号）';


--
-- Name: COLUMN pipe_material_item.support_type; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_item.support_type IS '管架类别（源表：管架类别）';


--
-- Name: COLUMN pipe_material_item.support_match_note; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_item.support_match_note IS '管架类别匹配说明（源表：管架类别匹配说明）';


--
-- Name: COLUMN pipe_material_item.pipe_class; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_item.pipe_class IS '管道等级（源表：管道等级）';


--
-- Name: COLUMN pipe_material_item.remark; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_item.remark IS '备注（源表：备注）';


--
-- Name: COLUMN pipe_material_item.status; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_item.status IS '状态（源表：状态，当前只有 作废）';


--
-- Name: COLUMN pipe_material_item.buried_mark; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_item.buried_mark IS '地管标记（源表：地管标记）';


--
-- Name: COLUMN pipe_material_item.source_row_no; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.pipe_material_item.source_row_no IS '源 Excel 行号（材料库原表，表头行=1）';


--
-- Name: structure_material_item; Type: TABLE; Schema: material_manager; Owner: -
--

CREATE TABLE material_manager.structure_material_item (
    id character varying(36) NOT NULL,
    sys_create_datetime timestamp without time zone,
    sys_update_datetime timestamp without time zone,
    sys_creator_id character varying(36),
    sys_modifier_id character varying(36),
    sys_dept_id character varying(36),
    sort integer DEFAULT 0,
    main_category character varying(20),
    category character varying(20),
    component_name character varying(50),
    component_no character varying(50),
    category_code character varying(20),
    plane_position character varying(100),
    bottom_elevation numeric(12,3),
    top_elevation numeric(12,3),
    main_section character varying(50),
    length_mm numeric(12,2),
    component_weight_kg numeric(14,2),
    coord_xy character varying(100),
    grid_position character varying(100),
    floor_label character varying(30),
    source_row_no integer
);


--
-- Name: TABLE structure_material_item; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON TABLE material_manager.structure_material_item IS '结构材料 S01 构件明细（源：S01构件明细.xlsx / S01构件数据库；一个构件位置一行）';


--
-- Name: COLUMN structure_material_item.id; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.structure_material_item.id IS '主键ID';


--
-- Name: COLUMN structure_material_item.sys_create_datetime; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.structure_material_item.sys_create_datetime IS '创建时间';


--
-- Name: COLUMN structure_material_item.sys_update_datetime; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.structure_material_item.sys_update_datetime IS '更新时间';


--
-- Name: COLUMN structure_material_item.sys_creator_id; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.structure_material_item.sys_creator_id IS '创建人ID';


--
-- Name: COLUMN structure_material_item.sys_modifier_id; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.structure_material_item.sys_modifier_id IS '修改人ID';


--
-- Name: COLUMN structure_material_item.sys_dept_id; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.structure_material_item.sys_dept_id IS '部门ID';


--
-- Name: COLUMN structure_material_item.sort; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.structure_material_item.sort IS '排序';


--
-- Name: COLUMN structure_material_item.main_category; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.structure_material_item.main_category IS '主类别（源表：主类别：次梁/附件/主框架/劳动保护）';


--
-- Name: COLUMN structure_material_item.category; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.structure_material_item.category IS '类别（源表：类别）';


--
-- Name: COLUMN structure_material_item.component_name; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.structure_material_item.component_name IS '构件名称（源表：构件名称）';


--
-- Name: COLUMN structure_material_item.component_no; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.structure_material_item.component_no IS '构件编号（源表：构件编号，同一编号可多条位置行，不唯一）';


--
-- Name: COLUMN structure_material_item.category_code; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.structure_material_item.category_code IS '构件类别代码（源表：构件类别代码）';


--
-- Name: COLUMN structure_material_item.plane_position; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.structure_material_item.plane_position IS '平面位置（源表：平面位置）';


--
-- Name: COLUMN structure_material_item.bottom_elevation; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.structure_material_item.bottom_elevation IS '底标高（源表：底标高）';


--
-- Name: COLUMN structure_material_item.top_elevation; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.structure_material_item.top_elevation IS '顶标高（源表：顶标高）';


--
-- Name: COLUMN structure_material_item.main_section; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.structure_material_item.main_section IS '主零件截面（源表：主零件截面）';


--
-- Name: COLUMN structure_material_item.length_mm; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.structure_material_item.length_mm IS '长度 mm（源表：长度）';


--
-- Name: COLUMN structure_material_item.component_weight_kg; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.structure_material_item.component_weight_kg IS '构件重量 kg（源表：构件重量）';


--
-- Name: COLUMN structure_material_item.coord_xy; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.structure_material_item.coord_xy IS '坐标 X,Y 原文（源表：坐标(X,Y)；源有 65 行是除法公式结果，按 Excel 计算值保留）';


--
-- Name: COLUMN structure_material_item.grid_position; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.structure_material_item.grid_position IS '平面位置（轴网）（源表：平面位置（轴网））';


--
-- Name: COLUMN structure_material_item.floor_label; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.structure_material_item.floor_label IS '层数（源表：层数，可能为 三层~四层 等区间）';


--
-- Name: COLUMN structure_material_item.source_row_no; Type: COMMENT; Schema: material_manager; Owner: -
--

COMMENT ON COLUMN material_manager.structure_material_item.source_row_no IS '源 Excel 行号（S01构件数据库，表头行=1）';


--
-- Name: pipe_material_base pipe_material_base_pkey; Type: CONSTRAINT; Schema: material_manager; Owner: -
--

ALTER TABLE ONLY material_manager.pipe_material_base
    ADD CONSTRAINT pipe_material_base_pkey PRIMARY KEY (id);


--
-- Name: pipe_material_item pipe_material_item_pkey; Type: CONSTRAINT; Schema: material_manager; Owner: -
--

ALTER TABLE ONLY material_manager.pipe_material_item
    ADD CONSTRAINT pipe_material_item_pkey PRIMARY KEY (id);


--
-- Name: structure_material_item structure_material_item_pkey; Type: CONSTRAINT; Schema: material_manager; Owner: -
--

ALTER TABLE ONLY material_manager.structure_material_item
    ADD CONSTRAINT structure_material_item_pkey PRIMARY KEY (id);


--
-- Name: pipe_material_base uq_pipe_material_base_code; Type: CONSTRAINT; Schema: material_manager; Owner: -
--

ALTER TABLE ONLY material_manager.pipe_material_base
    ADD CONSTRAINT uq_pipe_material_base_code UNIQUE (material_code);


--
-- Name: idx_pmb_category; Type: INDEX; Schema: material_manager; Owner: -
--

CREATE INDEX idx_pmb_category ON material_manager.pipe_material_base USING btree (category);


--
-- Name: idx_pmb_material; Type: INDEX; Schema: material_manager; Owner: -
--

CREATE INDEX idx_pmb_material ON material_manager.pipe_material_base USING btree (material);


--
-- Name: idx_pmb_support_drawing; Type: INDEX; Schema: material_manager; Owner: -
--

CREATE INDEX idx_pmb_support_drawing ON material_manager.pipe_material_base USING btree (support_drawing_no);


--
-- Name: idx_pmi_area_line; Type: INDEX; Schema: material_manager; Owner: -
--

CREATE INDEX idx_pmi_area_line ON material_manager.pipe_material_item USING btree (area_no, line_no, page_no, seq_no);


--
-- Name: idx_pmi_category; Type: INDEX; Schema: material_manager; Owner: -
--

CREATE INDEX idx_pmi_category ON material_manager.pipe_material_item USING btree (category);


--
-- Name: idx_pmi_line; Type: INDEX; Schema: material_manager; Owner: -
--

CREATE INDEX idx_pmi_line ON material_manager.pipe_material_item USING btree (line_no);


--
-- Name: idx_pmi_material_code; Type: INDEX; Schema: material_manager; Owner: -
--

CREATE INDEX idx_pmi_material_code ON material_manager.pipe_material_item USING btree (material_code);


--
-- Name: idx_pmi_pipe_class; Type: INDEX; Schema: material_manager; Owner: -
--

CREATE INDEX idx_pmi_pipe_class ON material_manager.pipe_material_item USING btree (pipe_class);


--
-- Name: idx_pmi_status; Type: INDEX; Schema: material_manager; Owner: -
--

CREATE INDEX idx_pmi_status ON material_manager.pipe_material_item USING btree (status);


--
-- Name: idx_smi_category; Type: INDEX; Schema: material_manager; Owner: -
--

CREATE INDEX idx_smi_category ON material_manager.structure_material_item USING btree (category);


--
-- Name: idx_smi_component_no; Type: INDEX; Schema: material_manager; Owner: -
--

CREATE INDEX idx_smi_component_no ON material_manager.structure_material_item USING btree (component_no);


--
-- Name: idx_smi_floor; Type: INDEX; Schema: material_manager; Owner: -
--

CREATE INDEX idx_smi_floor ON material_manager.structure_material_item USING btree (floor_label);


--
-- Name: idx_smi_main_category; Type: INDEX; Schema: material_manager; Owner: -
--

CREATE INDEX idx_smi_main_category ON material_manager.structure_material_item USING btree (main_category);


--
-- Name: idx_smi_section; Type: INDEX; Schema: material_manager; Owner: -
--

CREATE INDEX idx_smi_section ON material_manager.structure_material_item USING btree (main_section);


--
-- PostgreSQL database dump complete
--

\unrestrict MFLsPtpbFxT2ZbmivekAwR2JXefyAJC1QrI9Z2t6kIA7RMOGIvfk0KQB4ho8GdJ

