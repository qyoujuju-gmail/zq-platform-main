-- §082 批次②：fn_generate_commissions 增加 p_mode（prepare/confirm）+ 工作流节点加 mode 参数
-- 生成委托拆成两段：预生成（预委托草稿）→ 人工修改 → 确认（转正 + 回写 inspection_batch）

-- ===== 0. 备份 =====
CREATE TABLE IF NOT EXISTS weld_manager.bak_fn_gen_comm_20261011 (
  obj      text,
  def      text,
  saved_at timestamptz DEFAULT now()
);

INSERT INTO weld_manager.bak_fn_gen_comm_20261011 (obj, def)
SELECT 'fn_generate_commissions', pg_get_functiondef(p.oid)
FROM pg_proc p
JOIN pg_namespace n ON n.oid = p.pronamespace
WHERE n.nspname = 'weld_manager' AND p.proname = 'fn_generate_commissions';

CREATE TABLE IF NOT EXISTS weld_manager.bak_ai_workflow_20261011 (
  id       text,
  def      text,
  saved_at timestamptz DEFAULT now()
);

INSERT INTO weld_manager.bak_ai_workflow_20261011 (id, def)
SELECT id, definition::text FROM public.ai_workflow WHERE id = 'f2af1efd589f41e483180';

-- ===== 1. 函数：加 p_mode，拆 prepare / confirm =====
CREATE OR REPLACE FUNCTION weld_manager.fn_generate_commissions(p_method_group character varying DEFAULT NULL::character varying, p_welding_type character varying DEFAULT NULL::character varying, p_creator_id character varying DEFAULT NULL::character varying, p_mode character varying DEFAULT 'prepare'::character varying)
 RETURNS integer
 LANGUAGE plpgsql
AS $function$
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
                    WHERE c.inspection_batch = b.batch_no);

    SELECT count(*) INTO v_count FROM tmp_confirm_batch;

    UPDATE weld_manager.inspection_sample_batch b
    SET status = '已委托'
    FROM tmp_confirm_batch t
    WHERE b.id = t.id;

    -- 回写按「委托明细」走，不按抽口明细：人工删掉的行不该被标成已委托
    UPDATE weld_manager.weld_joint wj
    SET inspection_batch = c.inspection_batch
    FROM weld_manager.inspection_commission c
    JOIN weld_manager.inspection_commission_item ci
      ON ci.inspection_commission_id = c.id
    JOIN tmp_confirm_batch t
      ON t.batch_no = c.inspection_batch
    WHERE wj.id = ci.weld_joint_id
      AND wj.inspection_batch IS DISTINCT FROM c.inspection_batch;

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
      INSERT INTO public.code_sequence (id, business_type, prefix, date_key, current_seq, is_deleted, sort)
      VALUES (substr(replace(gen_random_uuid()::text,'-',''),1,21), 'inspection_commission', v_prefix, '', 1, false, 0)
      ON CONFLICT (business_type, prefix, date_key) WHERE is_deleted = false
        DO UPDATE SET current_seq = code_sequence.current_seq + 1
      RETURNING current_seq INTO v_seq;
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
$function$;

-- ===== 2. 工作流节点：加 :mode 参数 =====
-- ⚠ 该工作流 status='published'，运行时读 published_definition（workflow_service.py:38），
--   所以 definition / published_definition 两个字段都要更新，否则白改。
WITH newdef AS (
  SELECT jsonb_set(
           definition::jsonb,
           '{nodes}',
           (
             SELECT jsonb_agg(
                      CASE
                        WHEN n->>'id' = 'db_sql-gen'
                         AND coalesce(n->'data'->>'sql', '') NOT LIKE '%:mode%'
                        THEN jsonb_set(
                               jsonb_set(
                                 n,
                                 '{data,sql}',
                                 to_jsonb('SELECT weld_manager.fn_generate_commissions(:method_group, :welding_type, :creator_id, :mode) AS generated_count;'::text)
                               ),
                               '{data,params}',
                               coalesce(n->'data'->'params', '[]'::jsonb) || jsonb_build_array(
                                 jsonb_build_object('name', 'mode', 'type', 'string', 'value', '{{mode}}')
                               )
                             )
                        ELSE n
                      END
                    )
             FROM jsonb_array_elements(definition::jsonb->'nodes') AS n
           )
         ) AS d
  FROM public.ai_workflow
  WHERE id = 'f2af1efd589f41e483180'
)
UPDATE public.ai_workflow w
SET definition           = nd.d::json,
    published_definition = nd.d::json,
    sys_update_datetime  = now()
FROM newdef nd
WHERE w.id = 'f2af1efd589f41e483180';
