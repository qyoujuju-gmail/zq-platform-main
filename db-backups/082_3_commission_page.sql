-- §082 批次③：新建「预委托委托单」数据源 + 「检测委托单」页面
-- 页面结构照抄 uncommissioned_items_page：两个筛选器、一个 quick-links、一个 data-table，
-- 筛选项与表格控件直接从模板页复制（避免手写、也避免猜下拉选项文案）。

-- ===== 1. 数据源 =====
INSERT INTO public.core_data_source
  (id, application_id, name, code, source_type, description, status, sql_content, params,
   result_type, list_config, db_connection, db_database, db_schema, sort, is_deleted,
   sys_create_datetime)
SELECT
  'ds_commission_pre_001',
  application_id,
  '预委托委托单',
  'inspection_commission_pre',
  'sql',
  '§082 生成委托：预委托草稿列表（人工修改 → 确认转正）',
  status,
  $sql$SELECT c.id, c.commission_no, c.unit_no, c.line_no, c.inspection_method, c.welding_method,
       c.inspection_batch, c.inspection_ratio, c.project_code, c.acceptance_level,
       c.commission_date, c.status,
       (SELECT count(*) FROM weld_manager.inspection_commission_item ci
         WHERE ci.inspection_commission_id = c.id) AS item_count
FROM weld_manager.inspection_commission c
JOIN weld_manager.inspection_sample_batch b ON b.batch_no = c.inspection_batch
WHERE b.status = '预委托'
  AND (:method_group = '' OR (CASE WHEN c.inspection_method IN ('PA','UT','TOFD') THEN 'RT'
                                   WHEN c.inspection_method = 'MT' THEN 'PT'
                                   ELSE c.inspection_method END) = :method_group)
  AND (:welding_type = '' OR b.welding_type = :welding_type)
ORDER BY c.commission_no$sql$,
  params, result_type, list_config, db_connection, db_database, db_schema, 0, false, now()
FROM public.core_data_source
WHERE code = 'v_uncommissioned_items'
ON CONFLICT (id) DO NOTHING;

-- ===== 2. 页面 =====
WITH tpl AS (
  SELECT page_config::jsonb AS cfg FROM public.page_meta WHERE code = 'uncommissioned_items_page'
), w_flt AS (
  SELECT w FROM tpl, jsonb_array_elements(cfg->'widgets') w WHERE w->>'i' = 'flt-method'
), w_wt AS (
  SELECT w FROM tpl, jsonb_array_elements(cfg->'widgets') w WHERE w->>'i' = 'flt-weld-type'
), w_tbl AS (
  SELECT w FROM tpl, jsonb_array_elements(cfg->'widgets') w WHERE w->>'i' = 'tbl-items'
), cfg AS (
  SELECT jsonb_build_object(
    'id', 'pg_commission_page_01',
    'name', '检测委托单',
    'margin', 16,
    'columns', 12,
    'rowHeight', 40,
    'widgets', jsonb_build_array(
      (SELECT w FROM w_flt),
      (SELECT w FROM w_wt),
      $ops${
        "type": "quick-links",
        "i": "btn-ops",
        "title": "操作",
        "x": 8, "y": 0, "w": 4, "h": 3, "minH": 1, "minW": 2,
        "props": {
          "rows": 1,
          "columns": 2,
          "title": "操作",
          "menus": [
            {
              "title": "预生成委托",
              "actionType": "workflow",
              "workflowId": "f2af1efd589f41e483180",
              "inputs": {
                "method_group": "filter_method_group",
                "welding_type": "filter_welding_type"
              },
              "successText": "已预生成 {count} 张委托单",
              "emptyText": "没有可预生成的批次（当前筛选下无未委托批次）",
              "errorText": "预生成失败"
            },
            {
              "title": "确认委托",
              "actionType": "workflow",
              "workflowId": "wf_confirm_commission",
              "inputs": {
                "method_group": "filter_method_group",
                "welding_type": "filter_welding_type"
              },
              "successText": "已确认 {count} 张委托单",
              "emptyText": "没有预委托的批次可确认",
              "errorText": "确认失败"
            }
          ]
        }
      }$ops$::jsonb,
      jsonb_set(
        jsonb_set(
          jsonb_set(
            jsonb_set((SELECT w FROM w_tbl), '{i}', '"tbl-comm"'),
            '{title}', '"预委托委托单"'
          ),
          '{props,columns}',
          $cols$[
            {"prop": "commission_no",    "align": "center", "label": "委托单号", "width": 180},
            {"prop": "unit_no",          "align": "center", "label": "单元号",   "width": 90},
            {"prop": "line_no",          "align": "left",   "label": "管线号",   "width": 220},
            {"prop": "inspection_method","align": "center", "label": "检测方式", "width": 90},
            {"prop": "welding_method",   "align": "center", "label": "焊接方式", "width": 140},
            {"prop": "inspection_batch", "align": "center", "label": "抽检批次", "width": 140},
            {"prop": "item_count",       "align": "center", "label": "明细数",   "width": 80},
            {"prop": "inspection_ratio", "align": "center", "label": "抽检比例", "width": 90},
            {"prop": "commission_date",  "align": "center", "label": "委托日期", "width": 110},
            {"prop": "ops", "align": "center", "label": "操作", "width": 90,
             "action": {
               "label": "修改",
               "type": "primary",
               "path": "/form-render/inspection_commission/edit/{id}"
             }}
          ]$cols$::jsonb
        ),
        '{dataSource,dataSourceCode}',
        '"inspection_commission_pre"'
      )
    )
  ) AS pc
)
INSERT INTO public.page_meta
  (id, application_id, name, code, category, description, status, version, page_config,
   sort, is_deleted, sys_create_datetime)
SELECT 'pg_commission_page_01', p.application_id, '检测委托单', 'commission_page', p.category,
       '§082 生成委托：预委托草稿列表（人工修改 → 确认转正）',
       p.status, p.version, cfg.pc::json, 0, false, now()
FROM public.page_meta p, cfg
WHERE p.code = 'uncommissioned_items_page'
ON CONFLICT (id) DO NOTHING;
