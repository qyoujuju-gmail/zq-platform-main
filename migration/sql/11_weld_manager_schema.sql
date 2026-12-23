--
-- PostgreSQL database dump
--

\restrict QERgBbmwHR04ZUDWNXotfmcMOhxHtaGoMGsYsw0XOA0bBdO4gDflhIeygLB0YSq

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
-- Name: weld_manager; Type: SCHEMA; Schema: -; Owner: -
--

CREATE SCHEMA weld_manager;


--
-- Name: _wq_parsed; Type: TYPE; Schema: weld_manager; Owner: -
--

CREATE TYPE weld_manager._wq_parsed AS (
	method text,
	material text,
	min_diameter numeric,
	max_thickness numeric
);


--
-- Name: fn_fill_weld_joint_id(); Type: FUNCTION; Schema: weld_manager; Owner: -
--

CREATE FUNCTION weld_manager.fn_fill_weld_joint_id() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
DECLARE
  v_id varchar(36);
BEGIN
  IF NEW.weld_joint_no IS NULL OR NEW.weld_joint_no = '' THEN
    RETURN NEW;
  END IF;
  IF NEW.unit_no IS NULL OR NEW.unit_no = ''
     OR NEW.line_no IS NULL OR NEW.line_no = '' THEN
    RETURN NEW;
  END IF;

  -- UPDATE 且业务键未变、原 id 已有值时，不重算
  IF TG_OP = 'UPDATE'
     AND NEW.weld_joint_no IS NOT DISTINCT FROM OLD.weld_joint_no
     AND NEW.unit_no      IS NOT DISTINCT FROM OLD.unit_no
     AND NEW.line_no      IS NOT DISTINCT FROM OLD.line_no
     AND NEW.weld_joint_id IS NOT NULL AND NEW.weld_joint_id <> '' THEN
    RETURN NEW;
  END IF;

  SELECT wj.id INTO v_id
  FROM weld_manager.weld_joint wj
  WHERE wj.unit_no = NEW.unit_no
    AND wj.line_no = NEW.line_no
    AND wj.weld_joint_no = NEW.weld_joint_no
  LIMIT 1;

  -- 命中才覆盖；未命中保留原值（避免把手工/历史值清空）
  IF v_id IS NOT NULL THEN
    NEW.weld_joint_id := v_id;
  END IF;

  RETURN NEW;
END;
$$;


--
-- Name: fn_fill_weld_record_item_parent_fields(); Type: FUNCTION; Schema: weld_manager; Owner: -
--

CREATE FUNCTION weld_manager.fn_fill_weld_record_item_parent_fields() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
DECLARE
  p weld_manager.weld_record%ROWTYPE;
BEGIN
  IF NEW.record_id IS NULL OR NEW.record_id = '' THEN
    RETURN NEW;
  END IF;

  SELECT * INTO p FROM weld_manager.weld_record WHERE id = NEW.record_id;
  IF NOT FOUND THEN
    RETURN NEW;
  END IF;

  -- 字符字段：仅当明细为空字符串或 NULL 时回填
  IF NEW.unit_no       IS NULL OR NEW.unit_no = ''       THEN NEW.unit_no       := p.unit_no;       END IF;
  IF NEW.line_no       IS NULL OR NEW.line_no = ''       THEN NEW.line_no       := p.line_no;       END IF;
  IF NEW.fitter        IS NULL OR NEW.fitter = ''        THEN NEW.fitter        := p.fitter;        END IF;
  IF NEW.welder        IS NULL OR NEW.welder = ''        THEN NEW.welder        := p.welder;        END IF;
  IF NEW.welder_no     IS NULL OR NEW.welder_no = ''     THEN NEW.welder_no     := p.welder_no;     END IF;
  IF NEW.tack_welder   IS NULL OR NEW.tack_welder = ''   THEN NEW.tack_welder   := p.tack_welder;   END IF;

  -- 日期字段：仅当 NULL 时回填
  IF NEW.welding_date  IS NULL THEN NEW.welding_date  := p.welding_date;  END IF;
  IF NEW.alignment_date IS NULL THEN NEW.alignment_date := p.alignment_date; END IF;

  RETURN NEW;
END;
$$;


--
-- Name: fn_generate_commissions(character varying, character varying, character varying, character varying); Type: FUNCTION; Schema: weld_manager; Owner: -
--

CREATE FUNCTION weld_manager.fn_generate_commissions(p_method_group character varying DEFAULT NULL::character varying, p_welding_type character varying DEFAULT NULL::character varying, p_creator_id character varying DEFAULT NULL::character varying, p_mode character varying DEFAULT 'prepare'::character varying) RETURNS integer
    LANGUAGE plpgsql
    AS $_$
DECLARE
  v_batch record;
  v_key text;
  v_wm varchar;
  v_pending integer;
  v_project_code varchar;
  v_prefix varchar;
  v_commission_no varchar;
  v_commission_id varchar;
  v_seq integer;
  v_count integer := 0;
  v_group_fields text;
  v_group_expr text;
BEGIN
  -- p_mode：prepare=预生成（预委托草稿，不回写）；confirm=确认（转正 + 回写）
  IF p_mode IS NULL OR p_mode = '' OR p_mode LIKE '%{%' THEN p_mode := 'prepare'; END IF;
  IF p_mode NOT IN ('prepare', 'confirm') THEN
    RAISE EXCEPTION 'p_mode 非法（只允许 prepare / confirm）: %', p_mode;
  END IF;

  IF p_method_group IS NULL OR p_method_group = '' OR p_method_group LIKE '%{%' THEN p_method_group := NULL; END IF;
  IF p_welding_type IS NULL OR p_welding_type = '' OR p_welding_type LIKE '%{%' THEN p_welding_type := NULL; END IF;
  IF p_creator_id IS NOT NULL AND p_creator_id LIKE '%{%' THEN p_creator_id := NULL; END IF;

  -- ===================== confirm：预委托 → 已委托 + 回写 =====================
  IF p_mode = 'confirm' THEN
    DROP TABLE IF EXISTS pg_temp.tmp_confirm_batch;
    CREATE TEMP TABLE tmp_confirm_batch ON COMMIT DROP AS
      SELECT b.id, b.batch_no, b.unit_no, b.line_no, b.inspection_method, b.welding_type
      FROM weld_manager.inspection_sample_batch b
      WHERE b.status = '预委托'
        AND (p_welding_type IS NULL OR b.welding_type = p_welding_type)
        AND (p_method_group IS NULL OR
             CASE WHEN b.inspection_method IN ('PA','UT','TOFD') THEN 'RT'
                  WHEN b.inspection_method = 'MT' THEN 'PT'
                  ELSE b.inspection_method END = p_method_group)
        -- 只认真有委托单的批次：草稿被整张删掉时不能算已委托
        AND EXISTS (SELECT 1 FROM weld_manager.inspection_commission c
                    WHERE c.inspection_batch = b.batch_no
                      AND c.unit_no = b.unit_no AND c.line_no = b.line_no);

    SELECT count(*) INTO v_count FROM tmp_confirm_batch;

    UPDATE weld_manager.inspection_sample_batch b
    SET status = '已委托'
    FROM tmp_confirm_batch t
    WHERE b.id = t.id;

    -- 回写按「委托明细」走，不按抽口明细：人工删掉的行不该被标成已委托
    -- §088：按检测路径写 weld_record_item 两列；同一道口的所有明细行同值
    UPDATE weld_manager.weld_record_item wi
    SET inspection_batch_rt = CASE WHEN mg.g = 'RT' THEN c.inspection_batch ELSE wi.inspection_batch_rt END,
        inspection_batch_pt = CASE WHEN mg.g = 'PT' THEN c.inspection_batch ELSE wi.inspection_batch_pt END,
           inspection_mark      = c.inspection_method,
        sys_update_datetime  = now()
    FROM weld_manager.inspection_commission c
    JOIN weld_manager.inspection_commission_item ci
      ON ci.inspection_commission_id = c.id
    JOIN tmp_confirm_batch t
      ON t.batch_no = c.inspection_batch
      AND t.unit_no = c.unit_no AND t.line_no = c.line_no
    CROSS JOIN LATERAL (SELECT CASE WHEN c.inspection_method IN ('PA','UT','TOFD') THEN 'RT'
                                    WHEN c.inspection_method = 'MT' THEN 'PT'
                                    ELSE c.inspection_method END AS g) mg
    WHERE wi.weld_joint_id = ci.weld_joint_id
      AND (CASE WHEN mg.g = 'RT'
                THEN wi.inspection_batch_rt IS DISTINCT FROM c.inspection_batch
                ELSE wi.inspection_batch_pt IS DISTINCT FROM c.inspection_batch END
         OR wi.inspection_mark IS DISTINCT FROM c.inspection_method);

    -- §099 抽口工作区收尾：本批确认委托后，整张清空批次子表
    --   （用户 2026-10-12 定：批次一委托就整张清空，不按委托明细逐行删）
    --   记录不丢：委托明细 inspection_commission_item 里有 weld_joint_id 可查回
    DELETE FROM weld_manager.inspection_sample_item it
    USING tmp_confirm_batch t
    WHERE it.record_id = t.id;

    RETURN v_count;
  END IF;

  -- ===================== prepare：预生成（草稿，不回写） =====================
  SELECT config_value INTO v_project_code FROM public.core_system_config WHERE config_key='project_code';
  IF v_project_code IS NULL OR v_project_code = '' THEN
    RAISE EXCEPTION '未配置项目码 core_system_config.project_code';
  END IF;

  SELECT nullif(btrim(config_value), '') INTO v_group_fields
  FROM public.core_system_config WHERE config_key = 'commission_group_fields';
  v_group_fields := coalesce(v_group_fields, 'welding_method');
  IF v_group_fields !~ '^[a-z_]+(,[a-z_]+)*$' THEN
    RAISE EXCEPTION 'commission_group_fields 非法（只允许逗号分隔的小写列名）: %', v_group_fields;
  END IF;
  SELECT string_agg(format('coalesce(wj.%I::text, chr(1))', btrim(f)), ' || chr(2) || ')
    INTO v_group_expr
  FROM unnest(string_to_array(v_group_fields, ',')) AS f;

  FOR v_batch IN
    SELECT b.* FROM weld_manager.inspection_sample_batch b
    WHERE (b.status IS NULL OR b.status = '')
      AND b.inspection_method IS NOT NULL AND b.welding_type IS NOT NULL
      AND (p_welding_type IS NULL OR b.welding_type = p_welding_type)
      AND (p_method_group IS NULL OR
           CASE WHEN b.inspection_method IN ('PA','UT','TOFD') THEN 'RT'
                WHEN b.inspection_method = 'MT' THEN 'PT'
                ELSE b.inspection_method END = p_method_group)
    ORDER BY b.batch_no, b.unit_no, b.line_no
  LOOP
    FOR v_key, v_wm IN EXECUTE format($f$
      SELECT (%s)::text AS k, max(wj.welding_method) AS wm
      FROM weld_manager.inspection_sample_item i
      JOIN weld_manager.weld_joint wj ON wj.id = i.weld_joint_id
      WHERE i.batch_no = $1 AND i.unit_no = $2 AND i.line_no = $3
        AND i.inspection_method = $4 AND i.welding_type = $5
      GROUP BY (%s)::text
      ORDER BY 1
    $f$, v_group_expr, v_group_expr)
    USING v_batch.batch_no, v_batch.unit_no, v_batch.line_no, v_batch.inspection_method, v_batch.welding_type
    LOOP
      EXECUTE format($f$
        SELECT count(*) FROM weld_manager.inspection_sample_item i
        JOIN weld_manager.weld_joint wj ON wj.id = i.weld_joint_id
        WHERE i.batch_no = $1 AND i.unit_no = $2 AND i.line_no = $3
          AND i.inspection_method = $4 AND i.welding_type = $5
          AND (%s)::text = $6
          AND NOT EXISTS (
            SELECT 1 FROM weld_manager.inspection_commission_item ci
            JOIN weld_manager.inspection_commission c ON c.id = ci.inspection_commission_id
            WHERE ci.weld_joint_id = i.weld_joint_id
              AND (CASE WHEN c.inspection_method IN ('PA','UT','TOFD') THEN 'RT'
                        WHEN c.inspection_method = 'MT' THEN 'PT'
                        ELSE c.inspection_method END)
                = (CASE WHEN $4 IN ('PA','UT','TOFD') THEN 'RT'
                        WHEN $4 = 'MT' THEN 'PT'
                        ELSE $4 END)
          )
      $f$, v_group_expr)
      INTO v_pending
      USING v_batch.batch_no, v_batch.unit_no, v_batch.line_no, v_batch.inspection_method, v_batch.welding_type, v_key;
      IF v_pending = 0 THEN CONTINUE; END IF;

      v_prefix := v_project_code || '-' || v_batch.inspection_method || split_part(v_batch.unit_no, '/', 2);

      -- §118 优先复用「已释放」的号：取该前缀登记表里最小的，原子占用后删掉那条登记。
      -- 水位线 public.code_sequence.current_seq 语义不变 = 已发出的最大号，**只增不减**；
      -- 捡到空号时不动水位线，只有走到「水位线+1」时才推进它。
      -- 号池按「检测方式+区域」隔离（prefix 里已含这两段），释放的号只在同前缀内复用。
      WITH claim AS (
             SELECT r.seq
               FROM weld_manager.commission_no_release r
              WHERE r.business_type = 'inspection_commission'
                AND r.prefix = v_prefix
                AND coalesce(r.is_deleted, false) = false
              ORDER BY r.seq
              LIMIT 1
              FOR UPDATE SKIP LOCKED
           ), taken AS (
             DELETE FROM weld_manager.commission_no_release r
              USING claim c
              WHERE r.business_type = 'inspection_commission'
                AND r.prefix = v_prefix
                AND r.seq = c.seq
              RETURNING r.seq
           )
      SELECT seq INTO v_seq FROM taken;

      IF v_seq IS NULL THEN
        INSERT INTO public.code_sequence (id, business_type, prefix, date_key, current_seq, is_deleted, sort)
        VALUES (substr(replace(gen_random_uuid()::text,'-',''),1,21), 'inspection_commission', v_prefix, '', 0, false, 0)
        ON CONFLICT (business_type, prefix, date_key) WHERE is_deleted = false
          DO NOTHING;

        UPDATE public.code_sequence
           SET current_seq = coalesce(current_seq, 0) + 1,
               sys_update_datetime = now()
         WHERE business_type = 'inspection_commission'
           AND prefix = v_prefix
           AND date_key = ''
           AND is_deleted = false
        RETURNING current_seq INTO v_seq;
      END IF;

      v_commission_no := v_prefix || '-' || lpad(v_seq::text, 4, '0');

      INSERT INTO weld_manager.inspection_commission
        (id, commission_no, unit_no, line_no, inspection_ratio, inspection_method, inspection_batch,
         welding_method, commission_date, status, project_code, sys_creator_id, sort)
      VALUES (gen_random_uuid()::text, v_commission_no, v_batch.unit_no, v_batch.line_no,
              v_batch.inspection_ratio, v_batch.inspection_method, v_batch.batch_no,
              v_wm, CURRENT_DATE, '草稿', v_project_code, p_creator_id, 0)
      ON CONFLICT (commission_no) DO NOTHING
      RETURNING id INTO v_commission_id;
      IF v_commission_id IS NULL THEN
        SELECT id INTO v_commission_id FROM weld_manager.inspection_commission WHERE commission_no = v_commission_no;
      END IF;

      EXECUTE format($f$
        INSERT INTO weld_manager.inspection_commission_item
          (id, commission_no, weld_joint_no, weld_no, weld_joint_id, weld_record_id, unit_no, line_no, welder,
           welding_size, material, welding_method, sys_creator_id, sort, inspection_commission_id)
        SELECT gen_random_uuid()::text, %L, i.weld_joint_no, i.weld_no, i.weld_joint_id,
               wri.id, i.unit_no, i.line_no,
               left(replace(replace(replace(coalesce(wri.welder_no,''), '[',''), ']',''), '"',''), 20),
               pp.spec, wj.material, wj.welding_method, %L, 0, %L
        FROM weld_manager.inspection_sample_item i
        JOIN weld_manager.weld_joint wj ON wj.id = i.weld_joint_id
        LEFT JOIN weld_manager.pipe_param pp
          ON pp.nominal_diameter = wj.nominal_diameter AND pp.grade = wj.grade
        LEFT JOIN LATERAL (
          SELECT w.id, w.welder_no FROM weld_manager.weld_record_item w
          WHERE w.weld_joint_id = i.weld_joint_id
          ORDER BY w.welding_date DESC NULLS LAST, w.sort LIMIT 1
        ) wri ON TRUE
        WHERE i.batch_no = %L AND i.unit_no = %L AND i.line_no = %L
          AND i.inspection_method = %L AND i.welding_type = %L
          AND (%s)::text = %L
        ON CONFLICT (commission_no, weld_record_id) DO NOTHING
      $f$, v_commission_no, p_creator_id, v_commission_id,
           v_batch.batch_no, v_batch.unit_no, v_batch.line_no, v_batch.inspection_method, v_batch.welding_type,
           v_group_expr, v_key);

      v_count := v_count + 1;
    END LOOP;

    -- §082 变化点①：预生成阶段不再回写 weld_joint.inspection_batch（挪到 confirm）
    -- §082 变化点②：批次状态写「预委托」而不是「已委托」
    UPDATE weld_manager.inspection_sample_batch SET status = '预委托' WHERE id = v_batch.id;
  END LOOP;

  RETURN v_count;
END;
$_$;


--
-- Name: fn_internal_rework_close(); Type: FUNCTION; Schema: weld_manager; Owner: -
--

CREATE FUNCTION weld_manager.fn_internal_rework_close() RETURNS trigger
    LANGUAGE plpgsql
    AS $$ BEGIN IF (SELECT COALESCE(enabled, false) FROM weld_manager.feature_switch WHERE switch_code = 'internal_rework') <> true OR NEW.result IS DISTINCT FROM 'Y' THEN RETURN NEW; END IF; UPDATE weld_manager.inspection_commission_item i SET result = 'Y', result_date = COALESCE(i.result_date, CURRENT_DATE) FROM weld_manager.inspection_commission c WHERE c.commission_no = i.commission_no AND i.weld_no = NEW.weld_no AND (NEW.line_no IS NULL OR i.line_no = NEW.line_no) AND (NEW.commission_no IS NULL OR i.commission_no = NEW.commission_no) AND c.status = '进行中'; RETURN NEW; END; $$;


--
-- Name: fn_norm_material(text); Type: FUNCTION; Schema: weld_manager; Owner: -
--

CREATE FUNCTION weld_manager.fn_norm_material(p_tok text) RETURNS text
    LANGUAGE plpgsql IMMUTABLE
    AS $$
DECLARE v TEXT := p_tok;
BEGIN
    v := replace(v, 'III', 'Ⅲ');
    v := replace(v, 'IV',  'Ⅳ');
    v := replace(v, 'II',  'Ⅱ');
    v := replace(v, 'V',   'Ⅴ');
    RETURN v;
END;
$$;


--
-- Name: fn_parse_qual_part(text, numeric); Type: FUNCTION; Schema: weld_manager; Owner: -
--

CREATE FUNCTION weld_manager.fn_parse_qual_part(p_part text, p_shared_d numeric) RETURNS weld_manager._wq_parsed
    LANGUAGE plpgsql IMMUTABLE
    AS $$
DECLARE
    v_method TEXT;
    v_pos    TEXT;
    v_mat_tok TEXT;
    v_material TEXT;
    v_td TEXT[];
    v_th NUMERIC;
    v_dia NUMERIC;
    v_min_d NUMERIC;
    v_max_t NUMERIC;
BEGIN
    -- 焊接方法
    SELECT INTO v_method (regexp_match(p_part, '^(GTAW|SMAW|GMAW)'))[1];
    IF v_method IS NULL THEN
        RETURN (NULL, NULL, NULL, NULL)::"weld_manager"."_wq_parsed";
    END IF;
    -- 板类位置（3G / 3G(K)）只焊板材，不参与焊接资质计算；仅管类（6G/6FG/5G…）计算。
    -- 位置代号为代号第 3 段，如 GTAW-FeⅡ-3G-… / SMAW-FeII-3G(K)-…
    SELECT INTO v_pos (regexp_split_to_array(p_part, '-'))[3];
    IF v_pos LIKE '3G%' THEN
        RETURN (NULL, NULL, NULL, NULL)::"weld_manager"."_wq_parsed";
    END IF;
    -- 材质类别（兼容 Unicode 与 ASCII 罗马数字：FeⅡ / FeII / NiⅤ / TiⅡ）
    SELECT INTO v_mat_tok (regexp_match(p_part, '([A-Za-z]+(?:[Ⅰ-Ⅴ]+|II|III|IV|V))'))[1];
    IF v_mat_tok IS NULL THEN
        RETURN (v_method, NULL, NULL, NULL)::"weld_manager"."_wq_parsed";
    END IF;
    v_material := "weld_manager"."fn_norm_material"(v_mat_tok);
    -- 厚度 / 外径（取第一个 “厚/外” 对；忽略末尾填充范围代号 02/11/12）
    SELECT INTO v_td regexp_match(p_part, '(\d+(?:\.\d+)?)/(\d+(?:\.\d+)?)');
    IF v_td IS NULL THEN
        RETURN (v_method, v_material, NULL, NULL)::"weld_manager"."_wq_parsed";
    END IF;
    v_th  := v_td[1]::NUMERIC;
    v_dia := CASE WHEN p_shared_d IS NOT NULL THEN p_shared_d ELSE v_td[2]::NUMERIC END;
    -- 可焊最小外径
    IF v_dia IS NULL THEN
        v_min_d := NULL;
    ELSIF v_dia >= 76 THEN
        v_min_d := 76;
    ELSIF v_dia >= 25 THEN
        v_min_d := 25;
    ELSE
        v_min_d := v_dia;
    END IF;
    -- 可焊最大壁厚
    IF v_th >= 12 THEN
        v_max_t := v_th * 10;
    ELSE
        v_max_t := v_th * 2;
    END IF;
    RETURN (v_method, v_material, v_min_d, v_max_t)::"weld_manager"."_wq_parsed";
END;
$$;


--
-- Name: fn_qual_accepted(text); Type: FUNCTION; Schema: weld_manager; Owner: -
--

CREATE FUNCTION weld_manager.fn_qual_accepted(p_required text) RETURNS text[]
    LANGUAGE sql IMMUTABLE
    AS $$
    SELECT CASE p_required
        WHEN 'FeⅠ' THEN ARRAY['FeⅠ','FeⅡ','FeⅢ']
        WHEN 'FeⅡ' THEN ARRAY['FeⅡ','FeⅢ']
        WHEN 'FeⅢ' THEN ARRAY['FeⅢ']
        WHEN 'FeⅣ' THEN ARRAY['FeⅣ']
        ELSE ARRAY[p_required]
    END;
$$;


--
-- Name: fn_qual_material_category(text); Type: FUNCTION; Schema: weld_manager; Owner: -
--

CREATE FUNCTION weld_manager.fn_qual_material_category(p_material text) RETURNS text
    LANGUAGE sql STABLE
    AS $$
    SELECT CASE
        WHEN pm.material_category_id ~ '^[0-9a-fA-F]{8}-' THEN
            (SELECT mc.material_category
               FROM weld_manager.material_category mc
              WHERE mc.id = pm.material_category_id)
        WHEN coalesce(btrim(pm.material_category_id), '') <> '' THEN
            'Fe' || pm.material_category_id
        ELSE NULL
    END
    FROM weld_manager.pipe_material pm
    WHERE pm.material = p_material
    LIMIT 1;
$$;


--
-- Name: fn_qual_parse(text); Type: FUNCTION; Schema: weld_manager; Owner: -
--

CREATE FUNCTION weld_manager.fn_qual_parse(p_welder_id text) RETURNS TABLE(material text, method text, joint_form text, pos text, min_dia numeric, max_thk numeric, expiry date, src_code text)
    LANGUAGE plpgsql STABLE
    AS $$
DECLARE
    v_item  record;
    v_lines text[];
    v_line  text;
    v_parts text[];
    v_part  text;
    p1      record;
    p2      record;
    v_key   text;
