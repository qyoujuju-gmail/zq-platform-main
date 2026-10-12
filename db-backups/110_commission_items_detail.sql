-- =============================================================================
-- §110  「检测委托单」页补一张【已抽焊口明细】平铺表（核对用）
--
-- 背景（2026-10-12 用户反馈 + 拍板）：
--   点「生成委托」跳到的 commission_page（检测委托单），页上只有一张「预委托草稿」
--   表（数据源 inspection_commission_pre，硬过滤 b.status='预委托'）。委托一生成，
--   批次状态变 已委托，这张表就空了 → 用户看到"页面是空的"。
--   用户要的是**核对**：按委托单号分组，看看每张单里到底有哪几道焊口、能点进去改。
--
-- 本脚本做两件事（只动库，不动任何前端代码，Ctrl+F5 生效）：
--   1) 新建数据源 commission_items_detail：inspection_commission × inspection_commission_item
--      平铺，第 1 列 id = 委托单 id（给操作列的 {id} 用），过滤参数与同页既有表一致
--      （method_group / welding_type，走同一套 RT/PT 归组口径）
--   2) 往 page_meta.code='commission_page' 的 widgets 尾部追加一张 data-table
--      （id=tbl-items-detail，y=23，紧贴 tbl-comm 下方），绑定同两个全局参数
--
-- 排序：commission_no, weld_joint_no → 同一张委托单的焊口连在一起，天然分组。
-- 修改入口：操作列「修改」→ /form-render/inspection_commission/edit/{id}（沿用既有路径）
--
-- ⚠ 坑（本次踩过，别再用 JOIN 取批次字段）：
--   weld_manager.inspection_sample_batch **一个批次号有多行**（唯一键是
--   批次号+单元号+管线号，PA06 那批是 8 行）。只要 JOIN 它取 welding_type/status，
--   明细就会按批次的**行数翻倍**：51 行明细 → 269 行、同一道焊口重复 8 次。
--   → 用 EXISTS/聚合子查询过滤，绝不平铺 JOIN 过来。
--   （同页既有数据源 inspection_commission_pre 就是 JOIN 的，同样有翻倍/重复隐患。）
--
-- 备份/回滚：bak_page_meta_110 / bak_ds_110；回滚见文件末尾。
-- =============================================================================
\set ON_ERROR_STOP on

-- psql 会对 :name 做变量插值（连 $sql$ 里也插），不堵的话存进库的 SQL 会变成空串。
-- 自指 \set 后 :method_group 原样落地（psql 不做二次替换）。
\set method_group ':method_group'
\set welding_type ':welding_type'

BEGIN;

-- ---------- 1. 备份 ----------
CREATE TABLE IF NOT EXISTS weld_manager.bak_page_meta_110 (
  code          varchar(100),
  page_config   json,
  backup_datetime timestamp without time zone DEFAULT now()
);
INSERT INTO weld_manager.bak_page_meta_110 (code, page_config)
SELECT code, page_config FROM public.page_meta
WHERE code = 'commission_page'
  AND NOT EXISTS (SELECT 1 FROM weld_manager.bak_page_meta_110);  -- 只留第一次(改前)那份

CREATE TABLE IF NOT EXISTS weld_manager.bak_ds_110 AS
SELECT * FROM public.core_data_source WHERE false;
INSERT INTO weld_manager.bak_ds_110
SELECT * FROM public.core_data_source
WHERE code = 'commission_items_detail'
  AND NOT EXISTS (SELECT 1 FROM weld_manager.bak_ds_110);

\echo '===== 1. 改前：commission_page 现有组件清单 ====='
SELECT t.w->>'i' AS 组件, t.w->>'type' AS 类型,
       (t.w->>'x') AS x, (t.w->>'y') AS y, (t.w->>'w') AS w, (t.w->>'h') AS h,
       COALESCE(t.w->'dataSource'->>'dataSourceCode', '') AS 数据源
FROM public.page_meta p, LATERAL jsonb_array_elements(p.page_config::jsonb->'widgets') AS t(w)
WHERE p.code = 'commission_page' ORDER BY (t.w->>'y')::int, (t.w->>'x')::int;

-- ---------- 2. 数据源 ----------
DO $patch$
DECLARE v_sql text; v_params json;
BEGIN
  v_sql := $sql$
SELECT c.id AS id,
       c.commission_no AS commission_no,
       c.inspection_method AS inspection_method,
       c.inspection_batch AS inspection_batch,
       c.status AS commission_status,
       c.unit_no AS unit_no,
       c.line_no AS line_no,
       ci.weld_joint_no AS weld_joint_no,
       ci.weld_no AS weld_no,
       ci.welder AS welder,
       ci.welding_size AS welding_size,
       ci.material AS material,
       ci.welding_method AS welding_method,
       ci.result AS result,
       ci.mark AS mark
