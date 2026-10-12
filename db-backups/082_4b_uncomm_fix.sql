-- §082 批次⑤（修正）：未委托抽口明细页「统一转委托」→「预生成委托」+ 跳转
-- 上一版写错：w->>'props'->'menus' 里 ->> 已出 text，不能再链 ->，改为 w->'props'->'menus'->0->>'title'
UPDATE public.page_meta p
SET page_config = jsonb_set(
      page_config::jsonb,
      '{widgets}',
      (
        SELECT jsonb_agg(
                 CASE WHEN w->'props'->'menus'->0->>'title' = '统一转委托'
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