BEGIN
    FOR v_item IN
        SELECT qual_code, expiry_date
          FROM weld_manager.welder_qualification_item
         WHERE welder_id = p_welder_id
         ORDER BY sort, id
    LOOP
        v_lines := regexp_split_to_array(coalesce(v_item.qual_code, ''), E'[\n;；]+');
        FOREACH v_line IN ARRAY v_lines LOOP
            v_line := btrim(v_line);
            CONTINUE WHEN v_line = '';

            v_parts := string_to_array(v_line, '和');

            -- 逐段展开
            FOREACH v_part IN ARRAY v_parts LOOP
                v_part := btrim(v_part);
                CONTINUE WHEN v_part = '';
                SELECT * INTO p1 FROM weld_manager.fn_qual_part(v_part);
                CONTINUE WHEN p1.method IS NULL OR p1.material IS NULL OR p1.pos IS NULL;
                CONTINUE WHEN p1.pos LIKE '3G%';   -- 板材项目不参与

                material := p1.material;
                method := p1.method;
                joint_form := p1.joint_form;
                pos := p1.pos;
                min_dia := p1.min_dia;
                max_thk := p1.max_thk;
                expiry := v_item.expiry_date;
                src_code := v_part;
                RETURN NEXT;
            END LOOP;

            -- 两段组合：再补一条组合行，厚度取两法之和
            IF coalesce(array_length(v_parts, 1), 0) = 2 THEN
                SELECT * INTO p1 FROM weld_manager.fn_qual_part(btrim(v_parts[1]));
                SELECT * INTO p2 FROM weld_manager.fn_qual_part(btrim(v_parts[2]));
                IF p1.method IS NOT NULL AND p2.method IS NOT NULL
                   AND p1.material IS NOT NULL AND p1.material = p2.material
                   AND p1.pos IS NOT NULL AND p1.pos NOT LIKE '3G%'
                THEN
                    v_key := array_to_string(
                        ARRAY(SELECT unnest(ARRAY[p1.method, p2.method]) ORDER BY 1), '+');
                    material := p1.material;
                    method := v_key;
                    joint_form := p1.joint_form;
                    pos := p1.pos;
                    min_dia := least(p1.min_dia, p2.min_dia);
                    max_thk := CASE
                        WHEN p1.max_thk IS NULL OR p2.max_thk IS NULL THEN NULL
                        ELSE p1.max_thk + p2.max_thk
                    END;
                    expiry := v_item.expiry_date;
                    src_code := v_line;
                    RETURN NEXT;
                END IF;
            END IF;
        END LOOP;
    END LOOP;
END;
$$;


--
-- Name: fn_qual_part(text); Type: FUNCTION; Schema: weld_manager; Owner: -
--

CREATE FUNCTION weld_manager.fn_qual_part(p_part text, OUT method text, OUT material text, OUT pos text, OUT min_dia numeric, OUT max_thk numeric, OUT joint_form text) RETURNS record
    LANGUAGE plpgsql IMMUTABLE
    AS $_$
DECLARE
    v_arr text[];
    v_tok text;
    v_td  text;
    v_thk numeric;
    v_dia numeric;
BEGIN
    method := (regexp_match(p_part, '^\(?[Yy]?\)?\s*(GTAW|SMAW|GMAW|FCAW|SAW)'))[1];
    IF method IS NULL THEN RETURN; END IF;

    v_arr := string_to_array(p_part, '-');
    pos := v_arr[3];
    IF pos IS NULL THEN RETURN; END IF;

    v_tok := (regexp_match(p_part, '([A-Za-z]+(?:[Ⅰ-Ⅴ]+|II|III|IV|V))'))[1];
    material := weld_manager.fn_norm_material(v_tok);
    IF material IS NULL THEN RETURN; END IF;

    -- FG / xF 为角焊缝项目，其余按对接
    joint_form := CASE
        WHEN pos LIKE '%FG%' OR pos ~ '^[1-5]F' THEN 'FW'
        ELSE 'BW'
    END;

    IF coalesce(array_length(v_arr, 1), 0) >= 4 THEN
        v_td := btrim(v_arr[4]);
        IF v_td ~ '^[0-9.]+/[0-9.]+$' THEN
            v_thk := split_part(v_td, '/', 1)::numeric;
            v_dia := split_part(v_td, '/', 2)::numeric;
        ELSIF v_td ~ '^[0-9.]+$' THEN
            v_thk := v_td::numeric;
        END IF;
    END IF;

    -- 表A-8 管径覆盖
    min_dia := CASE
        WHEN v_dia IS NULL THEN NULL
        WHEN v_dia < 25 THEN v_dia
        WHEN v_dia < 76 THEN 25
        ELSE 76
    END;

    -- 表A-7 厚度覆盖（≥12 为不限，用 NULL 表示）
    max_thk := CASE
        WHEN v_thk IS NULL THEN NULL
        WHEN v_thk < 12 THEN v_thk * 2
        ELSE NULL
    END;
END;
$_$;


--
-- Name: fn_refresh_all_welder_qualification(); Type: FUNCTION; Schema: weld_manager; Owner: -
--

CREATE FUNCTION weld_manager.fn_refresh_all_welder_qualification() RETURNS void
    LANGUAGE plpgsql
    AS $$
DECLARE v_id VARCHAR(36);
BEGIN
    FOR v_id IN SELECT "id" FROM "weld_manager"."welder" LOOP
        PERFORM "weld_manager"."fn_refresh_welder_qualification"(v_id);
    END LOOP;
END;
$$;


--
-- Name: fn_refresh_welder_qualification(character varying); Type: FUNCTION; Schema: weld_manager; Owner: -
--

CREATE FUNCTION weld_manager.fn_refresh_welder_qualification(p_welder_id character varying) RETURNS void
    LANGUAGE plpgsql
    AS $$
DECLARE
    v_item   RECORD;
    v_lines  TEXT[];
    v_line   TEXT;
    v_parts  TEXT[];
    v_shared_d NUMERIC;
    v_td     TEXT[];
    r1       "weld_manager"."_wq_parsed";
    r2       "weld_manager"."_wq_parsed";
BEGIN
    DELETE FROM "weld_manager"."welder_welding_qualification" WHERE "welder_id" = p_welder_id;

    CREATE TEMP TABLE IF NOT EXISTS _wq_parse (
        material      TEXT,
        method        TEXT,
        min_diameter  NUMERIC,
        max_thickness NUMERIC,
        expiry        DATE
    ) ON COMMIT DROP;
    DELETE FROM _wq_parse;

    FOR v_item IN
        SELECT "qual_code", "expiry_date"
        FROM "weld_manager"."welder_qualification_item"
        WHERE "welder_id" = p_welder_id
    LOOP
        -- 按 换行 / 半角分号 / 全角分号 拆分为独立合格项目
        v_lines := regexp_split_to_array(v_item."qual_code", E'[\n;；]+');
        FOREACH v_line IN ARRAY v_lines
        LOOP
            v_line := trim(v_line);
            IF v_line = '' OR v_line IS NULL THEN
                CONTINUE;
            END IF;

            IF position('和' in v_line) > 0 THEN
                -- 组合项目：拆两段，共享外径取前段外径
                v_parts := string_to_array(v_line, '和');
                SELECT INTO v_td (regexp_match(v_parts[1], '(\d+(?:\.\d+)?)/(\d+(?:\.\d+)?)'));
                v_shared_d := CASE WHEN v_td IS NOT NULL THEN v_td[2]::NUMERIC ELSE NULL END;

                SELECT * INTO r1 FROM "weld_manager"."fn_parse_qual_part"(v_parts[1], v_shared_d);
                IF r1.method IS NOT NULL AND r1.material IS NOT NULL THEN
                    INSERT INTO _wq_parse VALUES (r1.material, r1.method, r1.min_diameter, r1.max_thickness, v_item."expiry_date");
                END IF;

                SELECT * INTO r2 FROM "weld_manager"."fn_parse_qual_part"(v_parts[2], v_shared_d);
                IF r2.method IS NOT NULL AND r2.material IS NOT NULL THEN
                    INSERT INTO _wq_parse VALUES (r2.material, r2.method, r2.min_diameter, r2.max_thickness, v_item."expiry_date");
                END IF;

                -- 组合记录 GTAW+SMAW：厚度为两法之和，外径取共享值
                IF r1.method IS NOT NULL AND r2.method IS NOT NULL
                   AND r1.max_thickness IS NOT NULL AND r2.max_thickness IS NOT NULL THEN
                    INSERT INTO _wq_parse VALUES (
                        r1.material,
                        r1.method || '+' || r2.method,
                        LEAST(r1.min_diameter, r2.min_diameter),
                        r1.max_thickness + r2.max_thickness,
                        v_item."expiry_date"
                    );
                END IF;
            ELSE
                SELECT * INTO r1 FROM "weld_manager"."fn_parse_qual_part"(v_line, NULL);
                IF r1.method IS NOT NULL AND r1.material IS NOT NULL THEN
                    INSERT INTO _wq_parse VALUES (r1.material, r1.method, r1.min_diameter, r1.max_thickness, v_item."expiry_date");
                END IF;
            END IF;
        END LOOP;
    END LOOP;

    -- 聚合落库（粒度：焊工 × 材质 × 焊接方法）
    INSERT INTO "weld_manager"."welder_welding_qualification"
        ("id", "welder_id", "material_category", "welding_method", "min_diameter", "max_thickness", "expiry_date", "sys_create_datetime", "sort")
    SELECT
        gen_random_uuid()::TEXT,
        p_welder_id,
        "material",
        "method",
        MIN("min_diameter"),
        MAX("max_thickness"),
        MIN("expiry"),
        now(),
        0
    FROM _wq_parse
    GROUP BY "material", "method";

    DROP TABLE IF EXISTS _wq_parse;
END;
$$;


--
-- Name: fn_reset_weld_joint_process_on_del(); Type: FUNCTION; Schema: weld_manager; Owner: -
--

CREATE FUNCTION weld_manager.fn_reset_weld_joint_process_on_del() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
BEGIN
  IF OLD.weld_joint_id IS NOT NULL THEN
    IF NOT EXISTS (
      SELECT 1 FROM weld_manager.weld_record_item wri
       WHERE wri.weld_joint_id = OLD.weld_joint_id
    ) THEN
      UPDATE weld_manager.weld_joint
         SET process = NULL
       WHERE id = OLD.weld_joint_id
         AND process = '已焊接';
    END IF;
  END IF;
  RETURN OLD;
END;
$$;


--
-- Name: fn_set_commission_acceptance_level(); Type: FUNCTION; Schema: weld_manager; Owner: -
--

CREATE FUNCTION weld_manager.fn_set_commission_acceptance_level() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
DECLARE
  v_level varchar;
BEGIN
  SELECT r.acceptance_level INTO v_level
  FROM weld_manager.acceptance_level_rule r
  WHERE upper(btrim(r.inspection_method::text)) = upper(btrim(coalesce(NEW.inspection_method, '')))
    AND (r.ratio_min IS NULL OR coalesce(NEW.inspection_ratio, 0) >= r.ratio_min)
    AND (r.ratio_max IS NULL OR coalesce(NEW.inspection_ratio, 0) <  r.ratio_max)
  ORDER BY (r.ratio_min IS NULL), r.ratio_min DESC NULLS LAST, r.sort
  LIMIT 1;

  IF TG_OP = 'INSERT'
     OR NEW.acceptance_level IS NULL OR btrim(NEW.acceptance_level) = ''
     OR NEW.inspection_method IS DISTINCT FROM OLD.inspection_method
     OR NEW.inspection_ratio IS DISTINCT FROM OLD.inspection_ratio THEN
    NEW.acceptance_level := coalesce(v_level, NEW.acceptance_level);
  END IF;
  RETURN NEW;
END; $$;


--
-- Name: fn_set_weld_joint_process_on_record(); Type: FUNCTION; Schema: weld_manager; Owner: -
--

CREATE FUNCTION weld_manager.fn_set_weld_joint_process_on_record() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
BEGIN
  IF NEW.weld_joint_id IS NOT NULL THEN
    UPDATE weld_manager.weld_joint
       SET process = '已焊接'
     WHERE id = NEW.weld_joint_id
       AND (process IS NULL OR process = '');
    UPDATE weld_manager.weld_record_item
       SET process = '已焊接'
     WHERE id = NEW.id
       AND (process IS NULL OR process = '');
  END IF;
  RETURN NEW;
END;
$$;


--
-- Name: fn_set_weld_joint_seq(); Type: FUNCTION; Schema: weld_manager; Owner: -
--

CREATE FUNCTION weld_manager.fn_set_weld_joint_seq() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
DECLARE
    m text;
BEGIN
    m := (regexp_match(NEW.weld_joint_no, '(\d+)'))[1];
    NEW.weld_seq := CASE WHEN m IS NULL THEN NULL ELSE m::integer END;
    RETURN NEW;
END;
$$;


--
-- Name: FUNCTION fn_set_weld_joint_seq(); Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON FUNCTION weld_manager.fn_set_weld_joint_seq() IS '焊口序号派生：取焊口编号里第一段数字（基号整数），无数字则为 NULL';


--
-- Name: fn_set_weld_joint_spec(); Type: FUNCTION; Schema: weld_manager; Owner: -
--

CREATE FUNCTION weld_manager.fn_set_weld_joint_spec() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
BEGIN
  -- 仅"普通口"（有公称通径+壁厚等级）参与派生；管架口（无 DN/grade）一律保留手填值
  IF NEW.nominal_diameter IS NOT NULL AND NEW.grade IS NOT NULL
     AND (TG_OP = 'INSERT'
          OR NEW.spec IS NULL OR btrim(NEW.spec) = ''
          OR NEW.nominal_diameter IS DISTINCT FROM OLD.nominal_diameter
          OR NEW.grade IS DISTINCT FROM OLD.grade) THEN
    SELECT pp.spec INTO NEW.spec
    FROM weld_manager.pipe_param pp
    WHERE pp.nominal_diameter = NEW.nominal_diameter AND pp.grade = NEW.grade;
  END IF;
  RETURN NEW;
END;
$$;


--
-- Name: fn_sync_commission_status(); Type: FUNCTION; Schema: weld_manager; Owner: -
--

CREATE FUNCTION weld_manager.fn_sync_commission_status() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
DECLARE
    v_rec VARCHAR(36);
BEGIN
    -- DELETE 触发时 NEW 为 NULL, 需按 TG_OP 取 OLD/NEW
    IF TG_OP = 'DELETE' THEN
        v_rec := OLD."weld_record_id";
    ELSE
        v_rec := NEW."weld_record_id";
    END IF;
    IF v_rec IS NULL THEN
        RETURN COALESCE(NEW, OLD);
    END IF;

    UPDATE "weld_manager"."inspection_commission" cc
    SET "status" = CASE WHEN sub."commission_closed" THEN '已关闭' ELSE '进行中' END
    FROM (
        WITH wj_latest AS (
            SELECT i2."weld_record_id",
                   (array_agg(i2."result" ORDER BY c2."rework_round" DESC, c2."commission_date" DESC, c2."commission_no" DESC))[1] AS latest_result
            FROM "weld_manager"."inspection_commission_item" i2
            JOIN "weld_manager"."inspection_commission" c2 ON c2."commission_no" = i2."commission_no"
            GROUP BY i2."weld_record_id"
        )
        SELECT cc2."commission_no",
               BOOL_AND(COALESCE(w."latest_result" = 'Y', FALSE)) AS commission_closed
        FROM "weld_manager"."inspection_commission" cc2
        JOIN "weld_manager"."inspection_commission_item" i ON i."commission_no" = cc2."commission_no"
        JOIN wj_latest w ON w."weld_record_id" = i."weld_record_id"
        WHERE cc2."commission_no" IN (
            SELECT "commission_no" FROM "weld_manager"."inspection_commission_item"
            WHERE "weld_record_id" = v_rec
        )
        GROUP BY cc2."commission_no"
    ) sub
    -- ▼▼▼ §115 唯一改动：已作废的单不参与状态同步（否则「作废」会被算回「进行中」）
    WHERE cc."commission_no" = sub."commission_no"
      AND cc."status" IS DISTINCT FROM '作废'
    -- ▲▲▲
    ;
    RETURN COALESCE(NEW, OLD);
END;
$$;


--
-- Name: fn_sync_person_from_user(); Type: FUNCTION; Schema: weld_manager; Owner: -
--

CREATE FUNCTION weld_manager.fn_sync_person_from_user() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
DECLARE
  v_person_id varchar;
  v_old_phone text;
  v_new_phone text;
  v_title text;
  v_placeholder text;
  v_name_changed boolean := false;
  v_mobile_changed boolean := false;
  v_title_changed boolean := false;
  v_restored boolean := false;
BEGIN
  IF TG_OP = 'DELETE' THEN
    v_old_phone := btrim(COALESCE(OLD.mobile, ''));
    UPDATE weld_manager.person_info
       SET is_valid = false, sys_update_datetime = now()
     WHERE (v_old_phone <> '' AND btrim(COALESCE(phone, '')) = v_old_phone)
        OR id_card = left('待补录-' || OLD.id, 20);
    RETURN OLD;
  END IF;

  IF TG_OP = 'UPDATE' THEN
    IF NEW.name IS NOT DISTINCT FROM OLD.name
       AND NEW.mobile IS NOT DISTINCT FROM OLD.mobile
       AND NEW.title IS NOT DISTINCT FROM OLD.title
       AND NEW.is_deleted IS NOT DISTINCT FROM OLD.is_deleted THEN
      RETURN NEW;
    END IF;
    v_old_phone := btrim(COALESCE(OLD.mobile, ''));
    v_name_changed := NEW.name IS DISTINCT FROM OLD.name;
    v_mobile_changed := NEW.mobile IS DISTINCT FROM OLD.mobile;
    v_title_changed := NEW.title IS DISTINCT FROM OLD.title;
    v_restored := COALESCE(OLD.is_deleted, false) AND NOT COALESCE(NEW.is_deleted, false);
  ELSE
    v_old_phone := '';
    v_name_changed := true;
    v_mobile_changed := true;
    v_title_changed := true;
  END IF;

  v_new_phone := btrim(COALESCE(NEW.mobile, ''));
  v_title := NULLIF(btrim(COALESCE(NEW.title, '')), '');
  v_placeholder := left('待补录-' || NEW.id, 20);

  IF v_old_phone <> '' THEN
    SELECT id INTO v_person_id FROM weld_manager.person_info
     WHERE btrim(COALESCE(phone, '')) = v_old_phone
     ORDER BY sys_create_datetime NULLS LAST, id LIMIT 1;
  END IF;
  IF v_person_id IS NULL AND v_new_phone <> '' THEN
    SELECT id INTO v_person_id FROM weld_manager.person_info
     WHERE btrim(COALESCE(phone, '')) = v_new_phone
     ORDER BY sys_create_datetime NULLS LAST, id LIMIT 1;
  END IF;
  IF v_person_id IS NULL THEN
    SELECT id INTO v_person_id FROM weld_manager.person_info WHERE id_card = v_placeholder LIMIT 1;
  END IF;

  IF v_person_id IS NOT NULL THEN
    UPDATE weld_manager.person_info p
       SET name = CASE WHEN v_name_changed THEN NEW.name ELSE p.name END,
           phone = CASE WHEN v_mobile_changed AND v_new_phone <> '' THEN NEW.mobile ELSE p.phone END,
           work_type = CASE WHEN v_title_changed THEN v_title ELSE p.work_type END,
           is_valid = CASE
                        WHEN COALESCE(NEW.is_deleted, false) THEN false
                        WHEN v_restored THEN true
                        ELSE p.is_valid
                      END,
           sys_update_datetime = now(),
           sys_modifier_id = 'core_user_sync'
     WHERE p.id = v_person_id;
  ELSIF NOT COALESCE(NEW.is_deleted, false) AND v_title IS NOT NULL THEN
    INSERT INTO weld_manager.person_info
      (id, sort, sys_create_datetime, sys_update_datetime, sys_creator_id, sys_modifier_id,
       name, id_card, id_card_valid_forever, phone, work_type, is_valid)
    VALUES (substr(replace(gen_random_uuid()::text, '-', ''), 1, 21), 0, now(), now(),
            'core_user_sync', 'core_user_sync',
            NEW.name, v_placeholder, false, NULLIF(v_new_phone, ''), v_title, true);
  END IF;
  RETURN NEW;
END;
$$;


--
-- Name: fn_weld_qual_check(text, date, text); Type: FUNCTION; Schema: weld_manager; Owner: -
--

CREATE FUNCTION weld_manager.fn_weld_qual_check(p_welder_no text, p_welding_date date, p_joint_ids text) RETURNS TABLE(weld_joint_id text, weld_joint_no text, ok boolean, reason text)
    LANGUAGE sql STABLE
    AS $$
WITH w AS (
    SELECT wl.id
      FROM weld_manager.welder wl
     WHERE wl.welder_no = btrim(regexp_replace(coalesce(p_welder_no, ''), '[\[\]"]', '', 'g'))
     LIMIT 1
), q AS MATERIALIZED (
    SELECT * FROM weld_manager.fn_qual_parse((SELECT id FROM w))
), base AS (
    SELECT wj.id,
           wj.weld_joint_no,
           wj.welding_type,
           wj.welding_method,
           wj.material,
           (regexp_match(coalesce(wj.spec, ''), '([0-9.]+)\s*[×x]\s*([0-9.]+)'))[1]::numeric AS od,
           (regexp_match(coalesce(wj.spec, ''), '([0-9.]+)\s*[×x]\s*([0-9.]+)'))[2]::numeric AS thk,
           weld_manager.fn_qual_material_category(wj.material) AS cat,
           coalesce(p_welding_date, current_date) AS wdate
      FROM weld_manager.weld_joint wj
     WHERE wj.id = ANY (string_to_array(coalesce(p_joint_ids, ''), ','))
), cal AS (
    SELECT b.*,
           weld_manager.fn_qual_accepted(b.cat) AS acc,
           (SELECT string_agg(m, '+' ORDER BY m)
              FROM (SELECT DISTINCT btrim(x) AS m
                      FROM unnest(string_to_array(coalesce(b.welding_method, ''), '+')) x
                     WHERE btrim(x) <> '') s) AS req
      FROM base b
), ev AS (
    SELECT c.*,
           (SELECT count(*) FROM w) AS n_welder,
           EXISTS (SELECT 1 FROM q) AS has_any,
           EXISTS (SELECT 1 FROM q WHERE q.material = ANY(c.acc)) AS has_mat,
           EXISTS (SELECT 1 FROM q
                    WHERE q.material = ANY(c.acc) AND q.expiry >= c.wdate) AS has_valid,
           EXISTS (SELECT 1 FROM q
                    WHERE q.material = ANY(c.acc) AND q.expiry >= c.wdate
                      AND q.method = c.req) AS has_meth,
           EXISTS (SELECT 1 FROM q
                    WHERE q.material = ANY(c.acc) AND q.expiry >= c.wdate
                      AND q.method = c.req AND q.pos LIKE '6G%') AS has_pos,
           EXISTS (SELECT 1 FROM q
                    WHERE q.material = ANY(c.acc) AND q.expiry >= c.wdate
                      AND q.method = c.req AND q.pos LIKE '6G%'
                      AND (q.min_dia IS NULL OR c.od IS NULL OR q.min_dia <= c.od)) AS has_dia,
           EXISTS (SELECT 1 FROM q
                    WHERE q.material = ANY(c.acc) AND q.expiry >= c.wdate
                      AND q.method = c.req AND q.pos LIKE '6G%'
                      AND (q.min_dia IS NULL OR c.od IS NULL OR q.min_dia <= c.od)
                      AND (q.max_thk IS NULL OR c.thk IS NULL OR q.max_thk >= c.thk)) AS has_thk
      FROM cal c
)
SELECT e.id,
       e.weld_joint_no,
       CASE
           WHEN e.n_welder = 0 THEN false
           WHEN e.welding_type = 'SC' THEN true
           WHEN e.cat IS NULL OR e.req IS NULL THEN false
           WHEN e.welding_type IN ('SW', 'DW')
               THEN e.has_any AND e.has_mat AND e.has_valid AND e.has_meth
           ELSE e.has_any AND e.has_mat AND e.has_valid AND e.has_meth
                AND e.has_pos AND e.has_dia AND e.has_thk
       END AS ok,
       CASE
           WHEN e.n_welder = 0 THEN
               '焊工号未登记：' || coalesce(nullif(btrim(regexp_replace(coalesce(p_welder_no, ''), '[\[\]"]', '', 'g')), ''), '(空)')
           WHEN e.welding_type = 'SC' THEN
               '螺纹连接，无需焊接资质'
           WHEN e.cat IS NULL THEN
               '材质未维护：' || coalesce(e.material, '(空)')
           WHEN e.req IS NULL THEN
               '焊口未维护焊接方法'
           WHEN NOT e.has_any THEN
               '无资质项目（合格项目未录入）'
           WHEN NOT e.has_mat THEN
               '材质类别不符（焊口 ' || e.cat || '，持证 ' ||
               coalesce((SELECT string_agg(DISTINCT q.material, '/') FROM q), '无') || '）'
           WHEN NOT e.has_valid THEN
               '资质已过期（最近到期 ' ||
               coalesce((SELECT max(q.expiry)::text FROM q WHERE q.material = ANY(e.acc)), '-') || '）'
           WHEN NOT e.has_meth THEN
               '焊接方法不覆盖（焊口 ' || e.req || '，持证 ' ||
               coalesce((SELECT string_agg(DISTINCT q.method, '/') FROM q
                          WHERE q.material = ANY(e.acc) AND q.expiry >= e.wdate), '无') || '）'
           WHEN e.welding_type IN ('SW', 'DW') THEN
               '角焊缝，由管对接项目覆盖'
           WHEN NOT e.has_pos THEN
               '焊接位置不覆盖（需 6G）'
           WHEN NOT e.has_dia THEN
               '管径 φ' || e.od || ' 超出持证范围（下限 φ' ||
               coalesce((SELECT min(q.min_dia)::text FROM q
                          WHERE q.material = ANY(e.acc) AND q.expiry >= e.wdate
                            AND q.method = e.req AND q.pos LIKE '6G%'), '-') || '）'
           WHEN NOT e.has_thk THEN
               '壁厚 ' || e.thk || ' 超出持证范围（上限 ' ||
               coalesce((SELECT max(q.max_thk)::text FROM q
                          WHERE q.material = ANY(e.acc) AND q.expiry >= e.wdate
                            AND q.method = e.req AND q.pos LIKE '6G%'
                            AND (q.min_dia IS NULL OR e.od IS NULL OR q.min_dia <= e.od)), '-') || '）'
           ELSE '符合'
       END AS reason
  FROM ev e
 ORDER BY e.weld_joint_no;
