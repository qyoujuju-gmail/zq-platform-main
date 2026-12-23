-- 恢复后校验（只读，不修改数据）
SELECT 'steel_tables' AS item, count(*)::text AS value FROM information_schema.tables WHERE table_schema='steel' AND table_type='BASE TABLE'
UNION ALL SELECT 'weld_tables', count(*)::text FROM information_schema.tables WHERE table_schema='weld_manager' AND table_type='BASE TABLE'
UNION ALL SELECT 'weld_views', count(*)::text FROM information_schema.views WHERE table_schema='weld_manager'
UNION ALL SELECT 'steel_triggers', count(*)::text FROM information_schema.triggers WHERE trigger_schema='steel'
UNION ALL SELECT 'weld_triggers', count(*)::text FROM information_schema.triggers WHERE trigger_schema='weld_manager'
UNION ALL SELECT 'app_forms', count(*)::text FROM form_meta WHERE application_id='EBajY5BkFSbO4bmNMgEIm' AND NOT COALESCE(is_deleted,false)
UNION ALL SELECT 'app_pages', count(*)::text FROM page_meta WHERE application_id='EBajY5BkFSbO4bmNMgEIm' AND NOT COALESCE(is_deleted,false)
UNION ALL SELECT 'app_menus', count(*)::text FROM core_menu WHERE application_id='EBajY5BkFSbO4bmNMgEIm' AND NOT COALESCE(is_deleted,false)
UNION ALL SELECT 'app_data_sources', count(*)::text FROM core_data_source WHERE application_id='EBajY5BkFSbO4bmNMgEIm' AND NOT COALESCE(is_deleted,false)
UNION ALL SELECT 'app_workflows', count(*)::text FROM ai_workflow WHERE application_id='EBajY5BkFSbO4bmNMgEIm' AND NOT COALESCE(is_deleted,false)
UNION ALL SELECT 'steel_records', count(*)::text FROM steel.record
UNION ALL SELECT 'weld_records', count(*)::text FROM weld_manager.weld_record
UNION ALL SELECT 'steel_assemblies', count(*)::text FROM steel.assembly
UNION ALL SELECT 'material_tables', count(*)::text FROM information_schema.tables WHERE table_schema='material_manager' AND table_type='BASE TABLE'
UNION ALL SELECT 'material_pipe_base', count(*)::text FROM material_manager.pipe_material_base
UNION ALL SELECT 'material_pipe_items', count(*)::text FROM material_manager.pipe_material_item
UNION ALL SELECT 'material_structure_items', count(*)::text FROM material_manager.structure_material_item;

-- 关键对象是否存在
SELECT to_regclass('steel.assembly') IS NOT NULL AS steel_assembly_exists,
       to_regclass('weld_manager.v_weld_inspection_dashboard') IS NOT NULL AS view_dashboard_exists,
       to_regclass('material_manager.pipe_material_base') IS NOT NULL AS material_pipe_base_exists,
       to_regclass('material_manager.structure_material_item') IS NOT NULL AS material_structure_exists,
       EXISTS (SELECT 1 FROM form_meta WHERE code='steel_record') AS form_steel_record_exists,
       EXISTS (SELECT 1 FROM ai_workflow WHERE id='3FRbbQk24SkAAObOJWNig') AS wf_weld_record_sync_exists;

-- 确认临时/备份对象未被迁移（预期 0 行；若目标库本来就有则忽略）
SELECT table_schema, table_name FROM information_schema.tables
WHERE table_schema IN ('steel','weld_manager') AND (table_name LIKE 'bak_%' OR table_name LIKE '_imp_%' OR table_name='test3');
