--
-- PostgreSQL database dump
--

\restrict oH6vKSmilMyYobavaM0gE0KREB1nBZqby6qBQaS2g6C1wDxv6inx0j1VwB1P5Zb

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
-- Name: steel; Type: SCHEMA; Schema: -; Owner: -
--

CREATE SCHEMA steel;


--
-- Name: fn_assembly_sync(); Type: FUNCTION; Schema: steel; Owner: -
--

CREATE FUNCTION steel.fn_assembly_sync() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
DECLARE
  rid varchar;
  rec steel.record%ROWTYPE;
BEGIN
  IF TG_TABLE_NAME = 'record' THEN
    IF TG_OP = 'DELETE' THEN rid := OLD.id; ELSE rid := NEW.id; END IF;
  ELSE
    IF TG_OP = 'DELETE' THEN rid := OLD.record_no; ELSE rid := NEW.record_no; END IF;
  END IF;

  SELECT * INTO rec FROM steel.record WHERE id = rid;
  IF FOUND AND rec.process_step = '组拼' THEN
    INSERT INTO steel.assembly (id, assembly_no, source_record_id, source_record_no, report_date, process_step,
                                device_code, frame_code, leader, total_weight_t, component_count, status,
                                sort, is_deleted, sys_create_datetime, sys_update_datetime)
    VALUES (rec.id, rec.record_no, rec.id, rec.record_no, rec.report_date, '组拼',
            rec.device_code, rec.frame_code, rec.leader, COALESCE(rec.total_weight_kg, 0), 0, '待吊装',
            COALESCE(rec.sort, 0), false, now(), now())
    ON CONFLICT (id) DO UPDATE SET
      assembly_no = EXCLUDED.assembly_no,
      source_record_no = EXCLUDED.source_record_no,
      report_date = EXCLUDED.report_date,
      device_code = EXCLUDED.device_code,
      frame_code = EXCLUDED.frame_code,
      leader = EXCLUDED.leader,
      total_weight_t = EXCLUDED.total_weight_t,
      status = CASE WHEN steel.assembly.status = '作废' AND COALESCE(steel.assembly.used_by_record_no, '') = '' THEN '待吊装' ELSE steel.assembly.status END,
      is_deleted = false,
      sys_update_datetime = now();

    DELETE FROM steel.assembly_item WHERE assembly_id = rec.id;
    INSERT INTO steel.assembly_item (id, assembly_id, assembly_no, component_no, qty, unit_weight_kg, weight_kg, sort, is_deleted, sys_create_datetime, sys_update_datetime)
    SELECT md5(rec.id || ':' || ri.id), rec.id, rec.record_no, ri.component_no, ri.qty, ri.unit_weight_kg, ri.weight_kg,
           row_number() OVER (ORDER BY ri.sort NULLS LAST, ri.id), false, now(), now()
    FROM steel.record_item ri WHERE ri.record_no = rec.id;

    UPDATE steel.assembly a
       SET component_count = (SELECT count(*) FROM steel.assembly_item i WHERE i.assembly_id = a.id),
           total_weight_t = COALESCE(rec.total_weight_kg, 0), sys_update_datetime = now()
     WHERE a.id = rec.id;
  ELSE
    IF rid IS NOT NULL THEN
      UPDATE steel.assembly SET status = '作废', sys_update_datetime = now()
       WHERE source_record_id = rid AND COALESCE(used_by_record_no, '') <> '';
      DELETE FROM steel.assembly WHERE source_record_id = rid AND COALESCE(used_by_record_no, '') = '';
    END IF;
  END IF;

  IF TG_TABLE_NAME = 'record' THEN
    IF TG_OP = 'UPDATE' THEN
      IF OLD.process_step = '吊装' AND COALESCE(OLD.source_assembly_no, '') <> ''
         AND (NEW.process_step IS DISTINCT FROM '吊装' OR COALESCE(NEW.source_assembly_no, '') <> OLD.source_assembly_no) THEN
        UPDATE steel.assembly SET status = '待吊装', used_by_record_no = NULL, used_by_record_id = NULL,
               used_at = NULL, sys_update_datetime = now()
         WHERE assembly_no = OLD.source_assembly_no AND used_by_record_id = OLD.id;
      END IF;
    ELSIF TG_OP = 'DELETE' THEN
      IF OLD.process_step = '吊装' AND COALESCE(OLD.source_assembly_no, '') <> '' THEN
        UPDATE steel.assembly SET status = '待吊装', used_by_record_no = NULL, used_by_record_id = NULL,
               used_at = NULL, sys_update_datetime = now()
         WHERE assembly_no = OLD.source_assembly_no AND used_by_record_id = OLD.id;
      END IF;
    END IF;
    IF TG_OP IN ('INSERT', 'UPDATE') AND NEW.process_step = '吊装' AND COALESCE(NEW.source_assembly_no, '') <> '' THEN
      UPDATE steel.assembly SET status = '已吊装', used_by_record_no = NEW.record_no,
             used_by_record_id = NEW.id, used_at = COALESCE(used_at, now()), sys_update_datetime = now()
       WHERE assembly_no = NEW.source_assembly_no
         AND (used_by_record_id IS NULL OR used_by_record_id = NEW.id);
      IF NOT FOUND THEN
        RAISE EXCEPTION '组拼件 % 不存在或已被其他吊装日报使用', NEW.source_assembly_no;
      END IF;
    END IF;
  END IF;
  RETURN NULL;