$$;


--
-- Name: fn_weld_qual_check_by_no(text, date, text, text, text); Type: FUNCTION; Schema: weld_manager; Owner: -
--

CREATE FUNCTION weld_manager.fn_weld_qual_check_by_no(p_welder_no text, p_welding_date date, p_unit_no text, p_line_no text, p_joint_nos text) RETURNS TABLE(weld_joint_id text, weld_joint_no text, ok boolean, reason text)
    LANGUAGE sql STABLE
    AS $$
WITH refs AS (
    SELECT DISTINCT btrim(x) AS no
      FROM unnest(string_to_array(coalesce(p_joint_nos, ''), ',')) x
     WHERE btrim(x) <> ''
), r AS (
    SELECT refs.no,
           (SELECT wj.id FROM weld_manager.weld_joint wj
             WHERE wj.unit_no = btrim(coalesce(p_unit_no, ''))
               AND wj.line_no = btrim(coalesce(p_line_no, ''))
               AND wj.weld_joint_no = refs.no
             LIMIT 1) AS id
      FROM refs
), chk AS (
    SELECT * FROM weld_manager.fn_weld_qual_check(
        p_welder_no,
        p_welding_date,
        (SELECT string_agg(id, ',') FROM r WHERE id IS NOT NULL))
)
SELECT coalesce(c.weld_joint_id, ''),
       r.no,
       coalesce(c.ok, false),
       coalesce(c.reason, '焊口未找到（单元号/管线号/焊口编号不匹配）')
  FROM r
  LEFT JOIN chk c ON c.weld_joint_id = r.id
 ORDER BY r.no;
$$;


--
-- Name: fn_wqi_refresh_qual(); Type: FUNCTION; Schema: weld_manager; Owner: -
--

CREATE FUNCTION weld_manager.fn_wqi_refresh_qual() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
BEGIN
    IF TG_OP = 'DELETE' THEN
        PERFORM "weld_manager"."fn_refresh_welder_qualification"(OLD."welder_id");
        RETURN OLD;
    ELSE
        PERFORM "weld_manager"."fn_refresh_welder_qualification"(NEW."welder_id");
        RETURN NEW;
    END IF;
END;
$$;


--
-- Name: trg_commission_before_delete(); Type: FUNCTION; Schema: weld_manager; Owner: -
--

CREATE FUNCTION weld_manager.trg_commission_before_delete() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
BEGIN
  IF OLD.status IS DISTINCT FROM '作废' THEN
    RAISE EXCEPTION '只能释放已作废的委托单（% 当前状态：%）。请先把状态改成「作废」再删除。',
      OLD.commission_no, COALESCE(OLD.status, '(空)');
  END IF;

  -- 兜底：万一快照不在（例如作废后有人手工清过归档表），这里补一份主表快照。
  -- 明细此时已被平台删掉，救不回来 —— 所以快照的正主仍是「作废时」那次。
  IF NOT EXISTS (SELECT 1 FROM weld_manager.commission_archive WHERE src_id = OLD.id) THEN
    INSERT INTO weld_manager.commission_archive
      (id, src_id, commission_no, archived_at, archive_reason, payload,
       sort, is_deleted, sys_create_datetime, sys_update_datetime, sys_creator_id)
    VALUES
      (substr(replace(gen_random_uuid()::text,'-',''),1,21),
       OLD.id, OLD.commission_no, now(), '释放号段时补快照（明细已被平台删除）', to_jsonb(OLD),
       0, false, now(), now(), 'local');
  END IF;

  -- 外键 fk_inspection_commission 是 NO ACTION，必须先删明细再删单
  -- （即便平台已经删过，这里再删一次是空操作，无害）
  DELETE FROM weld_manager.inspection_commission_item
   WHERE inspection_commission_id = OLD.id;

  INSERT INTO weld_manager.commission_no_release
    (id, business_type, prefix, seq, commission_no, released_at, reason,
     sort, is_deleted, sys_create_datetime, sys_update_datetime, sys_creator_id)
  VALUES
    (substr(replace(gen_random_uuid()::text,'-',''),1,21),
     'inspection_commission',
     substring(OLD.commission_no from 1 for length(OLD.commission_no) - 5),
     substring(OLD.commission_no from (length(OLD.commission_no) - 3))::int,
     OLD.commission_no, now(), '委托单作废后释放号段',
     0, false, now(), now(), 'local')
  ON CONFLICT (business_type, prefix, seq) DO NOTHING;

  RAISE NOTICE '§117 委托单 % 已释放：号已登记（快照在 commission_archive / commission_item_archive）',
    OLD.commission_no;
  RETURN OLD;
END;
$$;


--
-- Name: trg_commission_status_sync(); Type: FUNCTION; Schema: weld_manager; Owner: -
--

CREATE FUNCTION weld_manager.trg_commission_status_sync() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
BEGIN
  IF NEW.status = '作废' AND OLD.status IS DISTINCT FROM '作废' THEN
    -- ① 回清 weld_record_item 的标识/批号（与 fn_generate_commissions 写入口径对称）
    UPDATE weld_manager.weld_record_item wi
       SET inspection_batch_rt = CASE WHEN mg.g = 'RT' THEN NULL ELSE wi.inspection_batch_rt END,
           inspection_batch_pt = CASE WHEN mg.g = 'PT' THEN NULL ELSE wi.inspection_batch_pt END,
           inspection_mark     = NULL,
           sys_update_datetime = now()
      FROM weld_manager.inspection_commission_item ci
      CROSS JOIN LATERAL (SELECT CASE WHEN NEW.inspection_method IN ('PA','UT','TOFD') THEN 'RT'
                                      WHEN NEW.inspection_method = 'MT' THEN 'PT'
                                      ELSE NEW.inspection_method END AS g) mg
     WHERE wi.weld_joint_id = ci.weld_joint_id
       AND ci.inspection_commission_id = NEW.id
       AND NOT EXISTS (
             SELECT 1 FROM weld_manager.inspection_commission_item ci2
             JOIN weld_manager.inspection_commission c2 ON c2.id = ci2.inspection_commission_id
            WHERE ci2.weld_joint_id = wi.weld_joint_id
              AND c2.id <> NEW.id
              AND c2.status IS DISTINCT FROM '作废');

    -- ② 批次退回：该批次已无其它有效委托单 → 退回未委托
    UPDATE weld_manager.inspection_sample_batch b
       SET status = NULL, sys_update_datetime = now()
     WHERE b.batch_no = NEW.inspection_batch
       AND NOT EXISTS (
             SELECT 1 FROM weld_manager.inspection_commission c2
            WHERE c2.inspection_batch = NEW.inspection_batch
              AND c2.id <> NEW.id
              AND c2.status IS DISTINCT FROM '作废');

    -- ③ 归档（**必须在明细还在的时候做**——平台删单时先删子表，那时已来不及）
    DELETE FROM weld_manager.commission_item_archive WHERE src_commission_id = NEW.id;
    DELETE FROM weld_manager.commission_archive     WHERE src_id = NEW.id;

    INSERT INTO weld_manager.commission_archive
      (id, src_id, commission_no, archived_at, archive_reason, payload,
       sort, is_deleted, sys_create_datetime, sys_update_datetime, sys_creator_id)
    SELECT substr(replace(gen_random_uuid()::text,'-',''),1,21),
           c.id, c.commission_no, now(), '委托单作废时快照（释放号段后保留）', to_jsonb(c),
           0, false, now(), now(), 'local'
      FROM weld_manager.inspection_commission c
     WHERE c.id = NEW.id;

    INSERT INTO weld_manager.commission_item_archive
      (id, src_id, src_commission_id, commission_no, archived_at, payload,
       sort, is_deleted, sys_create_datetime, sys_update_datetime, sys_creator_id)
    SELECT substr(replace(gen_random_uuid()::text,'-',''),1,21),
           ci.id, ci.inspection_commission_id, ci.commission_no, now(), to_jsonb(ci),
           0, false, now(), now(), 'local'
      FROM weld_manager.inspection_commission_item ci
     WHERE ci.inspection_commission_id = NEW.id;

    RAISE NOTICE '§117 委托单 % 已作废：回清标识/批号，并归档主表+明细 % 行',
      NEW.commission_no,
      (SELECT count(*) FROM weld_manager.commission_item_archive WHERE src_commission_id = NEW.id);

  ELSIF NEW.status IS DISTINCT FROM '作废' AND OLD.status = '作废' THEN
    -- ④ 恢复：先清掉快照（明细可能已被改过，旧快照会过期），再重写标识/批号
    DELETE FROM weld_manager.commission_item_archive WHERE src_commission_id = NEW.id;
    DELETE FROM weld_manager.commission_archive     WHERE src_id = NEW.id;

    UPDATE weld_manager.weld_record_item wi
       SET inspection_batch_rt = CASE WHEN mg.g = 'RT' THEN NEW.inspection_batch ELSE wi.inspection_batch_rt END,
           inspection_batch_pt = CASE WHEN mg.g = 'PT' THEN NEW.inspection_batch ELSE wi.inspection_batch_pt END,
           inspection_mark     = NEW.inspection_method,
           sys_update_datetime = now()
      FROM weld_manager.inspection_commission_item ci
      CROSS JOIN LATERAL (SELECT CASE WHEN NEW.inspection_method IN ('PA','UT','TOFD') THEN 'RT'
                                      WHEN NEW.inspection_method = 'MT' THEN 'PT'
                                      ELSE NEW.inspection_method END AS g) mg
     WHERE wi.weld_joint_id = ci.weld_joint_id
       AND ci.inspection_commission_id = NEW.id
       AND NOT EXISTS (
             SELECT 1 FROM weld_manager.inspection_commission_item ci2
             JOIN weld_manager.inspection_commission c2 ON c2.id = ci2.inspection_commission_id
            WHERE ci2.weld_joint_id = wi.weld_joint_id
              AND c2.id <> NEW.id
              AND c2.status IS DISTINCT FROM '作废');

    UPDATE weld_manager.inspection_sample_batch b
       SET status = '已委托', sys_update_datetime = now()
     WHERE b.batch_no = NEW.inspection_batch;

    RAISE NOTICE '§117 委托单 % 已恢复：快照已清除，标识/批号已重写', NEW.commission_no;
  END IF;

  RETURN NEW;
END;
$$;


SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: acceptance_level_rule; Type: TABLE; Schema: weld_manager; Owner: -
--

CREATE TABLE weld_manager.acceptance_level_rule (
    id character varying(36) NOT NULL,
    sys_create_datetime timestamp without time zone,
    sys_update_datetime timestamp without time zone,
    sys_creator_id character varying(36),
    sys_modifier_id character varying(36),
    sys_dept_id character varying(36),
    sort integer,
    inspection_method character varying(10) NOT NULL,
    ratio_min numeric,
    ratio_max numeric,
    acceptance_level character varying(4) NOT NULL,
    remark text
);


--
-- Name: TABLE acceptance_level_rule; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON TABLE weld_manager.acceptance_level_rule IS '合格等级规则表：按「检测方式 + 检测比例区间」派生委托单表头的合格等级';


--
-- Name: COLUMN acceptance_level_rule.id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.acceptance_level_rule.id IS '主键ID';


--
-- Name: COLUMN acceptance_level_rule.sys_create_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.acceptance_level_rule.sys_create_datetime IS '创建时间';


--
-- Name: COLUMN acceptance_level_rule.sys_update_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.acceptance_level_rule.sys_update_datetime IS '更新时间';


--
-- Name: COLUMN acceptance_level_rule.sys_creator_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.acceptance_level_rule.sys_creator_id IS '创建人ID';


--
-- Name: COLUMN acceptance_level_rule.sys_modifier_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.acceptance_level_rule.sys_modifier_id IS '修改人ID';


--
-- Name: COLUMN acceptance_level_rule.sys_dept_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.acceptance_level_rule.sys_dept_id IS '部门ID';


--
-- Name: COLUMN acceptance_level_rule.sort; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.acceptance_level_rule.sort IS '排序';


--
-- Name: COLUMN acceptance_level_rule.inspection_method; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.acceptance_level_rule.inspection_method IS '检测方式（对接 inspection_method 字典：RT/PA/PT/UT/TOFD/MT）';


--
-- Name: COLUMN acceptance_level_rule.ratio_min; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.acceptance_level_rule.ratio_min IS '检测比例下限（含），NULL = 不限';


--
-- Name: COLUMN acceptance_level_rule.ratio_max; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.acceptance_level_rule.ratio_max IS '检测比例上限（不含），NULL = 不限';


--
-- Name: COLUMN acceptance_level_rule.acceptance_level; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.acceptance_level_rule.acceptance_level IS '合格等级（Ⅰ/Ⅱ/Ⅲ/Ⅳ）';


--
-- Name: COLUMN acceptance_level_rule.remark; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.acceptance_level_rule.remark IS '备注';


--
-- Name: commission_archive; Type: TABLE; Schema: weld_manager; Owner: -
--

CREATE TABLE weld_manager.commission_archive (
    id character varying(21) NOT NULL,
    src_id character varying(36),
    commission_no character varying(50),
    archived_at timestamp without time zone,
    archive_reason character varying(255),
    payload jsonb,
    sort integer,
    is_deleted boolean,
    sys_create_datetime timestamp without time zone,
    sys_update_datetime timestamp without time zone,
    sys_creator_id character varying(21),
    sys_modifier_id character varying(21),
    sys_dept_id character varying(21)
);


--
-- Name: TABLE commission_archive; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON TABLE weld_manager.commission_archive IS '委托单归档：释放号段（真删）前的整行快照，保住历史';


--
-- Name: COLUMN commission_archive.id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.commission_archive.id IS '归档行主键';


--
-- Name: COLUMN commission_archive.src_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.commission_archive.src_id IS '原 inspection_commission.id（明细靠它关联）';


--
-- Name: COLUMN commission_archive.commission_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.commission_archive.commission_no IS '归档时的委托单号（号被释放后此值即历史值）';


--
-- Name: COLUMN commission_archive.archived_at; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.commission_archive.archived_at IS '归档时间';


--
-- Name: COLUMN commission_archive.archive_reason; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.commission_archive.archive_reason IS '归档原因';


--
-- Name: COLUMN commission_archive.payload; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.commission_archive.payload IS '原行整行快照（to_jsonb），源表加列自动跟上';


--
-- Name: COLUMN commission_archive.sort; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.commission_archive.sort IS '排序';


--
-- Name: COLUMN commission_archive.is_deleted; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.commission_archive.is_deleted IS '逻辑删除标记';


--
-- Name: COLUMN commission_archive.sys_create_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.commission_archive.sys_create_datetime IS '创建时间';


--
-- Name: COLUMN commission_archive.sys_update_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.commission_archive.sys_update_datetime IS '更新时间';


--
-- Name: COLUMN commission_archive.sys_creator_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.commission_archive.sys_creator_id IS '创建人';


--
-- Name: COLUMN commission_archive.sys_modifier_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.commission_archive.sys_modifier_id IS '修改人';


--
-- Name: COLUMN commission_archive.sys_dept_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.commission_archive.sys_dept_id IS '部门';


--
-- Name: commission_item_archive; Type: TABLE; Schema: weld_manager; Owner: -
--

CREATE TABLE weld_manager.commission_item_archive (
    id character varying(21) NOT NULL,
    src_id character varying(36),
    src_commission_id character varying(36),
    commission_no character varying(50),
    archived_at timestamp without time zone,
    payload jsonb,
    sort integer,
    is_deleted boolean,
    sys_create_datetime timestamp without time zone,
    sys_update_datetime timestamp without time zone,
    sys_creator_id character varying(21),
    sys_modifier_id character varying(21),
    sys_dept_id character varying(21)
);


--
-- Name: TABLE commission_item_archive; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON TABLE weld_manager.commission_item_archive IS '委托单明细归档：释放号段（真删）前的整行快照';


--
-- Name: COLUMN commission_item_archive.id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.commission_item_archive.id IS '归档行主键';


--
-- Name: COLUMN commission_item_archive.src_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.commission_item_archive.src_id IS '原 inspection_commission_item.id';


--
-- Name: COLUMN commission_item_archive.src_commission_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.commission_item_archive.src_commission_id IS '原 inspection_commission.id（与 commission_archive.src_id 对应）';


--
-- Name: COLUMN commission_item_archive.commission_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.commission_item_archive.commission_no IS '归档时的委托单号';


--
-- Name: COLUMN commission_item_archive.archived_at; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.commission_item_archive.archived_at IS '归档时间';


--
-- Name: COLUMN commission_item_archive.payload; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.commission_item_archive.payload IS '原行整行快照（to_jsonb）';


--
-- Name: COLUMN commission_item_archive.sort; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.commission_item_archive.sort IS '排序';


--
-- Name: COLUMN commission_item_archive.is_deleted; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.commission_item_archive.is_deleted IS '逻辑删除标记';


--
-- Name: COLUMN commission_item_archive.sys_create_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.commission_item_archive.sys_create_datetime IS '创建时间';


--
-- Name: COLUMN commission_item_archive.sys_update_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.commission_item_archive.sys_update_datetime IS '更新时间';


--
-- Name: COLUMN commission_item_archive.sys_creator_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.commission_item_archive.sys_creator_id IS '创建人';


--
-- Name: COLUMN commission_item_archive.sys_modifier_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.commission_item_archive.sys_modifier_id IS '修改人';


--
-- Name: COLUMN commission_item_archive.sys_dept_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.commission_item_archive.sys_dept_id IS '部门';


--
-- Name: commission_no_release; Type: TABLE; Schema: weld_manager; Owner: -
--

CREATE TABLE weld_manager.commission_no_release (
    business_type character varying(100) NOT NULL,
    prefix character varying(50) NOT NULL,
    seq integer NOT NULL,
    commission_no character varying(50),
    released_at timestamp without time zone,
    reason character varying(255),
    id character varying(21) NOT NULL,
    sort integer,
    is_deleted boolean,
    sys_create_datetime timestamp without time zone,
    sys_update_datetime timestamp without time zone,
    sys_creator_id character varying(21),
    sys_modifier_id character varying(21),
    sys_dept_id character varying(21)
);


--
-- Name: TABLE commission_no_release; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON TABLE weld_manager.commission_no_release IS '委托单号释放登记：委托单作废后释放的流水号，供生成时优先复用（§114）';


--
-- Name: COLUMN commission_no_release.business_type; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.commission_no_release.business_type IS '业务类型，与 code_sequence.business_type 一致';


--
-- Name: COLUMN commission_no_release.prefix; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.commission_no_release.prefix IS '号前缀（项目号-检测方式+区域段），与 code_sequence.prefix 一致';


--
-- Name: COLUMN commission_no_release.seq; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.commission_no_release.seq IS '释放掉的流水号数字部分';


--
-- Name: COLUMN commission_no_release.commission_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.commission_no_release.commission_no IS '释放前的完整委托单号（留痕用）';


--
-- Name: COLUMN commission_no_release.released_at; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.commission_no_release.released_at IS '释放时间';


--
-- Name: COLUMN commission_no_release.reason; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.commission_no_release.reason IS '释放原因，如：委托单作废后释放号段';


--
-- Name: COLUMN commission_no_release.id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.commission_no_release.id IS '主键';


--
-- Name: COLUMN commission_no_release.sort; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.commission_no_release.sort IS '排序';


--
-- Name: COLUMN commission_no_release.is_deleted; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.commission_no_release.is_deleted IS '逻辑删除标记';


--
-- Name: COLUMN commission_no_release.sys_create_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.commission_no_release.sys_create_datetime IS '创建时间';


--
-- Name: COLUMN commission_no_release.sys_update_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.commission_no_release.sys_update_datetime IS '更新时间';


--
-- Name: COLUMN commission_no_release.sys_creator_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.commission_no_release.sys_creator_id IS '创建人';


--
-- Name: COLUMN commission_no_release.sys_modifier_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.commission_no_release.sys_modifier_id IS '修改人';


--
-- Name: COLUMN commission_no_release.sys_dept_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.commission_no_release.sys_dept_id IS '部门';


--
-- Name: feature_switch; Type: TABLE; Schema: weld_manager; Owner: -
--

CREATE TABLE weld_manager.feature_switch (
    id character varying(36) NOT NULL,
    sys_create_datetime timestamp without time zone,
    sys_update_datetime timestamp without time zone,
    sys_creator_id character varying(36),
    sys_modifier_id character varying(36),
    sys_dept_id character varying(36),
    sort integer,
    switch_code character varying(50) NOT NULL,
    switch_name character varying(100) NOT NULL,
    category character varying(50),
    enabled boolean NOT NULL,
    remark character varying(255)
);


--
-- Name: TABLE feature_switch; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON TABLE weld_manager.feature_switch IS '全局功能开关表：一行一开关，后续其它全局开关也可在此登记(默认关闭)';


--
-- Name: COLUMN feature_switch.id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.feature_switch.id IS '主键ID';


--
-- Name: COLUMN feature_switch.sys_create_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.feature_switch.sys_create_datetime IS '创建时间';


--
-- Name: COLUMN feature_switch.sys_update_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.feature_switch.sys_update_datetime IS '更新时间';


--
-- Name: COLUMN feature_switch.sys_creator_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.feature_switch.sys_creator_id IS '创建人ID';


--
-- Name: COLUMN feature_switch.sys_modifier_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.feature_switch.sys_modifier_id IS '修改人ID';


--
-- Name: COLUMN feature_switch.sys_dept_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.feature_switch.sys_dept_id IS '部门ID';


--
-- Name: COLUMN feature_switch.sort; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.feature_switch.sort IS '排序';


--
-- Name: COLUMN feature_switch.switch_code; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.feature_switch.switch_code IS '开关编码(唯一, 如 internal_rework)';


--
-- Name: COLUMN feature_switch.switch_name; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.feature_switch.switch_name IS '开关名称';


--
-- Name: COLUMN feature_switch.category; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.feature_switch.category IS '分类/模块';


--
-- Name: COLUMN feature_switch.enabled; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.feature_switch.enabled IS '是否开启';


--
-- Name: COLUMN feature_switch.remark; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.feature_switch.remark IS '备注';


--
-- Name: inspection_commission; Type: TABLE; Schema: weld_manager; Owner: -
--