FROM weld_manager.inspection_commission c
JOIN weld_manager.inspection_commission_item ci ON ci.inspection_commission_id = c.id
WHERE (:method_group = '' OR (CASE WHEN c.inspection_method IN ('PA','UT','TOFD') THEN 'RT'
                                   WHEN c.inspection_method = 'MT' THEN 'PT'
                                   ELSE c.inspection_method END) = :method_group)
  AND (:welding_type = '' OR EXISTS (SELECT 1 FROM weld_manager.inspection_sample_batch b
                                      WHERE b.batch_no = c.inspection_batch
                                        AND b.welding_type = :welding_type))
ORDER BY c.commission_no, ci.weld_joint_no
$sql$;

  v_params := '[
    {"name":"method_group","type":"string","label":"检测方式组","default":"","required":false},
    {"name":"welding_type","type":"string","label":"焊接方式","default":"","required":false}
  ]'::json;

  IF EXISTS (SELECT 1 FROM public.core_data_source WHERE code = 'commission_items_detail') THEN
    UPDATE public.core_data_source
       SET name = '委托单焊口明细',
           description = '检测委托单页：按委托单号平铺列已抽焊口（id=委托单id，操作列可跳修改）。参数 method_group/welding_type 与同页其它表一致。注意：批次表按 batch_no 会多行，焊接方式只能用 EXISTS 子查询判断，不能 JOIN 平铺。',
           sql_content = v_sql, params = v_params, status = true, is_deleted = false,
           sys_update_datetime = now(), sys_modifier_id = 'local'
     WHERE code = 'commission_items_detail';
    RAISE NOTICE '§110 数据源 commission_items_detail 已更新';
  ELSE
    INSERT INTO public.core_data_source
      (id, code, name, description, sql_content, params, status, is_deleted,
       sys_create_datetime, sys_update_datetime, sys_creator_id)
    VALUES
      ('ds_comm_items_1100', 'commission_items_detail', '委托单焊口明细',
       '检测委托单页：按委托单号平铺列已抽焊口（id=委托单id，操作列可跳修改）。参数 method_group/welding_type 与同页其它表一致。注意：批次表按 batch_no 会多行，焊接方式只能用 EXISTS 子查询判断，不能 JOIN 平铺。',
       v_sql, v_params, true, false, now(), now(), 'local');
    RAISE NOTICE '§110 数据源 commission_items_detail 已新建';
  END IF;
END
$patch$;

-- ---------- 3. 页面挂表 ----------
DO $patch$
DECLARE v_widget jsonb;
BEGIN
  v_widget := jsonb_build_object(
    'i', 'tbl-items-detail', 'type', 'data-table',
    'x', 0, 'y', 23, 'w', 12, 'h', 20, 'minH', 3, 'minW', 4,
    'props', jsonb_build_object(
      'size', 'small',
      'title', '已抽焊口明细（按委托单号）',
      'border', true, 'stripe', true, 'pagination', true, 'pageSize', 100, 'showIndex', false,
      'columns', jsonb_build_array(
        jsonb_build_object('prop','commission_no','align','center','label','委托单号','width',180),
        jsonb_build_object('prop','inspection_method','align','center','label','检测方式','width',90),
        jsonb_build_object('prop','commission_status','align','center','label','委托单状态','width',100),
        jsonb_build_object('prop','inspection_batch','align','center','label','抽检批次','width',140),
        jsonb_build_object('prop','unit_no','align','center','label','单元号','width',90),
        jsonb_build_object('prop','line_no','align','left','label','管线号','width',200),
        jsonb_build_object('prop','weld_joint_no','align','center','label','焊口编号','width',110),
        jsonb_build_object('prop','weld_no','align','center','label','焊口号','width',100),
        jsonb_build_object('prop','welder','align','center','label','焊工号','width',90),
        jsonb_build_object('prop','welding_size','align','center','label','规格','width',90),
        jsonb_build_object('prop','material','align','center','label','材质','width',100),
        jsonb_build_object('prop','welding_method','align','center','label','焊接方式','width',120),
        jsonb_build_object('prop','result','align','center','label','结果','width',80),
        jsonb_build_object('prop','mark','align','center','label','标识','width',70),
        jsonb_build_object('prop','ops','align','center','label','操作','width',90,
          'action', jsonb_build_object('path','/form-render/inspection_commission/edit/{id}',
                                       'type','primary','label','修改'))
      )
    ),
    'dataSource', jsonb_build_object(
      'type', 'dataSource', 'apiUrl', '', 'apiMethod', 'GET',
      'fieldMappings', jsonb_build_array(),
      'paramBindings', jsonb_build_array(
        jsonb_build_object('globalKey','filter_method_group','paramName','method_group'),
        jsonb_build_object('globalKey','filter_welding_type','paramName','welding_type')
      ),
      'dataSourceCode', 'commission_items_detail',
      'refreshEnabled', true, 'refreshInterval', 30
    )
  );

  UPDATE public.page_meta
     SET page_config = jsonb_set(
           page_config::jsonb, '{widgets}',
           (page_config::jsonb->'widgets') || jsonb_build_array(v_widget), true)::json,
         sys_update_datetime = now(), sys_modifier_id = 'local'
   WHERE code = 'commission_page'
     AND NOT (page_config::jsonb->'widgets') @> '[{"i":"tbl-items-detail"}]';

  IF NOT FOUND THEN
    RAISE NOTICE '§110 tbl-items-detail 已存在，跳过（幂等）';
  ELSE
    RAISE NOTICE '§110 commission_page 已追加 tbl-items-detail（y=23）';
  END IF;