END;
$$;


--
-- Name: fn_refresh_component_quota(text[]); Type: FUNCTION; Schema: steel; Owner: -
--

CREATE FUNCTION steel.fn_refresh_component_quota(p_names text[]) RETURNS void
    LANGUAGE plpgsql
    AS $$
begin
  update steel.component c
     set reported_qty = coalesce(s.q, 0),
         remaining_qty = coalesce(c.qty, 0) - coalesce(s.q, 0),
         can_report = case when coalesce(c.qty, 0) - coalesce(s.q, 0) > 0 then 1 else 0 end,
         sys_update_datetime = now()
    from (
      select n.component_no, coalesce(sum(t.qty), 0) as q
        from (select distinct unnest(p_names) as component_no) n
        left join (
          select ri.component_no, ri.qty
            from steel.record_item ri
            join steel.record r on r.id = ri.record_no
           where coalesce(r.process_step, '') <> '吊装'
        ) t on t.component_no = n.component_no
       group by n.component_no
    ) s
   where c.component_no = s.component_no;
end $$;


--
-- Name: trg_component_quota(); Type: FUNCTION; Schema: steel; Owner: -
--

CREATE FUNCTION steel.trg_component_quota() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
begin
  new.remaining_qty := coalesce(new.qty, 0) - coalesce(new.reported_qty, 0);
  new.can_report := case when new.remaining_qty > 0 then 1 else 0 end;
  return new;
end $$;


--
-- Name: trg_record_item_quota(); Type: FUNCTION; Schema: steel; Owner: -
--

CREATE FUNCTION steel.trg_record_item_quota() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
declare
  names text[];
begin
  names := array_remove(array[coalesce(old.component_no, ''), coalesce(new.component_no, '')], '');
  if array_length(names, 1) is not null then
    perform steel.fn_refresh_component_quota(names);
  end if;
  return null;
end $$;


--
-- Name: trg_record_quota(); Type: FUNCTION; Schema: steel; Owner: -
--

CREATE FUNCTION steel.trg_record_quota() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
declare
  rec_id varchar;
  names text[];
begin
  if tg_op = 'DELETE' then
    rec_id := old.id;
  else
    rec_id := new.id;
  end if;
  select array_agg(distinct ri.component_no) into names
    from steel.record_item ri
   where ri.record_no = rec_id;
  if names is not null and array_length(names, 1) is not null then
    perform steel.fn_refresh_component_quota(names);
  end if;
  return null;
end $$;


SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: assembly; Type: TABLE; Schema: steel; Owner: -
--