CREATE TABLE weld_manager.inspection_commission (
    id character varying(36) NOT NULL,
    sys_create_datetime timestamp without time zone,
    sys_update_datetime timestamp without time zone,
    sys_creator_id character varying(36),
    sys_modifier_id character varying(36),
    sys_dept_id character varying(36),
    sort integer,
    commission_no character varying(50) NOT NULL,
    commission_type character varying(10),
    rework_round integer,
    base_commission_no character varying(50),
    unit_no character varying(20),
    line_no character varying(100),
    inspection_ratio numeric(4,3),
    inspection_method character varying(10),
    welding_method character varying(20),
    inspection_batch character varying(20),
    commission_date date,
    status character varying(10) DEFAULT '草稿'::character varying,
    report_no character varying(50),
    remark character varying(255),
    project_code character varying(50),
    acceptance_level character varying
);


--
-- Name: TABLE inspection_commission; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON TABLE weld_manager.inspection_commission IS '检测委托单主表：一个委托单编号对应一张委托单(一条管线+一种检测方式+一种焊接方法+一个检验批)；检测委托表按编号去重即得本表。同一委托单内仅含相同焊接方法的焊口(分单约束)。返修委托为独立记录, commission_type/rework_round/base_commission_no 串联返修链';


--
-- Name: COLUMN inspection_commission.id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_commission.id IS '主键ID';


--
-- Name: COLUMN inspection_commission.sys_create_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_commission.sys_create_datetime IS '创建时间';


--
-- Name: COLUMN inspection_commission.sys_update_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_commission.sys_update_datetime IS '更新时间';


--
-- Name: COLUMN inspection_commission.sys_creator_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_commission.sys_creator_id IS '创建人ID';


--
-- Name: COLUMN inspection_commission.sys_modifier_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_commission.sys_modifier_id IS '修改人ID';


--
-- Name: COLUMN inspection_commission.sys_dept_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_commission.sys_dept_id IS '部门ID';


--
-- Name: COLUMN inspection_commission.sort; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_commission.sort IS '排序';


--
-- Name: COLUMN inspection_commission.commission_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_commission.commission_no IS '委托单编号';


--
-- Name: COLUMN inspection_commission.commission_type; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_commission.commission_type IS '委托单类型';


--
-- Name: COLUMN inspection_commission.rework_round; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_commission.rework_round IS '返修轮次';


--
-- Name: COLUMN inspection_commission.base_commission_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_commission.base_commission_no IS '根原单号';


--
-- Name: COLUMN inspection_commission.unit_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_commission.unit_no IS '单元号';


--
-- Name: COLUMN inspection_commission.line_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_commission.line_no IS '管线号';


--
-- Name: COLUMN inspection_commission.inspection_ratio; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_commission.inspection_ratio IS '检测比例';


--
-- Name: COLUMN inspection_commission.inspection_method; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_commission.inspection_method IS '检测方式';


--
-- Name: COLUMN inspection_commission.welding_method; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_commission.welding_method IS '焊接方法';


--
-- Name: COLUMN inspection_commission.inspection_batch; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_commission.inspection_batch IS '检验批';


--
-- Name: COLUMN inspection_commission.commission_date; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_commission.commission_date IS '委托日期';


--
-- Name: COLUMN inspection_commission.status; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_commission.status IS '状态';


--
-- Name: COLUMN inspection_commission.report_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_commission.report_no IS '报告编号';


--
-- Name: COLUMN inspection_commission.remark; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_commission.remark IS '备注';


--
-- Name: COLUMN inspection_commission.project_code; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_commission.project_code IS '项目码';


--
-- Name: COLUMN inspection_commission.acceptance_level; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_commission.acceptance_level IS '合格等级（按检测方式与检测比例自动派生：RT 比例≥20%→Ⅱ/否则Ⅲ；PA、TOFD→Ⅱ；MT、PT→Ⅰ；UT 比例≥20%→Ⅰ/否则Ⅱ）';


--
-- Name: inspection_commission_item; Type: TABLE; Schema: weld_manager; Owner: -
--

CREATE TABLE weld_manager.inspection_commission_item (
    id character varying(36) NOT NULL,
    sys_create_datetime timestamp without time zone,
    sys_update_datetime timestamp without time zone,
    sys_creator_id character varying(36),
    sys_modifier_id character varying(36),
    sys_dept_id character varying(36),
    sort integer,
    commission_no character varying(50) NOT NULL,
    weld_joint_no character varying(10),
    welder character varying(20),
    welding_size character varying(20),
    material character varying(20),
    welding_method character varying(20),
    result character varying(10),
    result_date date,
    film_count integer,
    first_fail_film_count integer,
    rework_mark character varying(100),
    mark character varying(10),
    remark character varying(255),
    weld_record_id character varying(36),
    unit_no character varying(20),
    line_no character varying(100),
    weld_no character varying(10),
    inspection_commission_id character varying(255) NOT NULL,
    weld_joint_id character varying
);


--
-- Name: TABLE inspection_commission_item; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON TABLE weld_manager.inspection_commission_item IS '委托单明细/检测焊口：每个被检焊口一行，含抽取信息(检测委托表)与结果回写(委托台账)；软关联 weld_record 与 pipe_material';


--
-- Name: COLUMN inspection_commission_item.id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_commission_item.id IS '主键ID';


--
-- Name: COLUMN inspection_commission_item.sys_create_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_commission_item.sys_create_datetime IS '创建时间';


--
-- Name: COLUMN inspection_commission_item.sys_update_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_commission_item.sys_update_datetime IS '更新时间';


--
-- Name: COLUMN inspection_commission_item.sys_creator_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_commission_item.sys_creator_id IS '创建人ID';


--
-- Name: COLUMN inspection_commission_item.sys_modifier_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_commission_item.sys_modifier_id IS '修改人ID';


--
-- Name: COLUMN inspection_commission_item.sys_dept_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_commission_item.sys_dept_id IS '部门ID';


--
-- Name: COLUMN inspection_commission_item.sort; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_commission_item.sort IS '排序';


--
-- Name: COLUMN inspection_commission_item.commission_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_commission_item.commission_no IS '委托单编号';


--
-- Name: COLUMN inspection_commission_item.weld_joint_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_commission_item.weld_joint_no IS '焊口编号';


--
-- Name: COLUMN inspection_commission_item.welder; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_commission_item.welder IS '焊工号';


--
-- Name: COLUMN inspection_commission_item.welding_size; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_commission_item.welding_size IS '规格';


--
-- Name: COLUMN inspection_commission_item.material; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_commission_item.material IS '材质';


--
-- Name: COLUMN inspection_commission_item.welding_method; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_commission_item.welding_method IS '焊接方法';


--
-- Name: COLUMN inspection_commission_item.result; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_commission_item.result IS '结果';


--
-- Name: COLUMN inspection_commission_item.result_date; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_commission_item.result_date IS '结果日期';


--
-- Name: COLUMN inspection_commission_item.film_count; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_commission_item.film_count IS '片数';


--
-- Name: COLUMN inspection_commission_item.first_fail_film_count; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_commission_item.first_fail_film_count IS '一次不合格片数';


--
-- Name: COLUMN inspection_commission_item.rework_mark; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_commission_item.rework_mark IS '返修标记';


--
-- Name: COLUMN inspection_commission_item.mark; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_commission_item.mark IS '标记';


--
-- Name: COLUMN inspection_commission_item.remark; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_commission_item.remark IS '备注';


--
-- Name: COLUMN inspection_commission_item.weld_record_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_commission_item.weld_record_id IS '焊接记录ID（外键 → weld_record.id）';


--
-- Name: COLUMN inspection_commission_item.unit_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_commission_item.unit_no IS '单元号';


--
-- Name: COLUMN inspection_commission_item.line_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_commission_item.line_no IS '管线号';


--
-- Name: COLUMN inspection_commission_item.weld_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_commission_item.weld_no IS '焊口号';


--
-- Name: COLUMN inspection_commission_item.inspection_commission_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_commission_item.inspection_commission_id IS '委托单ID';


--
-- Name: COLUMN inspection_commission_item.weld_joint_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_commission_item.weld_joint_id IS '焊口ID（对应 weld_manager.weld_joint.id）';


--
-- Name: inspection_internal_rework; Type: TABLE; Schema: weld_manager; Owner: -
--

CREATE TABLE weld_manager.inspection_internal_rework (
    id character varying(36) NOT NULL,
    sys_create_datetime timestamp without time zone,
    sys_update_datetime timestamp without time zone,
    sys_creator_id character varying(36),
    sys_modifier_id character varying(36),
    sys_dept_id character varying(36),
    sort integer,
    commission_no character varying(50),
    unit_no character varying(20),
    line_no character varying(100),
    weld_joint_no character varying(10),
    weld_no character varying(10),
    welder character varying(20),
    welding_size character varying(20),
    material character varying(20),
    welding_method character varying(20),
    result character varying(10),
    result_date date,
    film_count integer,
    first_fail_film_count integer,
    rework_mark character varying(100),
    mark character varying(10),
    remark character varying(255),
    rework_round integer DEFAULT 1,
    rework_reason character varying(255)
);


--
-- Name: TABLE inspection_internal_rework; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON TABLE weld_manager.inspection_internal_rework IS '内部返修记录(双轨制内部轨)：物理隔离，不对外，仅内部角色可见；列格式对齐委托明细便于合并';


--
-- Name: COLUMN inspection_internal_rework.id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_internal_rework.id IS '主键ID';


--
-- Name: COLUMN inspection_internal_rework.sys_create_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_internal_rework.sys_create_datetime IS '创建时间';


--
-- Name: COLUMN inspection_internal_rework.sys_update_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_internal_rework.sys_update_datetime IS '更新时间';


--
-- Name: COLUMN inspection_internal_rework.sys_creator_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_internal_rework.sys_creator_id IS '创建人ID';


--
-- Name: COLUMN inspection_internal_rework.sys_modifier_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_internal_rework.sys_modifier_id IS '修改人ID';


--
-- Name: COLUMN inspection_internal_rework.sys_dept_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_internal_rework.sys_dept_id IS '部门ID';


--
-- Name: COLUMN inspection_internal_rework.sort; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_internal_rework.sort IS '排序';


--
-- Name: COLUMN inspection_internal_rework.commission_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_internal_rework.commission_no IS '关联委托单编号';


--
-- Name: COLUMN inspection_internal_rework.unit_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_internal_rework.unit_no IS '单元号';


--
-- Name: COLUMN inspection_internal_rework.line_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_internal_rework.line_no IS '管线号';


--
-- Name: COLUMN inspection_internal_rework.weld_joint_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_internal_rework.weld_joint_no IS '焊口编号';


--
-- Name: COLUMN inspection_internal_rework.weld_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_internal_rework.weld_no IS '焊口号';


--
-- Name: COLUMN inspection_internal_rework.welder; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_internal_rework.welder IS '焊工号';


--
-- Name: COLUMN inspection_internal_rework.welding_size; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_internal_rework.welding_size IS '规格';


--
-- Name: COLUMN inspection_internal_rework.material; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_internal_rework.material IS '材质';


--
-- Name: COLUMN inspection_internal_rework.welding_method; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_internal_rework.welding_method IS '焊接方法';


--
-- Name: COLUMN inspection_internal_rework.result; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_internal_rework.result IS '结果';


--
-- Name: COLUMN inspection_internal_rework.result_date; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_internal_rework.result_date IS '结果日期';


--
-- Name: COLUMN inspection_internal_rework.film_count; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_internal_rework.film_count IS '片数';


--
-- Name: COLUMN inspection_internal_rework.first_fail_film_count; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_internal_rework.first_fail_film_count IS '不合格片数';


--
-- Name: COLUMN inspection_internal_rework.rework_mark; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_internal_rework.rework_mark IS '返修标记';


--
-- Name: COLUMN inspection_internal_rework.mark; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_internal_rework.mark IS '标记';


--
-- Name: COLUMN inspection_internal_rework.remark; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_internal_rework.remark IS '备注';


--
-- Name: COLUMN inspection_internal_rework.rework_round; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_internal_rework.rework_round IS '内部返修轮次';


--
-- Name: COLUMN inspection_internal_rework.rework_reason; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_internal_rework.rework_reason IS '返修原因';


--
-- Name: inspection_report; Type: TABLE; Schema: weld_manager; Owner: -
--

CREATE TABLE weld_manager.inspection_report (
    id character varying(36) NOT NULL,
    sys_create_datetime timestamp without time zone,
    sys_update_datetime timestamp without time zone,
    sys_creator_id character varying(36),
    sys_modifier_id character varying(36),
    sys_dept_id character varying(36),
    sort integer,
    report_no character varying(50) NOT NULL,
    commission_no character varying(50),
    report_date date,
    conclusion character varying(20),
    file_ids character varying(255),
    remark character varying(255)
);


--
-- Name: TABLE inspection_report; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON TABLE weld_manager.inspection_report IS '检测报告登记：检测公司返回的检测报告，含编号/日期/结论/附件；一个项目通常仅一家检测公司, 故不再单列检测公司字段';


--
-- Name: COLUMN inspection_report.id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_report.id IS '主键ID';


--
-- Name: COLUMN inspection_report.sys_create_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_report.sys_create_datetime IS '创建时间';


--
-- Name: COLUMN inspection_report.sys_update_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_report.sys_update_datetime IS '更新时间';


--
-- Name: COLUMN inspection_report.sys_creator_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_report.sys_creator_id IS '创建人ID';


--
-- Name: COLUMN inspection_report.sys_modifier_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_report.sys_modifier_id IS '修改人ID';


--
-- Name: COLUMN inspection_report.sys_dept_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_report.sys_dept_id IS '部门ID';


--
-- Name: COLUMN inspection_report.sort; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_report.sort IS '排序';


--
-- Name: COLUMN inspection_report.report_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_report.report_no IS '报告编号';


--
-- Name: COLUMN inspection_report.commission_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_report.commission_no IS '委托单编号';


--
-- Name: COLUMN inspection_report.report_date; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_report.report_date IS '报告日期';


--
-- Name: COLUMN inspection_report.conclusion; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_report.conclusion IS '结论';


--
-- Name: COLUMN inspection_report.file_ids; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_report.file_ids IS '附件';


--
-- Name: COLUMN inspection_report.remark; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_report.remark IS '备注';


--
-- Name: inspection_sample_batch; Type: TABLE; Schema: weld_manager; Owner: -
--

CREATE TABLE weld_manager.inspection_sample_batch (
    id character varying(36) NOT NULL,
    sys_create_datetime timestamp without time zone,
    sys_update_datetime timestamp without time zone,
    sys_creator_id character varying(36),
    sys_modifier_id character varying(36),
    sys_dept_id character varying(36),
    sort integer DEFAULT 0,
    remark character varying(255),
    sample_date date,
    inspection_ratio numeric(5,2),
    line_no character varying(100) NOT NULL,
    unit_no character varying(20) NOT NULL,
    batch_no character varying(20) NOT NULL,
    status character varying(10),
    welding_type character varying(5),
    inspection_method character varying(10)
);


--
-- Name: TABLE inspection_sample_batch; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON TABLE weld_manager.inspection_sample_batch IS '抽检批次表';


--
-- Name: COLUMN inspection_sample_batch.id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_sample_batch.id IS '主键ID';


--
-- Name: COLUMN inspection_sample_batch.sys_create_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_sample_batch.sys_create_datetime IS '创建时间';


--
-- Name: COLUMN inspection_sample_batch.sys_update_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_sample_batch.sys_update_datetime IS '更新时间';


--
-- Name: COLUMN inspection_sample_batch.sys_creator_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_sample_batch.sys_creator_id IS '创建人ID';


--
-- Name: COLUMN inspection_sample_batch.sys_modifier_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_sample_batch.sys_modifier_id IS '修改人ID';


--
-- Name: COLUMN inspection_sample_batch.sys_dept_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_sample_batch.sys_dept_id IS '部门ID';


--
-- Name: COLUMN inspection_sample_batch.sort; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_sample_batch.sort IS '排序';


--
-- Name: COLUMN inspection_sample_batch.remark; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_sample_batch.remark IS '备注';


--
-- Name: COLUMN inspection_sample_batch.sample_date; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_sample_batch.sample_date IS '抽口日期';


--
-- Name: COLUMN inspection_sample_batch.inspection_ratio; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_sample_batch.inspection_ratio IS '检测比例';


--
-- Name: COLUMN inspection_sample_batch.line_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_sample_batch.line_no IS '管线号';


--
-- Name: COLUMN inspection_sample_batch.unit_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_sample_batch.unit_no IS '单元号';


--
-- Name: COLUMN inspection_sample_batch.batch_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_sample_batch.batch_no IS '批次号';


--
-- Name: COLUMN inspection_sample_batch.status; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_sample_batch.status IS '委托生成状态';


--
-- Name: COLUMN inspection_sample_batch.welding_type; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_sample_batch.welding_type IS '焊接方式';


--
-- Name: COLUMN inspection_sample_batch.inspection_method; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_sample_batch.inspection_method IS '检测方式';


--
-- Name: inspection_sample_item; Type: TABLE; Schema: weld_manager; Owner: -
--

CREATE TABLE weld_manager.inspection_sample_item (
    id character varying(36) NOT NULL,
    sys_create_datetime timestamp without time zone,
    sys_update_datetime timestamp without time zone,
    sys_creator_id character varying(36),
    sys_modifier_id character varying(36),
    sys_dept_id character varying(36),
    sort integer DEFAULT 0,
    remark character varying(255),
    record_id character varying(36) NOT NULL,
    batch_no character varying(20) NOT NULL,
    unit_no character varying(20) NOT NULL,
    line_no character varying(100) NOT NULL,
    weld_joint_no character varying(10) NOT NULL,
    process character varying(20) NOT NULL,
    weld_no character varying(10) NOT NULL,
    weld_joint_id character varying(36) NOT NULL,
    welding_type character varying(5),
    inspection_method character varying(10),
    welding_method character varying(50)
);


--
-- Name: TABLE inspection_sample_item; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON TABLE weld_manager.inspection_sample_item IS '抽口明细表';


--
-- Name: COLUMN inspection_sample_item.id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_sample_item.id IS '主键ID';


--
-- Name: COLUMN inspection_sample_item.sys_create_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_sample_item.sys_create_datetime IS '创建时间';


--
-- Name: COLUMN inspection_sample_item.sys_update_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_sample_item.sys_update_datetime IS '更新时间';


--
-- Name: COLUMN inspection_sample_item.sys_creator_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_sample_item.sys_creator_id IS '创建人ID';


--
-- Name: COLUMN inspection_sample_item.sys_modifier_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_sample_item.sys_modifier_id IS '修改人ID';


--
-- Name: COLUMN inspection_sample_item.sys_dept_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_sample_item.sys_dept_id IS '部门ID';


--
-- Name: COLUMN inspection_sample_item.sort; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_sample_item.sort IS '排序';


--
-- Name: COLUMN inspection_sample_item.remark; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_sample_item.remark IS '备注';


--
-- Name: COLUMN inspection_sample_item.record_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_sample_item.record_id IS '主记录ID（外键→抽检批次表）';


--
-- Name: COLUMN inspection_sample_item.batch_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_sample_item.batch_no IS '批次号';


--
-- Name: COLUMN inspection_sample_item.unit_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_sample_item.unit_no IS '单元号';


--
-- Name: COLUMN inspection_sample_item.line_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_sample_item.line_no IS '管线号';


--
-- Name: COLUMN inspection_sample_item.weld_joint_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_sample_item.weld_joint_no IS '焊口编号';


--
-- Name: COLUMN inspection_sample_item.process; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_sample_item.process IS '工序';


--
-- Name: COLUMN inspection_sample_item.weld_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_sample_item.weld_no IS '焊口号';


--
-- Name: COLUMN inspection_sample_item.weld_joint_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_sample_item.weld_joint_id IS '焊口ID（外键→weld_joint.id）';


--
-- Name: COLUMN inspection_sample_item.welding_type; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_sample_item.welding_type IS '焊接方式';


--
-- Name: COLUMN inspection_sample_item.inspection_method; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_sample_item.inspection_method IS '检测方式';


--
-- Name: COLUMN inspection_sample_item.welding_method; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.inspection_sample_item.welding_method IS '焊接方法（GTAW / SMAW / GTAW+SMAW 等）：生成委托按该列拆单（见 core_system_config.commission_group_fields=welding_method）；抽口保存时由所选焊口自动带出';


--
-- Name: material_category; Type: TABLE; Schema: weld_manager; Owner: -
--

CREATE TABLE weld_manager.material_category (
    id character varying(36) NOT NULL,
    sys_create_datetime timestamp without time zone,
    sys_update_datetime timestamp without time zone,
    sys_creator_id character varying(36),
    sys_modifier_id character varying(36),
    sys_dept_id character varying(36),
    sort integer,
    material_category character varying(10) NOT NULL,
    material_short_code character varying(5) NOT NULL,
    material_sample character varying(255)
);


--
-- Name: TABLE material_category; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON TABLE weld_manager.material_category IS '材质代号表';


--
-- Name: COLUMN material_category.id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.material_category.id IS '主键ID';


--
-- Name: COLUMN material_category.sys_create_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.material_category.sys_create_datetime IS '创建时间';


--
-- Name: COLUMN material_category.sys_update_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.material_category.sys_update_datetime IS '更新时间';


--
-- Name: COLUMN material_category.sys_creator_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.material_category.sys_creator_id IS '创建人ID';


--
-- Name: COLUMN material_category.sys_modifier_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.material_category.sys_modifier_id IS '修改人ID';


--
-- Name: COLUMN material_category.sys_dept_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.material_category.sys_dept_id IS '部门ID';


--
-- Name: COLUMN material_category.sort; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.material_category.sort IS '排序';


--
-- Name: COLUMN material_category.material_category; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.material_category.material_category IS '材质代号';


--
-- Name: COLUMN material_category.material_short_code; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.material_category.material_short_code IS '代号简写';


--
-- Name: COLUMN material_category.material_sample; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.material_category.material_sample IS '材质示例';


--
-- Name: material_group; Type: TABLE; Schema: weld_manager; Owner: -
--

CREATE TABLE weld_manager.material_group (
    id character varying(36) NOT NULL,
    sys_create_datetime timestamp without time zone,
    sys_update_datetime timestamp without time zone,
    sys_creator_id character varying(36),
    sys_modifier_id character varying(36),
    sys_dept_id character varying(36),
    sort integer,
    group_code character varying(20),
    group_name character varying(50),
    is_valid boolean,
    remark character varying(255)
);


--
-- Name: TABLE material_group; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON TABLE weld_manager.material_group IS '材质体系表';


--
-- Name: COLUMN material_group.id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.material_group.id IS '主键ID';


--
-- Name: COLUMN material_group.sys_create_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.material_group.sys_create_datetime IS '创建时间';


--
-- Name: COLUMN material_group.sys_update_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.material_group.sys_update_datetime IS '更新时间';


--
-- Name: COLUMN material_group.sys_creator_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.material_group.sys_creator_id IS '创建人ID';


--
-- Name: COLUMN material_group.sys_modifier_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.material_group.sys_modifier_id IS '修改人ID';


--
-- Name: COLUMN material_group.sys_dept_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.material_group.sys_dept_id IS '部门ID';


--
-- Name: COLUMN material_group.sort; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.material_group.sort IS '排序';


--
-- Name: COLUMN material_group.group_code; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.material_group.group_code IS '材质代码';


--
-- Name: COLUMN material_group.group_name; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.material_group.group_name IS '材质名称';


--
-- Name: COLUMN material_group.is_valid; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.material_group.is_valid IS '是否启用';


--
-- Name: COLUMN material_group.remark; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.material_group.remark IS '说明';


--
-- Name: painting_code; Type: TABLE; Schema: weld_manager; Owner: -
--

CREATE TABLE weld_manager.painting_code (
    id character varying(36) NOT NULL,
    sys_create_datetime timestamp without time zone,
    sys_update_datetime timestamp without time zone,
    sys_creator_id character varying(36),
    sys_modifier_id character varying(36),
    sys_dept_id character varying(36),
    sort integer,
    painting_code character varying(5) NOT NULL,
    primer character varying(50),
    primer_thickness character varying(20),
    topcoat character varying(50),
    topcoat_thickness character varying(20),
    system character varying(255),
    min_total_dry_film_thickness integer,
    intermediate_paint character varying(20),
    intermediate_dry_film_thickness character varying(50),
    surface_treatment character varying(20)
);


--
-- Name: COLUMN painting_code.id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.painting_code.id IS '主键ID';


--
-- Name: COLUMN painting_code.sys_create_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.painting_code.sys_create_datetime IS '创建时间';


--
-- Name: COLUMN painting_code.sys_update_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.painting_code.sys_update_datetime IS '更新时间';