END
$patch$;

COMMIT;

\echo '===== 2. 改后：commission_page 组件清单（应多出 tbl-items-detail，y=23） ====='
SELECT t.w->>'i' AS 组件, t.w->>'type' AS 类型,
       (t.w->>'x') AS x, (t.w->>'y') AS y, (t.w->>'w') AS w, (t.w->>'h') AS h,
       COALESCE(t.w->'dataSource'->>'dataSourceCode', '') AS 数据源
FROM public.page_meta p, LATERAL jsonb_array_elements(p.page_config::jsonb->'widgets') AS t(w)
WHERE p.code = 'commission_page' ORDER BY (t.w->>'y')::int, (t.w->>'x')::int;

\echo '===== 3. 自查：落库的 SQL 里 :method_group / :welding_type 是否原样保留 ====='
SELECT (sql_content LIKE '%:method_group%') AS 含method_group,
       (sql_content LIKE '%:welding_type%') AS 含welding_type,
       (sql_content LIKE '%EXISTS%') AS 用EXISTS不带JOIN
FROM public.core_data_source WHERE code = 'commission_items_detail';

\echo '===== 4. 行数自查：不带参数应 = item 总行数（51），不能翻倍 ====='
SELECT (SELECT count(*) FROM weld_manager.inspection_commission_item) AS item总行数,
       (SELECT count(*) FROM (
          SELECT c.id FROM weld_manager.inspection_commission c
          JOIN weld_manager.inspection_commission_item ci ON ci.inspection_commission_id = c.id
          WHERE ('' = '' OR (CASE WHEN c.inspection_method IN ('PA','UT','TOFD') THEN 'RT'
                                  WHEN c.inspection_method = 'MT' THEN 'PT'
                                  ELSE c.inspection_method END) = '')
            AND ('' = '' OR EXISTS (SELECT 1 FROM weld_manager.inspection_sample_batch b
                                     WHERE b.batch_no = c.inspection_batch AND b.welding_type = ''))
       ) x) AS 明细行数;

\echo '===== 5. 抽查：RT 组前 12 行（看同一委托单是否连在一起、无重复） ====='
SELECT commission_no, line_no, weld_joint_no, weld_no, welder, welding_size, material, result
FROM (
SELECT c.id AS id, c.commission_no, c.inspection_method, c.inspection_batch, c.status AS commission_status,
       c.unit_no, c.line_no, ci.weld_joint_no, ci.weld_no, ci.welder, ci.welding_size,
       ci.material, ci.welding_method, ci.result, ci.mark
FROM weld_manager.inspection_commission c
JOIN weld_manager.inspection_commission_item ci ON ci.inspection_commission_id = c.id
WHERE ('RT' = '' OR (CASE WHEN c.inspection_method IN ('PA','UT','TOFD') THEN 'RT'
                          WHEN c.inspection_method = 'MT' THEN 'PT'
                          ELSE c.inspection_method END) = 'RT')
  AND ('' = '' OR EXISTS (SELECT 1 FROM weld_manager.inspection_sample_batch b
                           WHERE b.batch_no = c.inspection_batch AND b.welding_type = ''))
ORDER BY c.commission_no, ci.weld_joint_no
) y LIMIT 12;

-- =============================================================================
-- 回滚：
--   -- 页面（去掉新表）：
--   UPDATE public.page_meta p
--      SET page_config = b.page_config, sys_update_datetime = now(), sys_modifier_id = 'local'
--     FROM weld_manager.bak_page_meta_110 b
--    WHERE p.code = 'commission_page' AND b.code = 'commission_page'
--      AND b.backup_datetime = (SELECT max(backup_datetime) FROM weld_manager.bak_page_meta_110);
--   -- 数据源（本次是新建的，可整行停用）：
--   UPDATE public.core_data_source SET is_deleted = true WHERE code = 'commission_items_detail';
-- =============================================================================