CREATE TABLE steel.assembly (
    id character varying(36) NOT NULL,
    assembly_no character varying(64) NOT NULL,
    source_record_id character varying(36),
    source_record_no character varying(64),
    report_date date,
    process_step character varying(20) DEFAULT '组拼'::character varying,
    device_code character varying(20),
    frame_code character varying(20),
    leader character varying(255),
    total_weight_t numeric(14,3) DEFAULT 0,
    component_count integer DEFAULT 0,
    status character varying(20) DEFAULT '待吊装'::character varying,
    used_by_record_no character varying(64),
    used_by_record_id character varying(36),
    used_at timestamp without time zone,
    remark character varying(255),
    sort integer DEFAULT 0,
    is_deleted boolean DEFAULT false,
    sys_create_datetime timestamp without time zone DEFAULT now(),
    sys_update_datetime timestamp without time zone DEFAULT now(),
    sys_creator_id character varying(36),
    sys_modifier_id character varying(36),
    sys_dept_id character varying(36)
);


--
-- Name: assembly_item; Type: TABLE; Schema: steel; Owner: -
--

CREATE TABLE steel.assembly_item (
    id character varying(36) NOT NULL,
    assembly_id character varying(36) NOT NULL,
    assembly_no character varying(64),
    component_no character varying(50),
    qty integer,
    unit_weight_kg numeric,
    weight_kg numeric,
    sort integer DEFAULT 0,
    is_deleted boolean DEFAULT false,
    sys_create_datetime timestamp without time zone DEFAULT now(),
    sys_update_datetime timestamp without time zone DEFAULT now()
);


--
-- Name: component; Type: TABLE; Schema: steel; Owner: -
--

CREATE TABLE steel.component (
    id character varying(36) NOT NULL,
    sys_create_datetime timestamp without time zone,
    sys_update_datetime timestamp without time zone,
    sys_creator_id character varying(36),
    sys_modifier_id character varying(36),
    sys_dept_id character varying(36),
    sort integer DEFAULT 0,
    component_no character varying(50) NOT NULL,
    device_code character varying(20) NOT NULL,
    frame_code character varying(20),
    drawing_no character varying(50),
    unit_code character varying(20),
    grid_code character varying(20),
    category_code character varying(20),
    category_class character varying(20),
    serial_no integer,
    section_spec character varying(50),
    section_family character varying(20),
    material character varying(30),
    qty integer,
    unit_weight_kg numeric(12,3),
    surface_area_m2 numeric(14,4),
    fire_area_m2 numeric(20,10),
    fire_weight_kg numeric(20,10),
    remark character varying(255),
    net_weight_kg numeric(12,3),
    unit_weight_fill numeric(12,3),
    reported_qty integer DEFAULT 0 NOT NULL,
    remaining_qty integer DEFAULT 0 NOT NULL,
    can_report smallint DEFAULT 1 NOT NULL
);


--
-- Name: TABLE component; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON TABLE steel.component IS '构件数据库';


--
-- Name: COLUMN component.id; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.component.id IS '主键ID';


--
-- Name: COLUMN component.sys_create_datetime; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.component.sys_create_datetime IS '创建时间';


--
-- Name: COLUMN component.sys_update_datetime; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.component.sys_update_datetime IS '更新时间';


--
-- Name: COLUMN component.sys_creator_id; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.component.sys_creator_id IS '创建人ID';


--
-- Name: COLUMN component.sys_modifier_id; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.component.sys_modifier_id IS '修改人ID';


--
-- Name: COLUMN component.sys_dept_id; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.component.sys_dept_id IS '部门ID';


--
-- Name: COLUMN component.sort; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.component.sort IS '排序';


--
-- Name: COLUMN component.component_no; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.component.component_no IS '构件编号';


--
-- Name: COLUMN component.device_code; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.component.device_code IS '装置';


--
-- Name: COLUMN component.frame_code; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.component.frame_code IS '框架';


--
-- Name: COLUMN component.drawing_no; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.component.drawing_no IS '图号';


--
-- Name: COLUMN component.unit_code; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.component.unit_code IS '装置号';


--
-- Name: COLUMN component.grid_code; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.component.grid_code IS '轴网';


--
-- Name: COLUMN component.category_code; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.component.category_code IS '类别号';


--
-- Name: COLUMN component.category_class; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.component.category_class IS '类别';


--
-- Name: COLUMN component.serial_no; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.component.serial_no IS '序列号';


--
-- Name: COLUMN component.section_spec; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.component.section_spec IS '截面规格';