--
-- Name: COLUMN painting_code.sys_creator_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.painting_code.sys_creator_id IS '创建人ID';


--
-- Name: COLUMN painting_code.sys_modifier_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.painting_code.sys_modifier_id IS '修改人ID';


--
-- Name: COLUMN painting_code.sys_dept_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.painting_code.sys_dept_id IS '部门ID';


--
-- Name: COLUMN painting_code.sort; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.painting_code.sort IS '排序';


--
-- Name: COLUMN painting_code.painting_code; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.painting_code.painting_code IS '涂漆代码';


--
-- Name: COLUMN painting_code.primer; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.painting_code.primer IS '底漆';


--
-- Name: COLUMN painting_code.primer_thickness; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.painting_code.primer_thickness IS '底漆厚度';


--
-- Name: COLUMN painting_code.topcoat; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.painting_code.topcoat IS '面漆';


--
-- Name: COLUMN painting_code.topcoat_thickness; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.painting_code.topcoat_thickness IS '面漆厚度';


--
-- Name: COLUMN painting_code.system; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.painting_code.system IS '系统';


--
-- Name: COLUMN painting_code.min_total_dry_film_thickness; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.painting_code.min_total_dry_film_thickness IS '最小总干膜厚μm';


--
-- Name: COLUMN painting_code.intermediate_paint; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.painting_code.intermediate_paint IS '中间漆';


--
-- Name: COLUMN painting_code.intermediate_dry_film_thickness; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.painting_code.intermediate_dry_film_thickness IS '中间漆干膜厚度μm';


--
-- Name: COLUMN painting_code.surface_treatment; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.painting_code.surface_treatment IS '表面处理';


--
-- Name: person_entry; Type: TABLE; Schema: weld_manager; Owner: -
--

CREATE TABLE weld_manager.person_entry (
    id character varying(36) NOT NULL,
    sys_create_datetime timestamp without time zone,
    sys_update_datetime timestamp without time zone,
    sys_creator_id character varying(36),
    sys_modifier_id character varying(36),
    sys_dept_id character varying(36),
    sort integer DEFAULT 0 NOT NULL,
    person_id character varying(36) NOT NULL,
    entry_date date,
    leave_date date,
    entry_card_no character varying(40),
    team_name character varying(50),
    agreement_no character varying(40),
    training_date date,
    waiting_days smallint,
    fee_paid_date date,
    person_status character varying(20),
    remark character varying(255)
);


--
-- Name: TABLE person_entry; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON TABLE weld_manager.person_entry IS '人员进场记录';


--
-- Name: COLUMN person_entry.id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_entry.id IS '主键ID';


--
-- Name: COLUMN person_entry.sys_create_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_entry.sys_create_datetime IS '创建时间';


--
-- Name: COLUMN person_entry.sys_update_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_entry.sys_update_datetime IS '更新时间';


--
-- Name: COLUMN person_entry.sys_creator_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_entry.sys_creator_id IS '创建人ID';


--
-- Name: COLUMN person_entry.sys_modifier_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_entry.sys_modifier_id IS '修改人ID';


--
-- Name: COLUMN person_entry.sys_dept_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_entry.sys_dept_id IS '部门ID';


--
-- Name: COLUMN person_entry.sort; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_entry.sort IS '排序';


--
-- Name: COLUMN person_entry.person_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_entry.person_id IS '人员ID（关联 person_info.id）';


--
-- Name: COLUMN person_entry.entry_date; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_entry.entry_date IS '入场时间';


--
-- Name: COLUMN person_entry.leave_date; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_entry.leave_date IS '离场时间';


--
-- Name: COLUMN person_entry.entry_card_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_entry.entry_card_no IS '入场证编号';


--
-- Name: COLUMN person_entry.team_name; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_entry.team_name IS '班组';


--
-- Name: COLUMN person_entry.agreement_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_entry.agreement_no IS '用工协议编号';


--
-- Name: COLUMN person_entry.training_date; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_entry.training_date IS '培训时间';


--
-- Name: COLUMN person_entry.waiting_days; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_entry.waiting_days IS '等待时间（天）';


--
-- Name: COLUMN person_entry.fee_paid_date; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_entry.fee_paid_date IS '办证费用缴纳日期';


--
-- Name: COLUMN person_entry.person_status; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_entry.person_status IS '人员状态';


--
-- Name: COLUMN person_entry.remark; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_entry.remark IS '备注';


--
-- Name: person_info; Type: TABLE; Schema: weld_manager; Owner: -
--

CREATE TABLE weld_manager.person_info (
    id character varying(36) NOT NULL,
    sys_create_datetime timestamp without time zone,
    sys_update_datetime timestamp without time zone,
    sys_creator_id character varying(36),
    sys_modifier_id character varying(36),
    sys_dept_id character varying(36),
    sort integer DEFAULT 0 NOT NULL,
    name character varying(50) NOT NULL,
    id_card character varying(20) NOT NULL,
    gender character varying(4),
    nation character varying(20),
    birth_date date,
    age smallint,
    address character varying(200),
    id_card_authority character varying(120),
    id_card_valid_from date,
    id_card_valid_to date,
    id_card_valid_forever boolean DEFAULT false NOT NULL,
    phone character varying(20),
    emergency_name character varying(50),
    emergency_phone character varying(20),
    emergency_relation character varying(20),
    bank_card_no character varying(25),
    bank_name character varying(100),
    bank_payment_no character varying(30),
    education character varying(20),
    referrer character varying(50),
    is_other_company character varying(4),
    card_authority character varying(120),
    card_issue_date date,
    card_valid_until date,
    green_authority character varying(120),
    green_issue_date date,
    green_valid_until date,
    remark character varying(255),
    work_type character varying(30),
    daily_wage numeric(10,2),
    is_valid boolean
);


--
-- Name: TABLE person_info; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON TABLE weld_manager.person_info IS '人员信息主表';


--
-- Name: COLUMN person_info.id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_info.id IS '主键ID';


--
-- Name: COLUMN person_info.sys_create_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_info.sys_create_datetime IS '创建时间';


--
-- Name: COLUMN person_info.sys_update_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_info.sys_update_datetime IS '更新时间';


--
-- Name: COLUMN person_info.sys_creator_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_info.sys_creator_id IS '创建人ID';


--
-- Name: COLUMN person_info.sys_modifier_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_info.sys_modifier_id IS '修改人ID';


--
-- Name: COLUMN person_info.sys_dept_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_info.sys_dept_id IS '部门ID';


--
-- Name: COLUMN person_info.sort; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_info.sort IS '排序';


--
-- Name: COLUMN person_info.name; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_info.name IS '姓名';


--
-- Name: COLUMN person_info.id_card; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_info.id_card IS '身份证号';


--
-- Name: COLUMN person_info.gender; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_info.gender IS '性别';


--
-- Name: COLUMN person_info.nation; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_info.nation IS '民族';


--
-- Name: COLUMN person_info.birth_date; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_info.birth_date IS '出生日期';


--
-- Name: COLUMN person_info.age; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_info.age IS '年龄';


--
-- Name: COLUMN person_info.address; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_info.address IS '住址';


--
-- Name: COLUMN person_info.id_card_authority; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_info.id_card_authority IS '签发机关';


--
-- Name: COLUMN person_info.id_card_valid_from; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_info.id_card_valid_from IS '身份证有效期起';


--
-- Name: COLUMN person_info.id_card_valid_to; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_info.id_card_valid_to IS '身份证有效期止';


--
-- Name: COLUMN person_info.id_card_valid_forever; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_info.id_card_valid_forever IS '身份证长期有效';


--
-- Name: COLUMN person_info.phone; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_info.phone IS '电话';


--
-- Name: COLUMN person_info.emergency_name; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_info.emergency_name IS '紧急联系人姓名';


--
-- Name: COLUMN person_info.emergency_phone; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_info.emergency_phone IS '紧急联系人电话';


--
-- Name: COLUMN person_info.emergency_relation; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_info.emergency_relation IS '紧急联系人关系';


--
-- Name: COLUMN person_info.bank_card_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_info.bank_card_no IS '银行卡号';


--
-- Name: COLUMN person_info.bank_name; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_info.bank_name IS '开户银行';


--
-- Name: COLUMN person_info.bank_payment_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_info.bank_payment_no IS '支付系统行号';


--
-- Name: COLUMN person_info.education; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_info.education IS '学历';


--
-- Name: COLUMN person_info.referrer; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_info.referrer IS '介绍人';


--
-- Name: COLUMN person_info.is_other_company; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_info.is_other_company IS '是否它行';


--
-- Name: COLUMN person_info.card_authority; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_info.card_authority IS '磁卡发证机构';


--
-- Name: COLUMN person_info.card_issue_date; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_info.card_issue_date IS '磁卡发证日期';


--
-- Name: COLUMN person_info.card_valid_until; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_info.card_valid_until IS '磁卡有效至';


--
-- Name: COLUMN person_info.green_authority; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_info.green_authority IS '绿本发证机构';


--
-- Name: COLUMN person_info.green_issue_date; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_info.green_issue_date IS '绿本发证日期';


--
-- Name: COLUMN person_info.green_valid_until; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_info.green_valid_until IS '绿本有效至';


--
-- Name: COLUMN person_info.remark; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_info.remark IS '备注';


--
-- Name: COLUMN person_info.work_type; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_info.work_type IS '工种';


--
-- Name: COLUMN person_info.daily_wage; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_info.daily_wage IS '日工资';


--
-- Name: COLUMN person_info.is_valid; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.person_info.is_valid IS '是否启用';


--
-- Name: pipe; Type: TABLE; Schema: weld_manager; Owner: -
--

CREATE TABLE weld_manager.pipe (
    id character varying(36) NOT NULL,
    sys_create_datetime timestamp without time zone,
    sys_update_datetime timestamp without time zone,
    sys_creator_id character varying(36),
    sys_modifier_id character varying(36),
    sys_dept_id character varying(36),
    sort integer,
    unit_no character varying(20),
    pipe_segment_no character varying(50),
    dn character varying(20),
    pipe_grade character varying(20),
    pid_drawing_no character varying(50),
    medium_name character varying(50),
    pipe_segment_start character varying(100),
    pipe_segment_end character varying(100),
    medium_state character varying(10),
    operating_temperature character varying(20),
    design_temperature character varying(20),
    operating_pressure character varying(20),
    design_pressure character varying(20),
    test_pressure character varying(20),
    test_medium character varying(20),
    purge_medium character varying(20),
    post_weld_heat_treatment character varying(10),
    insulation_type character varying(10),
    insulation_material character varying(50),
    insulation_thickness character varying(20),
    tracing_maintain_temp character varying(20),
    tracing_pipe_count character varying(20),
    tracing_pipe_size character varying(20),
    painting_code_id character varying(36),
    pipe_rating_id character varying(36),
    pressure_pipe_level character varying(20),
    inspection_ratio character varying(20),
    remark character varying(255),
    revision character varying(20),
    pipe_no character varying(50)
);


--
-- Name: COLUMN pipe.id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe.id IS '主键ID';


--
-- Name: COLUMN pipe.sys_create_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe.sys_create_datetime IS '创建时间';


--
-- Name: COLUMN pipe.sys_update_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe.sys_update_datetime IS '更新时间';


--
-- Name: COLUMN pipe.sys_creator_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe.sys_creator_id IS '创建人ID';


--
-- Name: COLUMN pipe.sys_modifier_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe.sys_modifier_id IS '修改人ID';


--
-- Name: COLUMN pipe.sys_dept_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe.sys_dept_id IS '部门ID';


--
-- Name: COLUMN pipe.sort; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe.sort IS '排序';


--
-- Name: COLUMN pipe.unit_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe.unit_no IS '单元号';


--
-- Name: COLUMN pipe.pipe_segment_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe.pipe_segment_no IS '管段号';


--
-- Name: COLUMN pipe.dn; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe.dn IS '公称直径 DN';


--
-- Name: COLUMN pipe.pipe_grade; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe.pipe_grade IS '管道等级';


--
-- Name: COLUMN pipe.pid_drawing_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe.pid_drawing_no IS 'PID 图号';


--
-- Name: COLUMN pipe.medium_name; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe.medium_name IS '介质名称';


--
-- Name: COLUMN pipe.pipe_segment_start; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe.pipe_segment_start IS '管段起点';


--
-- Name: COLUMN pipe.pipe_segment_end; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe.pipe_segment_end IS '管段止点';


--
-- Name: COLUMN pipe.medium_state; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe.medium_state IS '介质状态';


--
-- Name: COLUMN pipe.operating_temperature; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe.operating_temperature IS '操作温度(℃)';


--
-- Name: COLUMN pipe.design_temperature; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe.design_temperature IS '设计温度(℃)';


--
-- Name: COLUMN pipe.operating_pressure; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe.operating_pressure IS '操作压力(MPaG)';


--
-- Name: COLUMN pipe.design_pressure; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe.design_pressure IS '设计压力(MPaG)';


--
-- Name: COLUMN pipe.test_pressure; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe.test_pressure IS '试验压力';


--
-- Name: COLUMN pipe.test_medium; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe.test_medium IS '试验介质';


--
-- Name: COLUMN pipe.purge_medium; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe.purge_medium IS '吹扫介质';


--
-- Name: COLUMN pipe.post_weld_heat_treatment; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe.post_weld_heat_treatment IS '焊后热处理';


--
-- Name: COLUMN pipe.insulation_type; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe.insulation_type IS '隔热类型';


--
-- Name: COLUMN pipe.insulation_material; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe.insulation_material IS '隔热材料';


--
-- Name: COLUMN pipe.insulation_thickness; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe.insulation_thickness IS '隔热厚度';


--
-- Name: COLUMN pipe.tracing_maintain_temp; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe.tracing_maintain_temp IS '伴热管维持温度';


--
-- Name: COLUMN pipe.tracing_pipe_count; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe.tracing_pipe_count IS '伴热管根数';


--
-- Name: COLUMN pipe.tracing_pipe_size; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe.tracing_pipe_size IS '伴热管大小';


--
-- Name: COLUMN pipe.painting_code_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe.painting_code_id IS '涂漆';


--
-- Name: COLUMN pipe.pipe_rating_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe.pipe_rating_id IS '石化管道级别';


--
-- Name: COLUMN pipe.pressure_pipe_level; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe.pressure_pipe_level IS '压力管道级别';


--
-- Name: COLUMN pipe.inspection_ratio; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe.inspection_ratio IS '检测比例';


--
-- Name: COLUMN pipe.remark; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe.remark IS '备注 Rem.';


--
-- Name: COLUMN pipe.revision; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe.revision IS '版次 Rev.';


--
-- Name: COLUMN pipe.pipe_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe.pipe_no IS '管道编号';


--
-- Name: pipe_class; Type: TABLE; Schema: weld_manager; Owner: -
--

CREATE TABLE weld_manager.pipe_class (
    class_code character varying(20) NOT NULL,
    applicable_medium text,
    flange_rating_seal_face character varying(50),
    basic_material character varying(100),
    valve_trim character varying(50),
    corrosion_allowance numeric(5,2),
    temperature_range character varying(50),
    flange_standard_material character varying(100),
    branch_table character varying(50),
    heat_treatment character varying(50),
    remark text,
    id character varying(36) NOT NULL,
    sys_create_datetime timestamp without time zone,
    sys_update_datetime timestamp without time zone,
    sys_creator_id character varying(36),
    sys_modifier_id character varying(36),
    sys_dept_id character varying(36),
    is_deleted boolean DEFAULT false NOT NULL,
    sort integer DEFAULT 0 NOT NULL
);


--
-- Name: COLUMN pipe_class.class_code; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_class.class_code IS '等级号';


--
-- Name: COLUMN pipe_class.applicable_medium; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_class.applicable_medium IS '适用介质';


--
-- Name: COLUMN pipe_class.flange_rating_seal_face; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_class.flange_rating_seal_face IS '法兰等级&密封面';


--
-- Name: COLUMN pipe_class.basic_material; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_class.basic_material IS '基本材料';


--
-- Name: COLUMN pipe_class.valve_trim; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_class.valve_trim IS '阀门内件';


--
-- Name: COLUMN pipe_class.corrosion_allowance; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_class.corrosion_allowance IS '腐蚀裕量';


--
-- Name: COLUMN pipe_class.temperature_range; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_class.temperature_range IS '温度范围℃';


--
-- Name: COLUMN pipe_class.flange_standard_material; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_class.flange_standard_material IS '法兰标准&材质';


--
-- Name: COLUMN pipe_class.branch_table; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_class.branch_table IS '支管表';


--
-- Name: COLUMN pipe_class.heat_treatment; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_class.heat_treatment IS '热处理';


--
-- Name: COLUMN pipe_class.remark; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_class.remark IS '备注';


--
-- Name: COLUMN pipe_class.id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_class.id IS '主键ID';


--
-- Name: COLUMN pipe_class.sys_create_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_class.sys_create_datetime IS '创建时间';


--
-- Name: COLUMN pipe_class.sys_update_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_class.sys_update_datetime IS '更新时间';


--
-- Name: COLUMN pipe_class.sys_creator_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_class.sys_creator_id IS '创建人ID';


--
-- Name: COLUMN pipe_class.sys_modifier_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_class.sys_modifier_id IS '修改人ID';


--
-- Name: COLUMN pipe_class.sys_dept_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_class.sys_dept_id IS '部门ID';


--
-- Name: COLUMN pipe_class.is_deleted; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_class.is_deleted IS '是否删除';


--
-- Name: COLUMN pipe_class.sort; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_class.sort IS '排序';


--
-- Name: pipe_info; Type: TABLE; Schema: weld_manager; Owner: -
--

CREATE TABLE weld_manager.pipe_info (
    id character varying(36) NOT NULL,
    sys_create_datetime timestamp without time zone,
    sys_update_datetime timestamp without time zone,
    sys_creator_id character varying(36),
    sys_modifier_id character varying(36),
    sys_dept_id character varying(36),
    sort integer,
    line_no character varying(100),
    pipe_segment_no character varying(50),
    petro_grade character varying(20),
    pressure_pipe_grade character varying(20),
    pipe_grade character varying(20),
    inspection_ratio numeric(5,2),
    unit_no character varying(20) NOT NULL,
    current_revision character varying(5)
);


--
-- Name: TABLE pipe_info; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON TABLE weld_manager.pipe_info IS '管线信息表';


--
-- Name: COLUMN pipe_info.id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_info.id IS '主键UUID';


--
-- Name: COLUMN pipe_info.sys_create_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_info.sys_create_datetime IS '创建时间';


--
-- Name: COLUMN pipe_info.sys_update_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_info.sys_update_datetime IS '更新时间';


--
-- Name: COLUMN pipe_info.sys_creator_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_info.sys_creator_id IS '创建人ID';


--
-- Name: COLUMN pipe_info.sys_modifier_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_info.sys_modifier_id IS '修改人ID';


--
-- Name: COLUMN pipe_info.sys_dept_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_info.sys_dept_id IS '部门ID';


--
-- Name: COLUMN pipe_info.sort; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_info.sort IS '排序';


--
-- Name: COLUMN pipe_info.line_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_info.line_no IS '管线号';


--
-- Name: COLUMN pipe_info.pipe_segment_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_info.pipe_segment_no IS '管段号';


--
-- Name: COLUMN pipe_info.petro_grade; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_info.petro_grade IS '石化管道等级';


--
-- Name: COLUMN pipe_info.pressure_pipe_grade; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_info.pressure_pipe_grade IS '压力管道等级';


--
-- Name: COLUMN pipe_info.pipe_grade; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_info.pipe_grade IS '管道等级';


--
-- Name: COLUMN pipe_info.inspection_ratio; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_info.inspection_ratio IS '检测比例';


--
-- Name: COLUMN pipe_info.unit_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_info.unit_no IS '单元号';


--
-- Name: COLUMN pipe_info.current_revision; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_info.current_revision IS '当前版次';


--
-- Name: pipe_material; Type: TABLE; Schema: weld_manager; Owner: -
--

CREATE TABLE weld_manager.pipe_material (
    id character varying(36) NOT NULL,
    sys_create_datetime timestamp without time zone,
    sys_update_datetime timestamp without time zone,
    sys_creator_id character varying(36),
    sys_modifier_id character varying(36),
    sys_dept_id character varying(36),
    sort integer,
    material character varying(20),
    material_group_id character varying(36),
    material_category_id character varying(36),
    material_specification character varying(20),
    is_valid boolean,
    wire_rod character varying(20),
    welding_wire character varying(20),
    welding_rod character varying(36)
);


--
-- Name: TABLE pipe_material; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON TABLE weld_manager.pipe_material IS '管道材质表';


--
-- Name: COLUMN pipe_material.id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_material.id IS '主键ID';


--
-- Name: COLUMN pipe_material.sys_create_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_material.sys_create_datetime IS '创建时间';


--
-- Name: COLUMN pipe_material.sys_update_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_material.sys_update_datetime IS '更新时间';


--
-- Name: COLUMN pipe_material.sys_creator_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_material.sys_creator_id IS '创建人ID';


--
-- Name: COLUMN pipe_material.sys_modifier_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_material.sys_modifier_id IS '修改人ID';


--
-- Name: COLUMN pipe_material.sys_dept_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_material.sys_dept_id IS '部门ID';


--
-- Name: COLUMN pipe_material.sort; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_material.sort IS '排序';


--
-- Name: COLUMN pipe_material.material; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_material.material IS '材质';


--
-- Name: COLUMN pipe_material.material_group_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_material.material_group_id IS '材质体系代码ID';


--
-- Name: COLUMN pipe_material.material_category_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_material.material_category_id IS '材质类别ID';


--
-- Name: COLUMN pipe_material.material_specification; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_material.material_specification IS '执行标准';


--
-- Name: COLUMN pipe_material.is_valid; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_material.is_valid IS '是否启用';


--
-- Name: COLUMN pipe_material.wire_rod; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_material.wire_rod IS '焊丝+焊条';


--
-- Name: COLUMN pipe_material.welding_wire; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_material.welding_wire IS '焊丝';


--
-- Name: COLUMN pipe_material.welding_rod; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_material.welding_rod IS '焊条';


--
-- Name: pipe_param; Type: TABLE; Schema: weld_manager; Owner: -
--

CREATE TABLE weld_manager.pipe_param (
    id character varying(36) NOT NULL,
    sys_create_datetime timestamp without time zone,
    sys_update_datetime timestamp without time zone,
    sys_creator_id character varying(36),
    sys_modifier_id character varying(36),
    sys_dept_id character varying(36),
    sort integer,
    inch_diameter numeric(18,4),
    nominal_diameter integer,
    outer_diameter numeric(18,4),
    grade character varying(50),
    wall_thickness numeric(18,4),
    spec character varying(50)
);


--
-- Name: TABLE pipe_param; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON TABLE weld_manager.pipe_param IS '管子参数表';


--
-- Name: COLUMN pipe_param.id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_param.id IS '主键ID';


--
-- Name: COLUMN pipe_param.sys_create_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_param.sys_create_datetime IS '创建时间';


--
-- Name: COLUMN pipe_param.sys_update_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_param.sys_update_datetime IS '更新时间';


--
-- Name: COLUMN pipe_param.sys_creator_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_param.sys_creator_id IS '创建人ID';


--
-- Name: COLUMN pipe_param.sys_modifier_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_param.sys_modifier_id IS '修改人ID';


--
-- Name: COLUMN pipe_param.sys_dept_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_param.sys_dept_id IS '部门ID';


--
-- Name: COLUMN pipe_param.sort; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_param.sort IS '排序';


--
-- Name: COLUMN pipe_param.inch_diameter; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_param.inch_diameter IS '寸径';


--
-- Name: COLUMN pipe_param.nominal_diameter; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_param.nominal_diameter IS '公称通径';


--
-- Name: COLUMN pipe_param.outer_diameter; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_param.outer_diameter IS '外径';


--
-- Name: COLUMN pipe_param.grade; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_param.grade IS '等级';


--
-- Name: COLUMN pipe_param.wall_thickness; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_param.wall_thickness IS '壁厚';


--
-- Name: COLUMN pipe_param.spec; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_param.spec IS '规格';


--
-- Name: pipe_rating; Type: TABLE; Schema: weld_manager; Owner: -
--

CREATE TABLE weld_manager.pipe_rating (
    id character varying(36) NOT NULL,
    sys_create_datetime timestamp without time zone,
    sys_update_datetime timestamp without time zone,
    sys_creator_id character varying(36),
    sys_modifier_id character varying(36),
    sys_dept_id character varying(36),
    sort integer,
    ndt_ratio numeric(5,2),
    pipe_rating character varying(5)
);


