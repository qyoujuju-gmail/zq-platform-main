-- §082 批次⑤：把「生成委托」入口改成「预生成 + 跳转预委托页」
-- 连带影响：未委托抽口明细页的「统一转委托」在 §082 之后只会生成草稿、不再转正，
--           名字会骗人，所以一并改成「预生成委托」并跳转到委托单页。

-- ===== 0. 备份 =====
CREATE TABLE IF NOT EXISTS weld_manager.bak_page_meta_dash_20261011 (
  code text, cfg text, saved_at timestamptz DEFAULT now()
);
INSERT INTO weld_manager.bak_page_meta_dash_20261011 (code, cfg)
SELECT code, page_config::text FROM public.page_meta
WHERE code IN ('weld_inspection_dashboard', 'uncommissioned_items_page');

-- ===== 1. 看板「生成委托」：workflow（预生成）+ thenNavigate =====
UPDATE public.page_meta p
SET page_config = jsonb_set(
      page_config::jsonb,
      '{widgets}',
      (
        SELECT jsonb_agg(
                 CASE WHEN w->>'i' = 'btn-commission'
                   THEN jsonb_set(w, '{props,menus}', $m$[
                     {
                       "title": "生成委托",
                       "actionType": "workflow",
                       "workflowId": "f2af1efd589f41e483180",
                       "inputs": {
                         "method_group": "filter_method_group",
                         "welding_type": "filter_welding_type"
                       },
                       "successText": "已预生成 {count} 张委托单",
                       "emptyText": "没有可预生成的批次（当前筛选下无未委托批次）",
                       "errorText": "预生成失败",
                       "thenNavigate": {
                         "path": "/page-render/commission_page",
                         "query": {
                           "filter_method_group": "filter_method_group",
                           "filter_welding_type": "filter_welding_type"
                         }
                       }
                     }
                   ]$m$::jsonb)
                   ELSE w
                 END
               )
        FROM jsonb_array_elements(p.page_config::jsonb->'widgets') AS w
      )
    )::json,
    sys_update_datetime = now()
WHERE p.code = 'weld_inspection_dashboard';

-- ===== 2. 未委托抽口明细页「统一转委托」→「预生成委托」+ 跳转 =====
UPDATE public.page_meta p
SET page_config = jsonb_set(
      page_config::jsonb,
      '{widgets}',
      (
        SELECT jsonb_agg(
                 CASE WHEN w->>'props'->'menus'->0->>'title' = '统一转委托'
                   THEN jsonb_set(w, '{props,menus}', $m$[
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
                       "errorText": "预生成失败",
                       "thenNavigate": {
                         "path": "/page-render/commission_page",
                         "query": {
                           "filter_method_group": "filter_method_group",
                           "filter_welding_type": "filter_welding_type"
                         }
                       }
                     }
                   ]$m$::jsonb)
                   ELSE w
                 END
               )
        FROM jsonb_array_elements(p.page_config::jsonb->'widgets') AS w
      )
    )::json,
    sys_update_datetime = now()
WHERE p.code = 'uncommissioned_items_page';