--
-- Name: COLUMN component.section_family; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.component.section_family IS '截面族';


--
-- Name: COLUMN component.material; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.component.material IS '材质';


--
-- Name: COLUMN component.qty; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.component.qty IS '构件数量';


--
-- Name: COLUMN component.unit_weight_kg; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.component.unit_weight_kg IS '单重(kg)';


--
-- Name: COLUMN component.surface_area_m2; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.component.surface_area_m2 IS '零件总面积(m2)';


--
-- Name: COLUMN component.fire_area_m2; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.component.fire_area_m2 IS '防火面积(m2)';


--
-- Name: COLUMN component.fire_weight_kg; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.component.fire_weight_kg IS '防火重量(kg)';


--
-- Name: COLUMN component.remark; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.component.remark IS '备注';


--
-- Name: COLUMN component.net_weight_kg; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.component.net_weight_kg IS '净重(kg)，构件净重，吨位与到货率基准口径';


--
-- Name: COLUMN component.unit_weight_fill; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.component.unit_weight_fill IS '取用单重(kg)，原单重为空时用净重回填';


--
-- Name: COLUMN component.reported_qty; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.component.reported_qty IS '已在结构日报累计上报数量（record_item.qty 按 component_no 汇总，触发器维护）';


--
-- Name: COLUMN component.remaining_qty; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.component.remaining_qty IS '剩余可报数量 = qty - reported_qty（触发器维护，≤0 表示已报满）';


--
-- Name: COLUMN component.can_report; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.component.can_report IS '是否还有可报数量（1=可报 0=已报满），由触发器维护';


--
-- Name: component_part; Type: TABLE; Schema: steel; Owner: -
--

CREATE TABLE steel.component_part (
    id character varying(36) NOT NULL,
    sys_create_datetime timestamp without time zone,
    sys_update_datetime timestamp without time zone,
    sys_creator_id character varying(36),
    sys_modifier_id character varying(36),
    sys_dept_id character varying(36),
    sort integer DEFAULT 0,
    component_id character varying(36),
    component_no character varying(50) NOT NULL,
    part_no character varying(50) NOT NULL,
    section_spec character varying(50),
    section_family character varying(20),
    material character varying(30),
    length_mm numeric(12,2),
    qty numeric(12,2),
    unit_weight_kg numeric(14,4),
    total_weight_kg numeric(14,4),
    remark character varying(255)
);


--
-- Name: TABLE component_part; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON TABLE steel.component_part IS '构件零件明细（来源：各框架汇总_清洗.xlsx / 零件 sheet）';


--
-- Name: COLUMN component_part.component_id; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.component_part.component_id IS '所属构件 steel.component.id';


--
-- Name: COLUMN component_part.part_no; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.component_part.part_no IS '零件号（熔敷金属/螺栓/下料件号）';


--
-- Name: record; Type: TABLE; Schema: steel; Owner: -
--

CREATE TABLE steel.record (
    id character varying(36) NOT NULL,
    sys_create_datetime timestamp without time zone,
    sys_update_datetime timestamp without time zone,
    sys_creator_id character varying(36),
    sys_modifier_id character varying(36),
    sys_dept_id character varying(36),
    sort integer DEFAULT 0,
    report_date date,
    record_no character varying(50),
    device_code character varying(20),
    frame_code character varying(20),
    leader character varying(50),
    crew_members character varying(255),
    total_weight_kg numeric(12,3),
    process_step character varying(10),
    qty integer,
    source_assembly_no character varying(64)
);


--
-- Name: TABLE record; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON TABLE steel.record IS '结构日报';


--
-- Name: COLUMN record.id; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.record.id IS '主键ID';


--
-- Name: COLUMN record.sys_create_datetime; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.record.sys_create_datetime IS '创建时间';


--
-- Name: COLUMN record.sys_update_datetime; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.record.sys_update_datetime IS '更新时间';


--
-- Name: COLUMN record.sys_creator_id; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.record.sys_creator_id IS '创建人ID';


--
-- Name: COLUMN record.sys_modifier_id; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.record.sys_modifier_id IS '修改人ID';