--
-- Name: TABLE pipe_rating; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON TABLE weld_manager.pipe_rating IS '石化等级表';


--
-- Name: COLUMN pipe_rating.id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_rating.id IS '主键ID';


--
-- Name: COLUMN pipe_rating.sys_create_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_rating.sys_create_datetime IS '创建时间';


--
-- Name: COLUMN pipe_rating.sys_update_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_rating.sys_update_datetime IS '更新时间';


--
-- Name: COLUMN pipe_rating.sys_creator_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_rating.sys_creator_id IS '创建人ID';


--
-- Name: COLUMN pipe_rating.sys_modifier_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_rating.sys_modifier_id IS '修改人ID';


--
-- Name: COLUMN pipe_rating.sys_dept_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_rating.sys_dept_id IS '部门ID';


--
-- Name: COLUMN pipe_rating.sort; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_rating.sort IS '排序';


--
-- Name: COLUMN pipe_rating.ndt_ratio; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_rating.ndt_ratio IS '检测比例';


--
-- Name: COLUMN pipe_rating.pipe_rating; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pipe_rating.pipe_rating IS '石化管道等级';


--
-- Name: pressure_test_package; Type: TABLE; Schema: weld_manager; Owner: -
--

CREATE TABLE weld_manager.pressure_test_package (
    id character varying(36) NOT NULL,
    sys_create_datetime timestamp without time zone,
    sys_update_datetime timestamp without time zone,
    sys_creator_id character varying(36),
    sys_modifier_id character varying(36),
    sys_dept_id character varying(36),
    sort integer,
    package_no character varying(50) NOT NULL,
    seq integer,
    unit_no character varying(20),
    involved_units character varying(100),
    design_pressure numeric(12,3),
    design_temp numeric(8,1),
    test_temp numeric(8,1),
    install_team character varying(50),
    test_team character varying(50),
    package_form character varying(50),
    is_pressure_pipe boolean,
    pipe_medium character varying(100),
    test_medium character varying(20),
    test_pressure numeric(12,3),
    material_system character varying(20),
    is_heat_treatment boolean,
    completion_date date,
    remark character varying(255)
);


--
-- Name: COLUMN pressure_test_package.id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pressure_test_package.id IS '主键ID';


--
-- Name: COLUMN pressure_test_package.sys_create_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pressure_test_package.sys_create_datetime IS '创建时间';


--
-- Name: COLUMN pressure_test_package.sys_update_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pressure_test_package.sys_update_datetime IS '更新时间';


--
-- Name: COLUMN pressure_test_package.sys_creator_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pressure_test_package.sys_creator_id IS '创建人ID';


--
-- Name: COLUMN pressure_test_package.sys_modifier_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pressure_test_package.sys_modifier_id IS '修改人ID';


--
-- Name: COLUMN pressure_test_package.sys_dept_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pressure_test_package.sys_dept_id IS '部门ID';


--
-- Name: COLUMN pressure_test_package.sort; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pressure_test_package.sort IS '排序';


--
-- Name: COLUMN pressure_test_package.package_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pressure_test_package.package_no IS '试压包号';


--
-- Name: COLUMN pressure_test_package.seq; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pressure_test_package.seq IS '试压包序号';


--
-- Name: COLUMN pressure_test_package.unit_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pressure_test_package.unit_no IS '单元号';


--
-- Name: COLUMN pressure_test_package.involved_units; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pressure_test_package.involved_units IS '试压包涉及单元';


--
-- Name: COLUMN pressure_test_package.design_pressure; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pressure_test_package.design_pressure IS '设计压力(MPa)';


--
-- Name: COLUMN pressure_test_package.design_temp; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pressure_test_package.design_temp IS '设计温度(℃)';


--
-- Name: COLUMN pressure_test_package.test_temp; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pressure_test_package.test_temp IS '试验温度(℃)';


--
-- Name: COLUMN pressure_test_package.install_team; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pressure_test_package.install_team IS '安装队伍';


--
-- Name: COLUMN pressure_test_package.test_team; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pressure_test_package.test_team IS '主试队伍(字典)';


--
-- Name: COLUMN pressure_test_package.package_form; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pressure_test_package.package_form IS '试压包形式';


--
-- Name: COLUMN pressure_test_package.is_pressure_pipe; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pressure_test_package.is_pressure_pipe IS '是否压力管道(Y/N)';


--
-- Name: COLUMN pressure_test_package.pipe_medium; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pressure_test_package.pipe_medium IS '管道介质';


--
-- Name: COLUMN pressure_test_package.test_medium; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pressure_test_package.test_medium IS '试验介质';


--
-- Name: COLUMN pressure_test_package.test_pressure; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pressure_test_package.test_pressure IS '试验压力(MPa)';


--
-- Name: COLUMN pressure_test_package.material_system; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pressure_test_package.material_system IS '材质体系';


--
-- Name: COLUMN pressure_test_package.is_heat_treatment; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pressure_test_package.is_heat_treatment IS '是否热处理(Y/N)';


--
-- Name: COLUMN pressure_test_package.completion_date; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pressure_test_package.completion_date IS '试压完成时间';


--
-- Name: COLUMN pressure_test_package.remark; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pressure_test_package.remark IS '备注';


--
-- Name: pressure_test_package_line; Type: TABLE; Schema: weld_manager; Owner: -
--

CREATE TABLE weld_manager.pressure_test_package_line (
    id character varying(36) NOT NULL,
    sys_create_datetime timestamp without time zone,
    sys_update_datetime timestamp without time zone,
    sys_creator_id character varying(36),
    sys_modifier_id character varying(36),
    sys_dept_id character varying(36),
    sort integer,
    package_no character varying(50) NOT NULL,
    line_no character varying(100) NOT NULL,
    unit_no character varying(20),
    pipe_grade character varying(20),
    remark character varying(255)
);


--
-- Name: COLUMN pressure_test_package_line.id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pressure_test_package_line.id IS '主键ID';


--
-- Name: COLUMN pressure_test_package_line.sys_create_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pressure_test_package_line.sys_create_datetime IS '创建时间';


--
-- Name: COLUMN pressure_test_package_line.sys_update_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pressure_test_package_line.sys_update_datetime IS '更新时间';


--
-- Name: COLUMN pressure_test_package_line.sys_creator_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pressure_test_package_line.sys_creator_id IS '创建人ID';


--
-- Name: COLUMN pressure_test_package_line.sys_modifier_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pressure_test_package_line.sys_modifier_id IS '修改人ID';


--
-- Name: COLUMN pressure_test_package_line.sys_dept_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pressure_test_package_line.sys_dept_id IS '部门ID';


--
-- Name: COLUMN pressure_test_package_line.sort; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pressure_test_package_line.sort IS '排序';


--
-- Name: COLUMN pressure_test_package_line.package_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pressure_test_package_line.package_no IS '试压包号';


--
-- Name: COLUMN pressure_test_package_line.line_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pressure_test_package_line.line_no IS '管线号';


--
-- Name: COLUMN pressure_test_package_line.unit_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pressure_test_package_line.unit_no IS '单元号';


--
-- Name: COLUMN pressure_test_package_line.pipe_grade; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pressure_test_package_line.pipe_grade IS '管道等级';


--
-- Name: COLUMN pressure_test_package_line.remark; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.pressure_test_package_line.remark IS '备注';


--
-- Name: weld_joint; Type: TABLE; Schema: weld_manager; Owner: -
--

CREATE TABLE weld_manager.weld_joint (
    id character varying(36) NOT NULL,
    sys_create_datetime timestamp without time zone,
    sys_update_datetime timestamp without time zone,
    sys_creator_id character varying(36),
    sys_modifier_id character varying(36),
    sys_dept_id character varying(36),
    sort integer,
    unit_no character varying(20) NOT NULL,
    line_no character varying(100) NOT NULL,
    page_no integer,
    weld_joint_no character varying(10) NOT NULL,
    weld_no character varying(10),
    welding_type character varying(5),
    welding_method character varying(20),
    pipe_grade character varying(20),
    weld_mark character varying(1) DEFAULT 'Y'::character varying NOT NULL,
    inspection_mark character varying(5),
    remark character varying(255),
    nominal_diameter integer,
    grade character varying(20),
    material character varying(20) NOT NULL,
    test_pkg_no character varying(50),
    process character varying(20),
    secondary_material character varying(20),
    is_heat_treated boolean,
    welding_consumable character varying(50),
    spec character varying(50),
    inspection_method character varying(10),
    weld_seq integer,
    CONSTRAINT ck_wj_spec_pipe CHECK (((spec IS NOT NULL) OR ((nominal_diameter IS NOT NULL) AND (grade IS NOT NULL))))
);


--
-- Name: TABLE weld_joint; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON TABLE weld_manager.weld_joint IS '工艺焊接数据库';


--
-- Name: COLUMN weld_joint.id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_joint.id IS '主键UUID';


--
-- Name: COLUMN weld_joint.sys_create_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_joint.sys_create_datetime IS '创建时间';


--
-- Name: COLUMN weld_joint.sys_update_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_joint.sys_update_datetime IS '更新时间';


--
-- Name: COLUMN weld_joint.sys_creator_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_joint.sys_creator_id IS '创建人ID';


--
-- Name: COLUMN weld_joint.sys_modifier_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_joint.sys_modifier_id IS '修改人ID';


--
-- Name: COLUMN weld_joint.sys_dept_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_joint.sys_dept_id IS '部门ID';


--
-- Name: COLUMN weld_joint.sort; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_joint.sort IS '排序';


--
-- Name: COLUMN weld_joint.unit_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_joint.unit_no IS '单元号';


--
-- Name: COLUMN weld_joint.line_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_joint.line_no IS '管线号';


--
-- Name: COLUMN weld_joint.page_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_joint.page_no IS '页码';


--
-- Name: COLUMN weld_joint.weld_joint_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_joint.weld_joint_no IS '焊口编号';


--
-- Name: COLUMN weld_joint.weld_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_joint.weld_no IS '焊口号';


--
-- Name: COLUMN weld_joint.welding_type; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_joint.welding_type IS '焊接型式';


--
-- Name: COLUMN weld_joint.welding_method; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_joint.welding_method IS '焊接方法';


--
-- Name: COLUMN weld_joint.pipe_grade; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_joint.pipe_grade IS '管道等级';


--
-- Name: COLUMN weld_joint.weld_mark; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_joint.weld_mark IS '焊口标记';


--
-- Name: COLUMN weld_joint.inspection_mark; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_joint.inspection_mark IS '检测标记';


--
-- Name: COLUMN weld_joint.remark; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_joint.remark IS '备注';


--
-- Name: COLUMN weld_joint.nominal_diameter; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_joint.nominal_diameter IS '公称通径';


--
-- Name: COLUMN weld_joint.grade; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_joint.grade IS '壁厚等级';


--
-- Name: COLUMN weld_joint.material; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_joint.material IS '材质';


--
-- Name: COLUMN weld_joint.test_pkg_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_joint.test_pkg_no IS '试压包号';


--
-- Name: COLUMN weld_joint.process; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_joint.process IS '工序标识';


--
-- Name: COLUMN weld_joint.secondary_material; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_joint.secondary_material IS '副材质';


--
-- Name: COLUMN weld_joint.is_heat_treated; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_joint.is_heat_treated IS '是否热处理';


--
-- Name: COLUMN weld_joint.welding_consumable; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_joint.welding_consumable IS '焊材';


--
-- Name: COLUMN weld_joint.spec; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_joint.spec IS '规格';


--
-- Name: COLUMN weld_joint.inspection_method; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_joint.inspection_method IS '检测方式';


--
-- Name: COLUMN weld_joint.weld_seq; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_joint.weld_seq IS '焊口序号（焊口编号去掉前后缀取基号整数，允许重复）';


--
-- Name: weld_record_item; Type: TABLE; Schema: weld_manager; Owner: -
--

CREATE TABLE weld_manager.weld_record_item (
    id character varying(36) NOT NULL,
    sys_create_datetime timestamp without time zone,
    sys_update_datetime timestamp without time zone,
    sys_creator_id character varying(36),
    sys_modifier_id character varying(36),
    sys_dept_id character varying(36),
    sort integer DEFAULT 0,
    record_id character varying(36) NOT NULL,
    page_no integer,
    weld_joint_no character varying(10),
    weld_no character varying(10),
    welding_position character varying(10),
    tack_photo character varying,
    welding_photo character varying,
    weld_mark character varying(1) DEFAULT 'Y'::character varying,
    process character varying(20),
    inspection_mark character varying(20),
    remark character varying(255),
    weld_joint_id character varying(36),
    welding_date date,
    alignment_date date,
    tack_welder character varying(50),
    welder_no character varying(50),
    welder character varying(50),
    fitter character varying(50),
    line_no character varying(100),
    unit_no character varying(20),
    inspection_batch_rt character varying(20),
    inspection_batch_pt character varying(20)
);


--
-- Name: TABLE weld_record_item; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON TABLE weld_manager.weld_record_item IS '焊接记录子表（单道焊口明细：焊口号/照片/各标识）';


--
-- Name: COLUMN weld_record_item.id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_record_item.id IS '主键UUID';


--
-- Name: COLUMN weld_record_item.sys_create_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_record_item.sys_create_datetime IS '创建时间';


--
-- Name: COLUMN weld_record_item.sys_update_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_record_item.sys_update_datetime IS '更新时间';


--
-- Name: COLUMN weld_record_item.sys_creator_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_record_item.sys_creator_id IS '创建人ID';


--
-- Name: COLUMN weld_record_item.sys_modifier_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_record_item.sys_modifier_id IS '修改人ID';


--
-- Name: COLUMN weld_record_item.sys_dept_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_record_item.sys_dept_id IS '所属部门ID';


--
-- Name: COLUMN weld_record_item.sort; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_record_item.sort IS '排序号';


--
-- Name: COLUMN weld_record_item.record_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_record_item.record_id IS '主记录ID（外键→weld_record.id）';


--
-- Name: COLUMN weld_record_item.page_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_record_item.page_no IS '页码';


--
-- Name: COLUMN weld_record_item.weld_joint_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_record_item.weld_joint_no IS '焊口编号';


--
-- Name: COLUMN weld_record_item.weld_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_record_item.weld_no IS '焊口号';


--
-- Name: COLUMN weld_record_item.welding_position; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_record_item.welding_position IS '焊接位置';


--
-- Name: COLUMN weld_record_item.tack_photo; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_record_item.tack_photo IS '点口照片';


--
-- Name: COLUMN weld_record_item.welding_photo; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_record_item.welding_photo IS '焊接照片';


--
-- Name: COLUMN weld_record_item.weld_mark; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_record_item.weld_mark IS '焊口标识';


--
-- Name: COLUMN weld_record_item.process; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_record_item.process IS '工序标识';


--
-- Name: COLUMN weld_record_item.inspection_mark; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_record_item.inspection_mark IS '检测标识';


--
-- Name: COLUMN weld_record_item.remark; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_record_item.remark IS '备注';


--
-- Name: COLUMN weld_record_item.weld_joint_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_record_item.weld_joint_id IS '工艺焊接库外键（→weld_joint.id）';


--
-- Name: COLUMN weld_record_item.welding_date; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_record_item.welding_date IS '焊接日期';


--
-- Name: COLUMN weld_record_item.alignment_date; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_record_item.alignment_date IS '点口日期';


--
-- Name: COLUMN weld_record_item.tack_welder; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_record_item.tack_welder IS '点口焊工';


--
-- Name: COLUMN weld_record_item.welder_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_record_item.welder_no IS '焊工号';


--
-- Name: COLUMN weld_record_item.welder; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_record_item.welder IS '焊工';


--
-- Name: COLUMN weld_record_item.fitter; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_record_item.fitter IS '管工';


--
-- Name: COLUMN weld_record_item.line_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_record_item.line_no IS '管线号';


--
-- Name: COLUMN weld_record_item.unit_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_record_item.unit_no IS '单元号';


--
-- Name: COLUMN weld_record_item.inspection_batch_rt; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_record_item.inspection_batch_rt IS 'RT路径检验批号';


--
-- Name: COLUMN weld_record_item.inspection_batch_pt; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_record_item.inspection_batch_pt IS 'PT路径检验批号';


--
-- Name: v_uncommissioned_items; Type: VIEW; Schema: weld_manager; Owner: -
--

CREATE VIEW weld_manager.v_uncommissioned_items AS
 SELECT b.id AS batch_id,
    b.batch_no,
    b.unit_no,
    b.line_no,
    b.inspection_method,
    b.welding_type,
    b.inspection_ratio,
    i.weld_joint_no,
    i.weld_no,
    i.weld_joint_id,
        CASE
            WHEN ((b.inspection_method)::text = ANY (ARRAY['PA'::text, 'UT'::text, 'TOFD'::text])) THEN 'RT'::character varying
            WHEN ((b.inspection_method)::text = 'MT'::text) THEN 'PT'::character varying
            ELSE b.inspection_method
        END AS method_group,
    wj.weld_seq,
    i.welding_method
   FROM ((weld_manager.inspection_sample_item i
     JOIN weld_manager.inspection_sample_batch b ON ((((b.batch_no)::text = (i.batch_no)::text) AND ((b.unit_no)::text = (i.unit_no)::text) AND ((b.line_no)::text = (i.line_no)::text) AND ((b.inspection_method)::text = (i.inspection_method)::text) AND ((b.welding_type)::text = (i.welding_type)::text))))
     LEFT JOIN weld_manager.weld_joint wj ON (((wj.id)::text = (i.weld_joint_id)::text)))
  WHERE (((b.status IS NULL) OR ((b.status)::text = ''::text)) AND (b.inspection_method IS NOT NULL));


--
-- Name: VIEW v_uncommissioned_items; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON VIEW weld_manager.v_uncommissioned_items IS '未委托的抽口明细（批次 status 为空）：抽口结果里还没成单的行，末列 welding_method 供生成委托按焊接方法拆单追溯';


--
-- Name: COLUMN v_uncommissioned_items.weld_seq; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.v_uncommissioned_items.weld_seq IS '焊口序号（挂 weld_joint_id 取回，按线内序号排未委托清单）';


--
-- Name: v_weld_joint_method_group; Type: VIEW; Schema: weld_manager; Owner: -
--

CREATE VIEW weld_manager.v_weld_joint_method_group AS
 WITH raw AS (
         SELECT wj.id AS weld_joint_id,
            wj.unit_no,
            wj.line_no,
            wj.welding_type,
            (
                CASE
                    WHEN ((wj.inspection_method)::text = ANY (ARRAY['PA'::text, 'UT'::text, 'TOFD'::text])) THEN 'RT'::text
                    WHEN ((wj.inspection_method)::text = 'MT'::text) THEN 'PT'::text
                    WHEN (NULLIF((wj.inspection_method)::text, ''::text) IS NOT NULL) THEN (wj.inspection_method)::text
                    WHEN ((wj.welding_type)::text = 'BW'::text) THEN 'RT'::text
                    WHEN ((wj.welding_type)::text = ANY (ARRAY['SW'::text, 'FW'::text])) THEN 'PT'::text
                    ELSE NULL::text
                END)::character varying AS method_group,
            false AS is_secondary
           FROM weld_manager.weld_joint wj
        UNION ALL
         SELECT wj.id,
            wj.unit_no,
            wj.line_no,
            wj.welding_type,
            'RT'::character varying AS "varchar",
            true
           FROM (weld_manager.weld_joint wj
             JOIN ( SELECT pipe_info.unit_no,
                    pipe_info.line_no,
                    max(pipe_info.inspection_ratio) AS inspection_ratio
                   FROM weld_manager.pipe_info
                  GROUP BY pipe_info.unit_no, pipe_info.line_no) rp ON ((((rp.unit_no)::text = (wj.unit_no)::text) AND ((rp.line_no)::text = (wj.line_no)::text))))
          WHERE (((wj.welding_type)::text = 'FW'::text) AND (rp.inspection_ratio >= 0.2) AND (wj.nominal_diameter >= 100))
        UNION ALL
         SELECT wj.id,
            wj.unit_no,
            wj.line_no,
            wj.welding_type,
            'PT'::character varying AS "varchar",
            true
           FROM (((weld_manager.weld_joint wj
             JOIN weld_manager.pipe_material pm ON (((pm.material)::text = (wj.material)::text)))
             JOIN weld_manager.material_category mc ON (((mc.material_short_code)::text = (pm.material_category_id)::text)))
             JOIN ( SELECT pipe_info.unit_no,
                    pipe_info.line_no,
                    max(pipe_info.inspection_ratio) AS inspection_ratio
                   FROM weld_manager.pipe_info
                  GROUP BY pipe_info.unit_no, pipe_info.line_no) rp ON ((((rp.unit_no)::text = (wj.unit_no)::text) AND ((rp.line_no)::text = (wj.line_no)::text))))
          WHERE (((wj.welding_type)::text = 'BW'::text) AND (rp.inspection_ratio >= 0.2) AND ((mc.material_short_code)::text = 'Ⅲ'::text))
        )
 SELECT weld_joint_id,
    unit_no,
    line_no,
    welding_type,
    method_group,
    bool_and(is_secondary) AS is_secondary
   FROM raw
  GROUP BY weld_joint_id, unit_no, line_no, welding_type, method_group;


--
-- Name: weld_record; Type: TABLE; Schema: weld_manager; Owner: -
--

CREATE TABLE weld_manager.weld_record (
    id character varying(36) NOT NULL,
    sys_create_datetime timestamp without time zone,
    sys_update_datetime timestamp without time zone,
    sys_creator_id character varying(36),
    sys_modifier_id character varying(36),
    sys_dept_id character varying(36),
    sort integer DEFAULT 0,
    unit_no character varying(20),
    line_no character varying(100),
    fitter character varying(50),
    welder character varying(50),
    welder_no character varying(50),
    tack_welder character varying(50),
    alignment_date date,
    welding_date date,
    remark character varying(255)
);


--
-- Name: TABLE weld_record; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON TABLE weld_manager.weld_record IS '焊接记录主表（一次录入的公共信息：单元/管线/班组/日期）';


--
-- Name: COLUMN weld_record.id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_record.id IS '主键UUID';


--
-- Name: COLUMN weld_record.sys_create_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_record.sys_create_datetime IS '创建时间';


--
-- Name: COLUMN weld_record.sys_update_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_record.sys_update_datetime IS '更新时间';


--
-- Name: COLUMN weld_record.sys_creator_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_record.sys_creator_id IS '创建人ID';


--
-- Name: COLUMN weld_record.sys_modifier_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_record.sys_modifier_id IS '修改人ID';


--
-- Name: COLUMN weld_record.sys_dept_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_record.sys_dept_id IS '所属部门ID';


--
-- Name: COLUMN weld_record.sort; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_record.sort IS '排序号';


--
-- Name: COLUMN weld_record.unit_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_record.unit_no IS '单元号';


--
-- Name: COLUMN weld_record.line_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_record.line_no IS '管线号';


--
-- Name: COLUMN weld_record.fitter; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_record.fitter IS '管工';


--
-- Name: COLUMN weld_record.welder; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_record.welder IS '焊工';


--
-- Name: COLUMN weld_record.welder_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_record.welder_no IS '焊工号';


--
-- Name: COLUMN weld_record.tack_welder; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_record.tack_welder IS '点口焊工';


--
-- Name: COLUMN weld_record.alignment_date; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_record.alignment_date IS '点口日期';


--
-- Name: COLUMN weld_record.welding_date; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_record.welding_date IS '焊接日期';


--
-- Name: COLUMN weld_record.remark; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_record.remark IS '备注';


--
-- Name: v_weld_inspection_dashboard; Type: VIEW; Schema: weld_manager; Owner: -
--

