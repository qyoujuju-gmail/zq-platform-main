-- §082 批次④：新增「确认委托」工作流 + 把「生成委托」工作流还原成平台原样
-- 为什么用两个工作流：QuickLinks 的 inputs 里，值是「取值键」而不是字面量
-- （resolveParams 会拿这个键去 route.query / globalParams 找值），所以没法从一个菜单直接传 mode='confirm'。
-- 于是：生成工作流保持平台原样（四参函数的 p_mode 默认就是 prepare），确认工作流在节点 SQL 里写死 'confirm'。

-- ===== 1. 新增确认工作流：克隆生成工作流，只换 节点 SQL / 节点标签 / 名称 / code =====
WITH src AS (
  SELECT definition::jsonb AS d
  FROM public.ai_workflow
  WHERE id = 'f2af1efd589f41e483180'
), nd AS (
  SELECT jsonb_set(
           d,
           '{nodes}',
           (
             SELECT jsonb_agg(
                      CASE
                        WHEN n->>'id' = 'db_sql-gen'
                        THEN jsonb_set(
                               jsonb_set(
                                 n,
                                 '{data,sql}',
                                 to_jsonb('SELECT weld_manager.fn_generate_commissions(:method_group, :welding_type, :creator_id, ''confirm'') AS generated_count;'::text)
                               ),
                               '{data,label}',
                               to_jsonb('确认委托'::text)
                             )
                        ELSE n
                      END
                    )
             FROM jsonb_array_elements(d->'nodes') AS n
           )
         ) AS newdef
  FROM src
)
INSERT INTO public.ai_workflow
  (id, application_id, is_global, name, code, workflow_type, description, status,
   version, published_version, published_at, published_definition, definition,
   input_variables, output_variables, run_count, success_count, sort, is_deleted,
   sys_create_datetime, sys_update_datetime)
SELECT
  'wf_confirm_commission',
  w0.application_id, w0.is_global,
  '抽检确认委托', 'inspection_confirm_commission', w0.workflow_type,
  '§082 预委托 → 已委托 + 回写 weld_joint.inspection_batch（人工改完确认后跑）',
  w0.status, w0.version, w0.published_version, w0.published_at,
  nd.newdef::json, nd.newdef::json,
  w0.input_variables, w0.output_variables, 0, 0, w0.sort, false, now(), now()
FROM public.ai_workflow w0, nd
WHERE w0.id = 'f2af1efd589f41e483180'
ON CONFLICT (id) DO NOTHING;

-- ===== 2. 生成工作流还原：节点 SQL 回到三参调用，去掉 mode 参数 =====
WITH nd AS (
  SELECT jsonb_set(
           definition::jsonb,
           '{nodes}',
           (
             SELECT jsonb_agg(
                      CASE
                        WHEN n->>'id' = 'db_sql-gen'
                        THEN jsonb_set(
                               jsonb_set(
                                 n,
                                 '{data,sql}',
                                 to_jsonb('SELECT weld_manager.fn_generate_commissions(:method_group, :welding_type, :creator_id) AS generated_count;'::text)
                               ),
                               '{data,params}',
                               coalesce(
                                 (SELECT jsonb_agg(e)
                                  FROM jsonb_array_elements(n->'data'->'params') e
                                  WHERE e->>'name' <> 'mode'),
                                 '[]'::jsonb
                               )
                             )
                        ELSE n
                      END
                    )
             FROM jsonb_array_elements(definition::jsonb->'nodes') AS n
           )
         ) AS newdef
  FROM public.ai_workflow
  WHERE id = 'f2af1efd589f41e483180'
)
UPDATE public.ai_workflow w
SET definition           = nd.newdef::json,
    published_definition = nd.newdef::json,
    sys_update_datetime  = now()
FROM nd
WHERE w.id = 'f2af1efd589f41e483180';