--
-- Name: COLUMN record.sys_dept_id; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.record.sys_dept_id IS '部门ID';


--
-- Name: COLUMN record.sort; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.record.sort IS '排序';


--
-- Name: COLUMN record.report_date; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.record.report_date IS '日期';


--
-- Name: COLUMN record.record_no; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.record.record_no IS '日报编号';


--
-- Name: COLUMN record.device_code; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.record.device_code IS '装置';


--
-- Name: COLUMN record.frame_code; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.record.frame_code IS '框架';


--
-- Name: COLUMN record.leader; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.record.leader IS '班组长';


--
-- Name: COLUMN record.crew_members; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.record.crew_members IS '组员';


--
-- Name: COLUMN record.total_weight_kg; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.record.total_weight_kg IS '总重量';


--
-- Name: COLUMN record.process_step; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.record.process_step IS '工序';


--
-- Name: COLUMN record.qty; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.record.qty IS '件数';


--
-- Name: record_item; Type: TABLE; Schema: steel; Owner: -
--

CREATE TABLE steel.record_item (
    id character varying(36) NOT NULL,
    sys_create_datetime timestamp without time zone,
    sys_update_datetime timestamp without time zone,
    sys_creator_id character varying(36),
    sys_modifier_id character varying(36),
    sys_dept_id character varying(36),
    sort integer DEFAULT 0,
    component_no character varying(50),
    record_no character varying(36),
    unit_weight_kg numeric(10,2),
    weight_kg numeric(10,2),
    qty integer
);


--
-- Name: TABLE record_item; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON TABLE steel.record_item IS '结构日报明细';


--
-- Name: COLUMN record_item.id; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.record_item.id IS '主键ID';


--
-- Name: COLUMN record_item.sys_create_datetime; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.record_item.sys_create_datetime IS '创建时间';


--
-- Name: COLUMN record_item.sys_update_datetime; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.record_item.sys_update_datetime IS '更新时间';


--
-- Name: COLUMN record_item.sys_creator_id; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.record_item.sys_creator_id IS '创建人ID';


--
-- Name: COLUMN record_item.sys_modifier_id; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.record_item.sys_modifier_id IS '修改人ID';


--
-- Name: COLUMN record_item.sys_dept_id; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.record_item.sys_dept_id IS '部门ID';


--
-- Name: COLUMN record_item.sort; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.record_item.sort IS '排序';


--
-- Name: COLUMN record_item.component_no; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.record_item.component_no IS '构件编号';


--
-- Name: COLUMN record_item.record_no; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.record_item.record_no IS '日报编号';


--
-- Name: COLUMN record_item.unit_weight_kg; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.record_item.unit_weight_kg IS '单重';


--
-- Name: COLUMN record_item.weight_kg; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.record_item.weight_kg IS '总重';


--
-- Name: COLUMN record_item.qty; Type: COMMENT; Schema: steel; Owner: -
--

COMMENT ON COLUMN steel.record_item.qty IS '数量';


--
-- Name: assembly_item assembly_item_pkey; Type: CONSTRAINT; Schema: steel; Owner: -
--

ALTER TABLE ONLY steel.assembly_item
    ADD CONSTRAINT assembly_item_pkey PRIMARY KEY (id);


--
-- Name: assembly assembly_pkey; Type: CONSTRAINT; Schema: steel; Owner: -
--

ALTER TABLE ONLY steel.assembly
    ADD CONSTRAINT assembly_pkey PRIMARY KEY (id);


--
-- Name: component_part component_part_pkey; Type: CONSTRAINT; Schema: steel; Owner: -
--

ALTER TABLE ONLY steel.component_part
    ADD CONSTRAINT component_part_pkey PRIMARY KEY (id);


--
-- Name: component component_pkey; Type: CONSTRAINT; Schema: steel; Owner: -
--

ALTER TABLE ONLY steel.component
    ADD CONSTRAINT component_pkey PRIMARY KEY (id);


--
-- Name: record_item record_item_pkey; Type: CONSTRAINT; Schema: steel; Owner: -
--

ALTER TABLE ONLY steel.record_item
    ADD CONSTRAINT record_item_pkey PRIMARY KEY (id);