CREATE VIEW weld_manager.v_weld_inspection_dashboard AS
 WITH ratio AS (
         SELECT pipe_info.unit_no,
            pipe_info.line_no,
            max(pipe_info.inspection_ratio) AS inspection_ratio
           FROM weld_manager.pipe_info
          GROUP BY pipe_info.unit_no, pipe_info.line_no
        ), base AS (
         SELECT g.unit_no,
            g.line_no,
            g.welding_type,
            g.method_group,
            count(*) AS total_joints,
            count(*) FILTER (WHERE g.is_secondary) AS secondary_joints,
            count(*) FILTER (WHERE ((wj.nominal_diameter IS NULL) OR (wj.nominal_diameter < 500))) AS small_joints,
            count(*) FILTER (WHERE (wj.nominal_diameter >= 500)) AS large_joints
           FROM (weld_manager.v_weld_joint_method_group g
             LEFT JOIN weld_manager.weld_joint wj ON (((wj.id)::text = (g.weld_joint_id)::text)))
          GROUP BY g.unit_no, g.line_no, g.welding_type, g.method_group
        ), welded AS (
         SELECT g.unit_no,
            g.line_no,
            g.welding_type,
            g.method_group,
            count(DISTINCT g.weld_joint_id) AS welded_cnt,
            max(wr.welding_date) AS last_weld_date
           FROM ((weld_manager.weld_record_item wri
             JOIN weld_manager.v_weld_joint_method_group g ON (((g.weld_joint_id)::text = (wri.weld_joint_id)::text)))
             LEFT JOIN weld_manager.weld_record wr ON (((wr.id)::text = (wri.record_id)::text)))
          GROUP BY g.unit_no, g.line_no, g.welding_type, g.method_group
        ), comm AS (
         SELECT wj.unit_no,
            wj.line_no,
            wj.welding_type,
                CASE
                    WHEN ((c_1.inspection_method)::text = ANY (ARRAY['PA'::text, 'UT'::text, 'TOFD'::text])) THEN 'RT'::character varying
                    WHEN ((c_1.inspection_method)::text = 'MT'::text) THEN 'PT'::character varying
                    ELSE c_1.inspection_method
                END AS method_group,
            count(DISTINCT ici.weld_joint_id) AS commissioned_cnt
           FROM ((weld_manager.inspection_commission_item ici
             JOIN weld_manager.inspection_commission c_1 ON (((c_1.id)::text = (ici.inspection_commission_id)::text)))
             JOIN weld_manager.weld_joint wj ON (((wj.id)::text = (ici.weld_joint_id)::text)))
          GROUP BY wj.unit_no, wj.line_no, wj.welding_type,
                CASE
                    WHEN ((c_1.inspection_method)::text = ANY (ARRAY['PA'::text, 'UT'::text, 'TOFD'::text])) THEN 'RT'::character varying
                    WHEN ((c_1.inspection_method)::text = 'MT'::text) THEN 'PT'::character varying
                    ELSE c_1.inspection_method
                END
        ), comm_fixed AS (
         SELECT wj.unit_no,
            wj.line_no,
            wj.welding_type,
                CASE
                    WHEN ((c_1.inspection_method)::text = ANY (ARRAY['PA'::text, 'UT'::text, 'TOFD'::text])) THEN 'RT'::character varying
                    WHEN ((c_1.inspection_method)::text = 'MT'::text) THEN 'PT'::character varying
                    ELSE c_1.inspection_method
                END AS method_group,
            count(DISTINCT ici.weld_joint_id) AS commissioned_fixed_cnt
           FROM ((weld_manager.inspection_commission_item ici
             JOIN weld_manager.inspection_commission c_1 ON (((c_1.id)::text = (ici.inspection_commission_id)::text)))
             JOIN weld_manager.weld_joint wj ON (((wj.id)::text = (ici.weld_joint_id)::text)))
          WHERE ((wj.weld_no)::text ~~ '%G'::text)
          GROUP BY wj.unit_no, wj.line_no, wj.welding_type,
                CASE
                    WHEN ((c_1.inspection_method)::text = ANY (ARRAY['PA'::text, 'UT'::text, 'TOFD'::text])) THEN 'RT'::character varying
                    WHEN ((c_1.inspection_method)::text = 'MT'::text) THEN 'PT'::character varying
                    ELSE c_1.inspection_method
                END
        ), sampled AS (
         SELECT inspection_sample_item.unit_no,
            inspection_sample_item.line_no,
            inspection_sample_item.welding_type,
                CASE
                    WHEN ((inspection_sample_item.inspection_method)::text = ANY (ARRAY['PA'::text, 'UT'::text, 'TOFD'::text])) THEN 'RT'::character varying
                    WHEN ((inspection_sample_item.inspection_method)::text = 'MT'::text) THEN 'PT'::character varying
                    ELSE inspection_sample_item.inspection_method
                END AS method_group,
            count(*) AS sampled_cnt
           FROM (weld_manager.inspection_sample_item
             JOIN weld_manager.inspection_sample_batch b_1 ON ((((b_1.batch_no)::text = (inspection_sample_item.batch_no)::text) AND ((b_1.unit_no)::text = (inspection_sample_item.unit_no)::text) AND ((b_1.line_no)::text = (inspection_sample_item.line_no)::text) AND ((b_1.inspection_method)::text = (inspection_sample_item.inspection_method)::text) AND ((b_1.welding_type)::text = (inspection_sample_item.welding_type)::text))))
          WHERE (((inspection_sample_item.batch_no)::text = ('SP-'::text || to_char((CURRENT_DATE)::timestamp with time zone, 'YYYYMMDD'::text))) AND ((b_1.status IS NULL) OR ((b_1.status)::text = ''::text)))
          GROUP BY inspection_sample_item.unit_no, inspection_sample_item.line_no, inspection_sample_item.welding_type,
                CASE
                    WHEN ((inspection_sample_item.inspection_method)::text = ANY (ARRAY['PA'::text, 'UT'::text, 'TOFD'::text])) THEN 'RT'::character varying
                    WHEN ((inspection_sample_item.inspection_method)::text = 'MT'::text) THEN 'PT'::character varying
                    ELSE inspection_sample_item.inspection_method
                END
        ), today AS (
         SELECT DISTINCT ON (x.unit_no, x.line_no, x.welding_type, x.method_group) x.unit_no,
            x.line_no,
            x.welding_type,
            x.method_group,
            x.id AS today_batch_id
           FROM ( SELECT inspection_sample_batch.id,
                    inspection_sample_batch.unit_no,
                    inspection_sample_batch.line_no,
                    inspection_sample_batch.welding_type,
                        CASE
                            WHEN ((inspection_sample_batch.inspection_method)::text = ANY (ARRAY['PA'::text, 'UT'::text, 'TOFD'::text])) THEN 'RT'::character varying
                            WHEN ((inspection_sample_batch.inspection_method)::text = 'MT'::text) THEN 'PT'::character varying
                            ELSE inspection_sample_batch.inspection_method
                        END AS method_group,
                    inspection_sample_batch.sys_create_datetime
                   FROM weld_manager.inspection_sample_batch
                  WHERE ((inspection_sample_batch.batch_no)::text = ('SP-'::text || to_char((CURRENT_DATE)::timestamp with time zone, 'YYYYMMDD'::text)))) x
          ORDER BY x.unit_no, x.line_no, x.welding_type, x.method_group, x.sys_create_datetime DESC
        )
 SELECT b.unit_no,
    b.line_no,
    b.welding_type,
    b.method_group,
    r.inspection_ratio,
    b.total_joints,
    COALESCE(w.welded_cnt, (0)::bigint) AS welded_cnt,
    (ceil(((b.small_joints)::numeric * COALESCE(r.inspection_ratio, (0)::numeric))) + (
        CASE
            WHEN (COALESCE(r.inspection_ratio, (0)::numeric) > (0)::numeric) THEN b.large_joints
            ELSE (0)::bigint
        END)::numeric) AS need_commission_cnt,
    COALESCE(c.commissioned_cnt, (0)::bigint) AS commissioned_cnt,
    ((ceil(((b.small_joints)::numeric * COALESCE(r.inspection_ratio, (0)::numeric))) + (
        CASE
            WHEN (COALESCE(r.inspection_ratio, (0)::numeric) > (0)::numeric) THEN b.large_joints
            ELSE (0)::bigint
        END)::numeric) - (COALESCE(c.commissioned_cnt, (0)::bigint))::numeric) AS gap_cnt,
    (COALESCE(w.welded_cnt, (0)::bigint) - COALESCE(c.commissioned_cnt, (0)::bigint)) AS avail_cnt,
    (b.total_joints - COALESCE(w.welded_cnt, (0)::bigint)) AS remain_cnt,
    ceil(((ceil(((b.small_joints)::numeric * COALESCE(r.inspection_ratio, (0)::numeric))) + (
        CASE
            WHEN (COALESCE(r.inspection_ratio, (0)::numeric) > (0)::numeric) THEN b.large_joints
            ELSE (0)::bigint
        END)::numeric) * 0.40)) AS fixed_need_cnt,
    COALESCE(cf.commissioned_fixed_cnt, (0)::bigint) AS fixed_commissioned_cnt,
    (ceil(((ceil(((b.small_joints)::numeric * COALESCE(r.inspection_ratio, (0)::numeric))) + (
        CASE
            WHEN (COALESCE(r.inspection_ratio, (0)::numeric) > (0)::numeric) THEN b.large_joints
            ELSE (0)::bigint
        END)::numeric) * 0.40)) - (COALESCE(cf.commissioned_fixed_cnt, (0)::bigint))::numeric) AS fixed_gap_cnt,
    w.last_weld_date AS last_active_date,
        CASE
            WHEN (r.inspection_ratio IS NULL) THEN NULL::text
            ELSE (round((r.inspection_ratio * (100)::numeric)) || '%'::text)
        END AS inspection_ratio_pct,
    COALESCE(s.sampled_cnt, (0)::bigint) AS sampled_cnt,
    t.today_batch_id,
    COALESCE(b.secondary_joints, (0)::bigint) AS secondary_joints,
    COALESCE(b.large_joints, (0)::bigint) AS large_joints
   FROM ((((((base b
     LEFT JOIN welded w ON ((((w.unit_no)::text = (b.unit_no)::text) AND ((w.line_no)::text = (b.line_no)::text) AND ((w.welding_type)::text = (b.welding_type)::text) AND ((w.method_group)::text = (b.method_group)::text))))
     LEFT JOIN comm c ON ((((c.unit_no)::text = (b.unit_no)::text) AND ((c.line_no)::text = (b.line_no)::text) AND ((c.welding_type)::text = (b.welding_type)::text) AND ((c.method_group)::text = (b.method_group)::text))))
     LEFT JOIN comm_fixed cf ON ((((cf.unit_no)::text = (b.unit_no)::text) AND ((cf.line_no)::text = (b.line_no)::text) AND ((cf.welding_type)::text = (b.welding_type)::text) AND ((cf.method_group)::text = (b.method_group)::text))))
     LEFT JOIN sampled s ON ((((s.unit_no)::text = (b.unit_no)::text) AND ((s.line_no)::text = (b.line_no)::text) AND ((s.welding_type)::text = (b.welding_type)::text) AND ((s.method_group)::text = (b.method_group)::text))))
     LEFT JOIN today t ON ((((t.unit_no)::text = (b.unit_no)::text) AND ((t.line_no)::text = (b.line_no)::text) AND ((t.welding_type)::text = (b.welding_type)::text) AND ((t.method_group)::text = (b.method_group)::text))))
     LEFT JOIN ratio r ON ((((r.unit_no)::text = (b.unit_no)::text) AND ((r.line_no)::text = (b.line_no)::text))))
  WHERE (((b.welding_type)::text IS DISTINCT FROM 'SC'::text) AND (NOT (((b.welding_type)::text = 'SW'::text) AND ((r.inspection_ratio IS NULL) OR (r.inspection_ratio < 0.2)))) AND (NOT (((b.welding_type)::text = 'FW'::text) AND ((r.inspection_ratio IS NULL) OR (r.inspection_ratio < 0.1)))));


--
-- Name: v_weld_inspection_summary; Type: VIEW; Schema: weld_manager; Owner: -
--

CREATE VIEW weld_manager.v_weld_inspection_summary AS
 SELECT count(DISTINCT ROW(unit_no, line_no)) AS total_lines,
    COALESCE(sum((total_joints - secondary_joints)), (0)::numeric) AS sum_total_joints,
    COALESCE(sum(gap_cnt), (0)::numeric) AS sum_gap_cnt,
    COALESCE(sum(fixed_gap_cnt), (0)::numeric) AS sum_fixed_gap_cnt
   FROM weld_manager.v_weld_inspection_dashboard;


--
-- Name: v_weld_inspection_top10; Type: VIEW; Schema: weld_manager; Owner: -
--

CREATE VIEW weld_manager.v_weld_inspection_top10 AS
 SELECT row_number() OVER (ORDER BY (sum(gap_cnt)) DESC) AS rank,
    (((unit_no)::text || '-'::text) || (line_no)::text) AS name,
    sum(gap_cnt) AS value
   FROM weld_manager.v_weld_inspection_dashboard
  GROUP BY unit_no, line_no
 HAVING (sum(gap_cnt) > (0)::numeric)
  ORDER BY (sum(gap_cnt)) DESC
 LIMIT 10;


--
-- Name: v_weld_joint_pick; Type: VIEW; Schema: weld_manager; Owner: -
--

CREATE VIEW weld_manager.v_weld_joint_pick AS
 SELECT wj.id,
    wj.sys_create_datetime,
    wj.sys_update_datetime,
    wj.sys_creator_id,
    wj.sys_modifier_id,
    wj.sys_dept_id,
    wj.sort,
    wj.unit_no,
    wj.line_no,
    wj.page_no,
    wj.weld_joint_no,
    wj.weld_no,
    wj.welding_type,
    wj.welding_method,
    wj.pipe_grade,
    wj.weld_mark,
    wj.inspection_mark,
    wj.remark,
    wj.nominal_diameter,
    wj.grade,
    wj.material,
    wj.test_pkg_no,
    wj.process,
    wj.secondary_material,
    wj.is_heat_treated,
    wj.welding_consumable,
    wj.spec,
    wj.inspection_method,
    wj.weld_seq,
    b.inspection_batch_rt,
    b.inspection_batch_pt,
        CASE
            WHEN ((wj.inspection_method)::text = ANY (ARRAY[('PA'::character varying)::text, ('UT'::character varying)::text, ('TOFD'::character varying)::text])) THEN b.inspection_batch_rt
            WHEN ((wj.inspection_method)::text = 'MT'::text) THEN b.inspection_batch_pt
            ELSE b.inspection_batch_rt
        END AS current_path_batch,
    b.item_inspection_mark
   FROM (weld_manager.weld_joint wj
     LEFT JOIN LATERAL ( SELECT max((i.inspection_batch_rt)::text) AS inspection_batch_rt,
            max((i.inspection_batch_pt)::text) AS inspection_batch_pt,
            max(NULLIF((i.inspection_mark)::text, ''::text)) AS item_inspection_mark
           FROM weld_manager.weld_record_item i
          WHERE ((i.weld_joint_id)::text = (wj.id)::text)) b ON (true));


--
-- Name: v_weld_unit_list; Type: VIEW; Schema: weld_manager; Owner: -
--

CREATE VIEW weld_manager.v_weld_unit_list AS
 SELECT DISTINCT unit_no AS value,
    unit_no AS label
   FROM weld_manager.v_weld_inspection_dashboard
  ORDER BY unit_no;


--
-- Name: welder; Type: TABLE; Schema: weld_manager; Owner: -
--

CREATE TABLE weld_manager.welder (
    id character varying(36) NOT NULL,
    sys_create_datetime timestamp without time zone,
    sys_update_datetime timestamp without time zone,
    sys_creator_id character varying(36),
    sys_modifier_id character varying(36),
    sys_dept_id character varying(36),
    sort integer DEFAULT 0,
    welder_name character varying(50) NOT NULL,
    welder_type character varying(20),
    welder_no character varying(30),
    cert_no character varying(30),
    authority character varying(120),
    status character varying(20),
    remark character varying(255),
    is_valid boolean
);


--
-- Name: TABLE welder; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON TABLE weld_manager.welder IS '焊工主表';


--
-- Name: COLUMN welder.id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.welder.id IS '主键';


--
-- Name: COLUMN welder.welder_name; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.welder.welder_name IS '焊工姓名';


--
-- Name: COLUMN welder.welder_type; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.welder.welder_type IS '焊工类型';


--
-- Name: COLUMN welder.welder_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.welder.welder_no IS '焊工号';


--
-- Name: COLUMN welder.cert_no; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.welder.cert_no IS '证书编号';


--
-- Name: COLUMN welder.authority; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.welder.authority IS '发证机关';


--
-- Name: COLUMN welder.status; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.welder.status IS '状态';


--
-- Name: COLUMN welder.remark; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.welder.remark IS '备注';


--
-- Name: COLUMN welder.is_valid; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.welder.is_valid IS '是否启用';


--
-- Name: welder_welding_qualification; Type: TABLE; Schema: weld_manager; Owner: -
--

CREATE TABLE weld_manager.welder_welding_qualification (
    id character varying(36) NOT NULL,
    sys_create_datetime timestamp without time zone,
    sys_update_datetime timestamp without time zone,
    sys_creator_id character varying(36),
    sys_modifier_id character varying(36),
    sys_dept_id character varying(36),
    sort integer DEFAULT 0,
    welder_id character varying(36) NOT NULL,
    material_category character varying(10),
    welding_method character varying(20),
    min_diameter numeric(6,1),
    max_thickness numeric(8,1),
    expiry_date date
);


--
-- Name: TABLE welder_welding_qualification; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON TABLE weld_manager.welder_welding_qualification IS '焊接资质（第 3 张表）：落库存储的计算结果，由 fn_refresh_welder_qualification 在合格项目变更时自动重算；非视图、不重算';


--
-- Name: COLUMN welder_welding_qualification.welder_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.welder_welding_qualification.welder_id IS '关联焊工';


--
-- Name: COLUMN welder_welding_qualification.material_category; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.welder_welding_qualification.material_category IS '材质类别（FeⅡ / NiⅤ / TiⅡ 等自由文本）';


--
-- Name: COLUMN welder_welding_qualification.welding_method; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.welder_welding_qualification.welding_method IS '焊接方法（GTAW / SMAW / GMAW / GTAW+SMAW）';


--
-- Name: COLUMN welder_welding_qualification.min_diameter; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.welder_welding_qualification.min_diameter IS '可焊最小外径（≥76→76，≥25→25，否则原值）';


--
-- Name: COLUMN welder_welding_qualification.max_thickness; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.welder_welding_qualification.max_thickness IS '可焊最大壁厚（试板厚≥12→×10，否则×2；“和”组合两法相加）';


--
-- Name: COLUMN welder_welding_qualification.expiry_date; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.welder_welding_qualification.expiry_date IS '有效期（该材质方法下各合格项目最早到期日）';


--
-- Name: weld_param; Type: TABLE; Schema: weld_manager; Owner: -
--

CREATE TABLE weld_manager.weld_param (
    id character varying(36) NOT NULL,
    sys_create_datetime timestamp without time zone,
    sys_update_datetime timestamp without time zone,
    sys_creator_id character varying(36),
    sys_modifier_id character varying(36),
    sys_dept_id character varying(36),
    sort integer DEFAULT 0,
    material character varying(20),
    welding_method character varying(20),
    welding_consumable character varying(50)
);


--
-- Name: TABLE weld_param; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON TABLE weld_manager.weld_param IS '焊接参数表（映射：材质 + 焊接方法 → 焊材；自然键落库，材质软关联 pipe_material，仅建结构不导数据）';


--
-- Name: COLUMN weld_param.id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_param.id IS '主键UUID';


--
-- Name: COLUMN weld_param.sys_create_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_param.sys_create_datetime IS '创建时间';


--
-- Name: COLUMN weld_param.sys_update_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_param.sys_update_datetime IS '更新时间';


--
-- Name: COLUMN weld_param.sys_creator_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_param.sys_creator_id IS '创建人ID';


--
-- Name: COLUMN weld_param.sys_modifier_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_param.sys_modifier_id IS '修改人ID';


--
-- Name: COLUMN weld_param.sys_dept_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_param.sys_dept_id IS '部门ID';


--
-- Name: COLUMN weld_param.sort; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_param.sort IS '排序';


--
-- Name: COLUMN weld_param.material; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_param.material IS '材质';


--
-- Name: COLUMN weld_param.welding_method; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_param.welding_method IS '焊接方法';


--
-- Name: COLUMN weld_param.welding_consumable; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.weld_param.welding_consumable IS '焊材';


--
-- Name: welder_qualification_item; Type: TABLE; Schema: weld_manager; Owner: -
--

CREATE TABLE weld_manager.welder_qualification_item (
    id character varying(36) NOT NULL,
    sys_create_datetime timestamp without time zone,
    sys_update_datetime timestamp without time zone,
    sys_creator_id character varying(36),
    sys_modifier_id character varying(36),
    sys_dept_id character varying(36),
    sort integer DEFAULT 0,
    welder_id character varying(36) NOT NULL,
    qual_code text NOT NULL,
    issue_date date,
    expiry_date date,
    remark character varying(255)
);


--
-- Name: TABLE welder_qualification_item; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON TABLE weld_manager.welder_qualification_item IS '合格项目（第 2 张表）：保留原始代号整行，含“和”组合不拆；多项目以换行/分号分隔存多行；不拆原子字段';


--
-- Name: COLUMN welder_qualification_item.welder_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.welder_qualification_item.welder_id IS '关联焊工';


--
-- Name: COLUMN welder_qualification_item.qual_code; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.welder_qualification_item.qual_code IS '合格项目代号（原始整行，如 GTAW-FeⅡ-6G-3/76-...和SMAW-FeⅡ-6G(K)-9/76-...）';


--
-- Name: COLUMN welder_qualification_item.issue_date; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.welder_qualification_item.issue_date IS '发证时间';


--
-- Name: COLUMN welder_qualification_item.expiry_date; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.welder_qualification_item.expiry_date IS '有效期限';


--
-- Name: COLUMN welder_qualification_item.remark; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.welder_qualification_item.remark IS '备注';


--
-- Name: welding_consumable; Type: TABLE; Schema: weld_manager; Owner: -
--

CREATE TABLE weld_manager.welding_consumable (
    id character varying(36) NOT NULL,
    sys_create_datetime timestamp without time zone,
    sys_update_datetime timestamp without time zone,
    sys_creator_id character varying(36),
    sys_modifier_id character varying(36),
    sys_dept_id character varying(36),
    sort integer DEFAULT 0,
    category character varying(20),
    grade_code character varying(50),
    gb_model character varying(50),
    aws_model character varying(50),
    coating_type character varying(50),
    usage_desc character varying(255),
    is_valid boolean
);


--
-- Name: COLUMN welding_consumable.id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.welding_consumable.id IS '主键ID';


--
-- Name: COLUMN welding_consumable.sys_create_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.welding_consumable.sys_create_datetime IS '创建时间';


--
-- Name: COLUMN welding_consumable.sys_update_datetime; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.welding_consumable.sys_update_datetime IS '更新时间';


--
-- Name: COLUMN welding_consumable.sys_creator_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.welding_consumable.sys_creator_id IS '创建人ID';


--
-- Name: COLUMN welding_consumable.sys_modifier_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.welding_consumable.sys_modifier_id IS '修改人ID';


--
-- Name: COLUMN welding_consumable.sys_dept_id; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.welding_consumable.sys_dept_id IS '部门ID';


--
-- Name: COLUMN welding_consumable.sort; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.welding_consumable.sort IS '排序';


--
-- Name: COLUMN welding_consumable.category; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.welding_consumable.category IS '类别';


--
-- Name: COLUMN welding_consumable.grade_code; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.welding_consumable.grade_code IS '牌号';


--
-- Name: COLUMN welding_consumable.gb_model; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.welding_consumable.gb_model IS '国标型号';


--
-- Name: COLUMN welding_consumable.aws_model; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.welding_consumable.aws_model IS 'AWS型号';


--
-- Name: COLUMN welding_consumable.coating_type; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.welding_consumable.coating_type IS '药皮';


--
-- Name: COLUMN welding_consumable.usage_desc; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.welding_consumable.usage_desc IS '用途';


--
-- Name: COLUMN welding_consumable.is_valid; Type: COMMENT; Schema: weld_manager; Owner: -
--

COMMENT ON COLUMN weld_manager.welding_consumable.is_valid IS '是否启用';


--
-- Name: acceptance_level_rule acceptance_level_rule_inspection_method_ratio_min_ratio_max_key; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.acceptance_level_rule
    ADD CONSTRAINT acceptance_level_rule_inspection_method_ratio_min_ratio_max_key UNIQUE (inspection_method, ratio_min, ratio_max);


--
-- Name: acceptance_level_rule acceptance_level_rule_pkey; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.acceptance_level_rule
    ADD CONSTRAINT acceptance_level_rule_pkey PRIMARY KEY (id);


--
-- Name: feature_switch feature_switch_pkey; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.feature_switch
    ADD CONSTRAINT feature_switch_pkey PRIMARY KEY (id);


--
-- Name: inspection_commission_item inspection_commission_item_pkey; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.inspection_commission_item
    ADD CONSTRAINT inspection_commission_item_pkey PRIMARY KEY (id);


--
-- Name: inspection_commission inspection_commission_pkey; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.inspection_commission
    ADD CONSTRAINT inspection_commission_pkey PRIMARY KEY (id);


--
-- Name: inspection_internal_rework inspection_internal_rework_pkey; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.inspection_internal_rework
    ADD CONSTRAINT inspection_internal_rework_pkey PRIMARY KEY (id);


--
-- Name: inspection_report inspection_report_pkey; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.inspection_report
    ADD CONSTRAINT inspection_report_pkey PRIMARY KEY (id);


--
-- Name: inspection_sample_batch inspection_sample_batch_pkey; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.inspection_sample_batch
    ADD CONSTRAINT inspection_sample_batch_pkey PRIMARY KEY (id);


--
-- Name: inspection_sample_item inspection_sample_item_pkey; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.inspection_sample_item
    ADD CONSTRAINT inspection_sample_item_pkey PRIMARY KEY (id);


--
-- Name: material_category material_category_material_category_key; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.material_category
    ADD CONSTRAINT material_category_material_category_key UNIQUE (material_category);


--
-- Name: material_category material_category_pkey; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.material_category
    ADD CONSTRAINT material_category_pkey PRIMARY KEY (id);


--
-- Name: material_group material_group_group_code_key; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.material_group
    ADD CONSTRAINT material_group_group_code_key UNIQUE (group_code);


--
-- Name: material_group material_group_group_name_key; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.material_group
    ADD CONSTRAINT material_group_group_name_key UNIQUE (group_name);


--
-- Name: material_group material_group_pkey; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.material_group
    ADD CONSTRAINT material_group_pkey PRIMARY KEY (id);


--
-- Name: painting_code painting_code_painting_code_key; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.painting_code
    ADD CONSTRAINT painting_code_painting_code_key UNIQUE (painting_code);


--
-- Name: painting_code painting_code_pkey; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.painting_code
    ADD CONSTRAINT painting_code_pkey PRIMARY KEY (id);


--
-- Name: pipe_class pipe_class_pkey; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.pipe_class
    ADD CONSTRAINT pipe_class_pkey PRIMARY KEY (id);


--
-- Name: pipe_info pipe_info_pkey; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.pipe_info
    ADD CONSTRAINT pipe_info_pkey PRIMARY KEY (id);


--
-- Name: pipe_rating pipe_level_pkey; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.pipe_rating
    ADD CONSTRAINT pipe_level_pkey PRIMARY KEY (id);


--
-- Name: pipe_material pipe_material_material_key; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.pipe_material
    ADD CONSTRAINT pipe_material_material_key UNIQUE (material);


--
-- Name: pipe_material pipe_material_pkey; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.pipe_material
    ADD CONSTRAINT pipe_material_pkey PRIMARY KEY (id);


--
-- Name: pipe_param pipe_param_pkey; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.pipe_param
    ADD CONSTRAINT pipe_param_pkey PRIMARY KEY (id);


--
-- Name: pipe pipe_pkey; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.pipe
    ADD CONSTRAINT pipe_pkey PRIMARY KEY (id);


--
-- Name: commission_archive pk_commission_archive; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.commission_archive
    ADD CONSTRAINT pk_commission_archive PRIMARY KEY (id);


--
-- Name: commission_item_archive pk_commission_item_archive; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.commission_item_archive
    ADD CONSTRAINT pk_commission_item_archive PRIMARY KEY (id);


--
-- Name: commission_no_release pk_commission_no_release; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.commission_no_release
    ADD CONSTRAINT pk_commission_no_release PRIMARY KEY (id);


--
-- Name: person_entry pk_person_entry; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.person_entry
    ADD CONSTRAINT pk_person_entry PRIMARY KEY (id);


--
-- Name: person_info pk_person_info; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.person_info
    ADD CONSTRAINT pk_person_info PRIMARY KEY (id);


--
-- Name: weld_record pk_weld_record; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.weld_record
    ADD CONSTRAINT pk_weld_record PRIMARY KEY (id);


--
-- Name: weld_record_item pk_weld_record_item; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.weld_record_item
    ADD CONSTRAINT pk_weld_record_item PRIMARY KEY (id);


--
-- Name: pressure_test_package_line pressure_test_package_line_pkey; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.pressure_test_package_line
    ADD CONSTRAINT pressure_test_package_line_pkey PRIMARY KEY (id);


--
-- Name: pressure_test_package pressure_test_package_pkey; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.pressure_test_package
    ADD CONSTRAINT pressure_test_package_pkey PRIMARY KEY (id);


--
-- Name: pipe uk_pipe_unit_no_seg_grade; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.pipe
    ADD CONSTRAINT uk_pipe_unit_no_seg_grade UNIQUE (unit_no, pipe_segment_no, pipe_grade, dn);


--
-- Name: commission_no_release uq_cnr_prefix_seq; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.commission_no_release
    ADD CONSTRAINT uq_cnr_prefix_seq UNIQUE (business_type, prefix, seq);


--
-- Name: inspection_commission uq_ic_commission_no; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.inspection_commission
    ADD CONSTRAINT uq_ic_commission_no UNIQUE (commission_no);


--
-- Name: inspection_commission_item uq_ici_commission_joint; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.inspection_commission_item
    ADD CONSTRAINT uq_ici_commission_joint UNIQUE (commission_no, weld_record_id);


--
-- Name: inspection_internal_rework uq_iir_weld_round; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.inspection_internal_rework
    ADD CONSTRAINT uq_iir_weld_round UNIQUE (weld_no, rework_round);


--
-- Name: inspection_report uq_ir_report_no; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.inspection_report
    ADD CONSTRAINT uq_ir_report_no UNIQUE (report_no);


--
-- Name: inspection_sample_batch uq_isb_batch_unit_line_method_type; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.inspection_sample_batch
    ADD CONSTRAINT uq_isb_batch_unit_line_method_type UNIQUE (batch_no, unit_no, line_no, inspection_method, welding_type);


--
-- Name: inspection_sample_item uq_isi_batch_joint_process; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.inspection_sample_item
    ADD CONSTRAINT uq_isi_batch_joint_process UNIQUE (batch_no, weld_joint_id, process);


--
-- Name: person_info uq_person_info_id_card; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.person_info
    ADD CONSTRAINT uq_person_info_id_card UNIQUE (id_card);


--
-- Name: pipe_info uq_pi_line_segment; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.pipe_info
    ADD CONSTRAINT uq_pi_line_segment UNIQUE (pipe_segment_no, unit_no, pipe_grade);


--
-- Name: pipe_param uq_pipe_param_dn_grade; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.pipe_param
    ADD CONSTRAINT uq_pipe_param_dn_grade UNIQUE (nominal_diameter, grade);


--
-- Name: pressure_test_package uq_ptp_package_no; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.pressure_test_package
    ADD CONSTRAINT uq_ptp_package_no UNIQUE (package_no);


--
-- Name: pressure_test_package_line uq_ptpl_package_line; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.pressure_test_package_line
    ADD CONSTRAINT uq_ptpl_package_line UNIQUE (package_no, line_no);


--
-- Name: weld_joint uq_wj_unit_line_wjn; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.weld_joint
    ADD CONSTRAINT uq_wj_unit_line_wjn UNIQUE (unit_no, line_no, weld_joint_no);


--
-- Name: weld_param uq_wp_material_method; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.weld_param
    ADD CONSTRAINT uq_wp_material_method UNIQUE (material, welding_method);


--
-- Name: welder_welding_qualification uq_wwq_welder_mat_method; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.welder_welding_qualification
    ADD CONSTRAINT uq_wwq_welder_mat_method UNIQUE (welder_id, material_category, welding_method);


--
-- Name: weld_joint weld_joint_pkey; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.weld_joint
    ADD CONSTRAINT weld_joint_pkey PRIMARY KEY (id);


--
-- Name: weld_param weld_param_pkey; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.weld_param
    ADD CONSTRAINT weld_param_pkey PRIMARY KEY (id);


--
-- Name: welder welder_cert_no_key; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.welder
    ADD CONSTRAINT welder_cert_no_key UNIQUE (cert_no);


--
-- Name: welder welder_pkey; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.welder
    ADD CONSTRAINT welder_pkey PRIMARY KEY (id);


--
-- Name: welder_qualification_item welder_qualification_item_pkey; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.welder_qualification_item
    ADD CONSTRAINT welder_qualification_item_pkey PRIMARY KEY (id);


--
-- Name: welder_welding_qualification welder_welding_qualification_pkey; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.welder_welding_qualification
    ADD CONSTRAINT welder_welding_qualification_pkey PRIMARY KEY (id);


--
-- Name: welding_consumable welding_consumable_grade_code_key; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.welding_consumable
    ADD CONSTRAINT welding_consumable_grade_code_key UNIQUE (grade_code);


--
-- Name: welding_consumable welding_consumable_pkey; Type: CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.welding_consumable
    ADD CONSTRAINT welding_consumable_pkey PRIMARY KEY (id);


--
-- Name: idx_ic_line_no; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX idx_ic_line_no ON weld_manager.inspection_commission USING btree (line_no);


--
-- Name: idx_ic_method; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX idx_ic_method ON weld_manager.inspection_commission USING btree (inspection_method);


--
-- Name: idx_ic_weld_method; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX idx_ic_weld_method ON weld_manager.inspection_commission USING btree (welding_method);


--
-- Name: idx_ici_commission; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX idx_ici_commission ON weld_manager.inspection_commission_item USING btree (commission_no);


--
-- Name: idx_ici_material; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX idx_ici_material ON weld_manager.inspection_commission_item USING btree (material);


--
-- Name: idx_ici_weld_joint; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX idx_ici_weld_joint ON weld_manager.inspection_commission_item USING btree (weld_joint_id);


--
-- Name: idx_ici_weld_record; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX idx_ici_weld_record ON weld_manager.inspection_commission_item USING btree (weld_record_id);


--
-- Name: idx_ir_commission; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX idx_ir_commission ON weld_manager.inspection_report USING btree (commission_no);


--
-- Name: idx_pi_line_no; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX idx_pi_line_no ON weld_manager.pipe_info USING btree (line_no);


--
-- Name: idx_pi_segment; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX idx_pi_segment ON weld_manager.pipe_info USING btree (pipe_segment_no);


--
-- Name: idx_pipe_class_is_deleted; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX idx_pipe_class_is_deleted ON weld_manager.pipe_class USING btree (is_deleted);


--
-- Name: idx_pipe_class_sys_create_datetime; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX idx_pipe_class_sys_create_datetime ON weld_manager.pipe_class USING btree (sys_create_datetime);


--
-- Name: idx_pipe_class_sys_creator_id; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX idx_pipe_class_sys_creator_id ON weld_manager.pipe_class USING btree (sys_creator_id);


--
-- Name: idx_pipe_class_sys_dept_id; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX idx_pipe_class_sys_dept_id ON weld_manager.pipe_class USING btree (sys_dept_id);


--
-- Name: idx_pipe_class_sys_update_datetime; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX idx_pipe_class_sys_update_datetime ON weld_manager.pipe_class USING btree (sys_update_datetime);


--
-- Name: idx_pipe_grade; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX idx_pipe_grade ON weld_manager.pipe USING btree (pipe_grade);


--
-- Name: idx_pipe_level; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX idx_pipe_level ON weld_manager.pipe USING btree (pipe_rating_id);


--
-- Name: idx_pipe_paint; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX idx_pipe_paint ON weld_manager.pipe USING btree (painting_code_id);


--
-- Name: idx_pipe_unit_seg; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX idx_pipe_unit_seg ON weld_manager.pipe USING btree (unit_no, pipe_segment_no);


--
-- Name: idx_wj_line_weld; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX idx_wj_line_weld ON weld_manager.weld_joint USING btree (line_no, weld_no);


--
-- Name: idx_wj_material; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX idx_wj_material ON weld_manager.weld_joint USING btree (material);


--
-- Name: idx_wj_param_dn; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX idx_wj_param_dn ON weld_manager.weld_joint USING btree (nominal_diameter);


--
-- Name: idx_wj_param_grade; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX idx_wj_param_grade ON weld_manager.weld_joint USING btree (grade);


--
-- Name: idx_wj_unit_line_seq; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX idx_wj_unit_line_seq ON weld_manager.weld_joint USING btree (unit_no, line_no, weld_seq);


--
-- Name: idx_wp_material; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX idx_wp_material ON weld_manager.weld_param USING btree (material);


--
-- Name: idx_wp_method; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX idx_wp_method ON weld_manager.weld_param USING btree (welding_method);


--
-- Name: idx_wqi_welder; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX idx_wqi_welder ON weld_manager.welder_qualification_item USING btree (welder_id);


--
-- Name: idx_wr_line_no; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX idx_wr_line_no ON weld_manager.weld_record USING btree (line_no);


--
-- Name: idx_wr_unit_no; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX idx_wr_unit_no ON weld_manager.weld_record USING btree (unit_no);


--
-- Name: idx_wr_welder; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX idx_wr_welder ON weld_manager.weld_record USING btree (welder);


--
-- Name: idx_wr_welding_date; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX idx_wr_welding_date ON weld_manager.weld_record USING btree (welding_date);


--
-- Name: idx_wri_joint_id; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX idx_wri_joint_id ON weld_manager.weld_record_item USING btree (weld_joint_id);


--
-- Name: idx_wri_joint_no; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX idx_wri_joint_no ON weld_manager.weld_record_item USING btree (weld_joint_no);


--
-- Name: idx_wri_record; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX idx_wri_record ON weld_manager.weld_record_item USING btree (record_id);


--
-- Name: idx_wri_weld_no; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX idx_wri_weld_no ON weld_manager.weld_record_item USING btree (weld_no);


--
-- Name: idx_wwq_mat_method; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX idx_wwq_mat_method ON weld_manager.welder_welding_qualification USING btree (material_category, welding_method);


--
-- Name: idx_wwq_welder; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX idx_wwq_welder ON weld_manager.welder_welding_qualification USING btree (welder_id);


--
-- Name: ix_carch_no; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX ix_carch_no ON weld_manager.commission_archive USING btree (commission_no);


--
-- Name: ix_carch_src; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX ix_carch_src ON weld_manager.commission_archive USING btree (src_id);


--
-- Name: ix_ciarch_comm; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX ix_ciarch_comm ON weld_manager.commission_item_archive USING btree (src_commission_id);


--
-- Name: ix_cnr_prefix; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX ix_cnr_prefix ON weld_manager.commission_no_release USING btree (business_type, prefix, seq) WHERE (is_deleted = false);


--
-- Name: ix_iir_commission; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX ix_iir_commission ON weld_manager.inspection_internal_rework USING btree (commission_no);


--
-- Name: ix_iir_weld_no; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX ix_iir_weld_no ON weld_manager.inspection_internal_rework USING btree (weld_no);


--
-- Name: ix_person_entry_agr; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX ix_person_entry_agr ON weld_manager.person_entry USING btree (agreement_no);


--
-- Name: ix_person_entry_card; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX ix_person_entry_card ON weld_manager.person_entry USING btree (entry_card_no);


--
-- Name: ix_person_entry_date; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX ix_person_entry_date ON weld_manager.person_entry USING btree (entry_date);


--
-- Name: ix_person_entry_leave; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX ix_person_entry_leave ON weld_manager.person_entry USING btree (leave_date);


--
-- Name: ix_person_entry_person; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX ix_person_entry_person ON weld_manager.person_entry USING btree (person_id);


--
-- Name: ix_person_info_name; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX ix_person_info_name ON weld_manager.person_info USING btree (name);


--
-- Name: ix_ptpl_line_no; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX ix_ptpl_line_no ON weld_manager.pressure_test_package_line USING btree (line_no);


--
-- Name: ix_ptpl_package_no; Type: INDEX; Schema: weld_manager; Owner: -
--

CREATE INDEX ix_ptpl_package_no ON weld_manager.pressure_test_package_line USING btree (package_no);


--
-- Name: inspection_commission trg_ic_before_delete; Type: TRIGGER; Schema: weld_manager; Owner: -
--

CREATE TRIGGER trg_ic_before_delete BEFORE DELETE ON weld_manager.inspection_commission FOR EACH ROW EXECUTE FUNCTION weld_manager.trg_commission_before_delete();


--
-- Name: inspection_commission trg_ic_set_acceptance_level; Type: TRIGGER; Schema: weld_manager; Owner: -
--

CREATE TRIGGER trg_ic_set_acceptance_level BEFORE INSERT OR UPDATE OF inspection_method, inspection_ratio ON weld_manager.inspection_commission FOR EACH ROW EXECUTE FUNCTION weld_manager.fn_set_commission_acceptance_level();


--
-- Name: inspection_commission trg_ic_status_sync; Type: TRIGGER; Schema: weld_manager; Owner: -
--

CREATE TRIGGER trg_ic_status_sync AFTER UPDATE OF status ON weld_manager.inspection_commission FOR EACH ROW EXECUTE FUNCTION weld_manager.trg_commission_status_sync();


--
-- Name: inspection_internal_rework trg_internal_rework_close; Type: TRIGGER; Schema: weld_manager; Owner: -
--

CREATE TRIGGER trg_internal_rework_close AFTER INSERT OR UPDATE OF result ON weld_manager.inspection_internal_rework FOR EACH ROW EXECUTE FUNCTION weld_manager.fn_internal_rework_close();


--
-- Name: inspection_commission_item trg_sync_commission_status; Type: TRIGGER; Schema: weld_manager; Owner: -
--

CREATE TRIGGER trg_sync_commission_status AFTER INSERT OR DELETE OR UPDATE OF result ON weld_manager.inspection_commission_item FOR EACH ROW EXECUTE FUNCTION weld_manager.fn_sync_commission_status();


--
-- Name: weld_joint trg_weld_joint_set_seq; Type: TRIGGER; Schema: weld_manager; Owner: -
--

CREATE TRIGGER trg_weld_joint_set_seq BEFORE INSERT OR UPDATE OF weld_joint_no ON weld_manager.weld_joint FOR EACH ROW EXECUTE FUNCTION weld_manager.fn_set_weld_joint_seq();


--
-- Name: weld_joint trg_weld_joint_set_spec; Type: TRIGGER; Schema: weld_manager; Owner: -
--

CREATE TRIGGER trg_weld_joint_set_spec BEFORE INSERT OR UPDATE OF nominal_diameter, grade, spec ON weld_manager.weld_joint FOR EACH ROW EXECUTE FUNCTION weld_manager.fn_set_weld_joint_spec();


--
-- Name: weld_record_item trg_weld_record_item_reset_process; Type: TRIGGER; Schema: weld_manager; Owner: -
--

CREATE TRIGGER trg_weld_record_item_reset_process AFTER DELETE OR UPDATE OF weld_joint_id ON weld_manager.weld_record_item FOR EACH ROW EXECUTE FUNCTION weld_manager.fn_reset_weld_joint_process_on_del();


--
-- Name: weld_record_item trg_weld_record_item_set_process; Type: TRIGGER; Schema: weld_manager; Owner: -
--

CREATE TRIGGER trg_weld_record_item_set_process AFTER INSERT OR UPDATE OF weld_joint_id ON weld_manager.weld_record_item FOR EACH ROW EXECUTE FUNCTION weld_manager.fn_set_weld_joint_process_on_record();


--
-- Name: welder_qualification_item trg_wqi_refresh_qual; Type: TRIGGER; Schema: weld_manager; Owner: -
--

CREATE TRIGGER trg_wqi_refresh_qual AFTER INSERT OR DELETE OR UPDATE ON weld_manager.welder_qualification_item FOR EACH ROW EXECUTE FUNCTION weld_manager.fn_wqi_refresh_qual();


--
-- Name: weld_record_item trg_wri_fill_parent; Type: TRIGGER; Schema: weld_manager; Owner: -
--

CREATE TRIGGER trg_wri_fill_parent BEFORE INSERT OR UPDATE ON weld_manager.weld_record_item FOR EACH ROW EXECUTE FUNCTION weld_manager.fn_fill_weld_record_item_parent_fields();


--
-- Name: weld_record_item trg_wri_fill_weld_joint_id; Type: TRIGGER; Schema: weld_manager; Owner: -
--

CREATE TRIGGER trg_wri_fill_weld_joint_id BEFORE INSERT OR UPDATE ON weld_manager.weld_record_item FOR EACH ROW EXECUTE FUNCTION weld_manager.fn_fill_weld_joint_id();


--
-- Name: inspection_commission_item fk_ici_commission; Type: FK CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.inspection_commission_item
    ADD CONSTRAINT fk_ici_commission FOREIGN KEY (commission_no) REFERENCES weld_manager.inspection_commission(commission_no);


--
-- Name: inspection_commission_item fk_ici_material; Type: FK CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.inspection_commission_item
    ADD CONSTRAINT fk_ici_material FOREIGN KEY (material) REFERENCES weld_manager.pipe_material(material);


--
-- Name: inspection_commission_item fk_ici_weld_record_item; Type: FK CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.inspection_commission_item
    ADD CONSTRAINT fk_ici_weld_record_item FOREIGN KEY (weld_record_id) REFERENCES weld_manager.weld_record_item(id);


--
-- Name: inspection_commission_item fk_inspection_commission; Type: FK CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.inspection_commission_item
    ADD CONSTRAINT fk_inspection_commission FOREIGN KEY (inspection_commission_id) REFERENCES weld_manager.inspection_commission(id);


--
-- Name: inspection_report fk_ir_commission; Type: FK CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.inspection_report
    ADD CONSTRAINT fk_ir_commission FOREIGN KEY (commission_no) REFERENCES weld_manager.inspection_commission(commission_no);


--
-- Name: person_entry fk_person_entry_person; Type: FK CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.person_entry
    ADD CONSTRAINT fk_person_entry_person FOREIGN KEY (person_id) REFERENCES weld_manager.person_info(id) ON DELETE CASCADE;


--
-- Name: pipe fk_pipe_painting_code; Type: FK CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.pipe
    ADD CONSTRAINT fk_pipe_painting_code FOREIGN KEY (painting_code_id) REFERENCES weld_manager.painting_code(id);


--
-- Name: weld_joint fk_weld_joint_material; Type: FK CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.weld_joint
    ADD CONSTRAINT fk_weld_joint_material FOREIGN KEY (material) REFERENCES weld_manager.pipe_material(material);


--
-- Name: weld_joint fk_weld_joint_pipe_param; Type: FK CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.weld_joint
    ADD CONSTRAINT fk_weld_joint_pipe_param FOREIGN KEY (nominal_diameter, grade) REFERENCES weld_manager.pipe_param(nominal_diameter, grade);


--
-- Name: weld_joint fk_weld_joint_secondary_material; Type: FK CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.weld_joint
    ADD CONSTRAINT fk_weld_joint_secondary_material FOREIGN KEY (secondary_material) REFERENCES weld_manager.pipe_material(material);


--
-- Name: weld_param fk_wp_material; Type: FK CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.weld_param
    ADD CONSTRAINT fk_wp_material FOREIGN KEY (material) REFERENCES weld_manager.pipe_material(material);


--
-- Name: welder_qualification_item fk_wqi_welder; Type: FK CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.welder_qualification_item
    ADD CONSTRAINT fk_wqi_welder FOREIGN KEY (welder_id) REFERENCES weld_manager.welder(id);


--
-- Name: weld_record_item fk_wri_joint; Type: FK CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.weld_record_item
    ADD CONSTRAINT fk_wri_joint FOREIGN KEY (weld_joint_id) REFERENCES weld_manager.weld_joint(id);


--
-- Name: weld_record_item fk_wri_record; Type: FK CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.weld_record_item
    ADD CONSTRAINT fk_wri_record FOREIGN KEY (record_id) REFERENCES weld_manager.weld_record(id) ON DELETE CASCADE;


--
-- Name: welder_welding_qualification fk_wwq_welder; Type: FK CONSTRAINT; Schema: weld_manager; Owner: -
--

ALTER TABLE ONLY weld_manager.welder_welding_qualification
    ADD CONSTRAINT fk_wwq_welder FOREIGN KEY (welder_id) REFERENCES weld_manager.welder(id);


--
-- PostgreSQL database dump complete
--

\unrestrict QERgBbmwHR04ZUDWNXotfmcMOhxHtaGoMGsYsw0XOA0bBdO4gDflhIeygLB0YSq