--
-- Name: record record_pkey; Type: CONSTRAINT; Schema: steel; Owner: -
--

ALTER TABLE ONLY steel.record
    ADD CONSTRAINT record_pkey PRIMARY KEY (id);


--
-- Name: idx_steel_assembly_item_asm; Type: INDEX; Schema: steel; Owner: -
--

CREATE INDEX idx_steel_assembly_item_asm ON steel.assembly_item USING btree (assembly_id);


--
-- Name: idx_steel_component_frame; Type: INDEX; Schema: steel; Owner: -
--

CREATE INDEX idx_steel_component_frame ON steel.component USING btree (frame_code, component_no);


--
-- Name: idx_steel_component_part_cid; Type: INDEX; Schema: steel; Owner: -
--

CREATE INDEX idx_steel_component_part_cid ON steel.component_part USING btree (component_id, sort);


--
-- Name: idx_steel_component_part_no; Type: INDEX; Schema: steel; Owner: -
--

CREATE INDEX idx_steel_component_part_no ON steel.component_part USING btree (component_no);


--
-- Name: uq_steel_assembly_no; Type: INDEX; Schema: steel; Owner: -
--

CREATE UNIQUE INDEX uq_steel_assembly_no ON steel.assembly USING btree (assembly_no);


--
-- Name: uq_steel_assembly_source; Type: INDEX; Schema: steel; Owner: -
--

CREATE UNIQUE INDEX uq_steel_assembly_source ON steel.assembly USING btree (source_record_id) WHERE (source_record_id IS NOT NULL);


--
-- Name: uq_steel_component_no; Type: INDEX; Schema: steel; Owner: -
--

CREATE UNIQUE INDEX uq_steel_component_no ON steel.component USING btree (component_no);


--
-- Name: uq_steel_record_hoist_assembly; Type: INDEX; Schema: steel; Owner: -
--

CREATE UNIQUE INDEX uq_steel_record_hoist_assembly ON steel.record USING btree (source_assembly_no) WHERE (((process_step)::text = '吊装'::text) AND (source_assembly_no IS NOT NULL) AND ((source_assembly_no)::text <> ''::text));


--
-- Name: component trg_component_quota; Type: TRIGGER; Schema: steel; Owner: -
--

CREATE TRIGGER trg_component_quota BEFORE INSERT OR UPDATE OF qty, reported_qty ON steel.component FOR EACH ROW EXECUTE FUNCTION steel.trg_component_quota();


--
-- Name: record_item trg_record_item_quota; Type: TRIGGER; Schema: steel; Owner: -
--

CREATE TRIGGER trg_record_item_quota AFTER INSERT OR DELETE OR UPDATE ON steel.record_item FOR EACH ROW EXECUTE FUNCTION steel.trg_record_item_quota();


--
-- Name: record trg_record_quota_del; Type: TRIGGER; Schema: steel; Owner: -
--

CREATE TRIGGER trg_record_quota_del AFTER DELETE ON steel.record FOR EACH ROW EXECUTE FUNCTION steel.trg_record_quota();


--
-- Name: record trg_record_quota_upd; Type: TRIGGER; Schema: steel; Owner: -
--

CREATE TRIGGER trg_record_quota_upd AFTER UPDATE OF process_step ON steel.record FOR EACH ROW EXECUTE FUNCTION steel.trg_record_quota();


--
-- Name: record trg_steel_record_assembly; Type: TRIGGER; Schema: steel; Owner: -
--

CREATE TRIGGER trg_steel_record_assembly AFTER INSERT OR DELETE OR UPDATE ON steel.record FOR EACH ROW EXECUTE FUNCTION steel.fn_assembly_sync();


--
-- Name: record_item trg_steel_record_item_assembly; Type: TRIGGER; Schema: steel; Owner: -
--

CREATE TRIGGER trg_steel_record_item_assembly AFTER INSERT OR DELETE OR UPDATE ON steel.record_item FOR EACH ROW EXECUTE FUNCTION steel.fn_assembly_sync();


--
-- PostgreSQL database dump complete
--

\unrestrict oH6vKSmilMyYobavaM0gE0KREB1nBZqby6qBQaS2g6C1wDxv6inx0j1VwB1P5Zb

