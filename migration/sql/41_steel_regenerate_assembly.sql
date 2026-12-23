-- 数据导入后重建 steel.assembly / steel.assembly_item（如果 20_steel_data.sql 未包含它们的业务数据）
-- 触发 steel.fn_assembly_sync 对每条“组拼”日报重新生成组拼件及其明细；
-- 如果 21/20 数据导入时禁用了触发器，pg_dump 会在末尾恢复（ENABLE TRIGGER ALL）。
UPDATE steel.record
   SET sys_update_datetime = sys_update_datetime
 WHERE process_step = '组拼';

-- 校验：组拼日报数与组拼件数、明细数
SELECT (SELECT count(*) FROM steel.record WHERE process_step = '组拼') AS group_records,
       (SELECT count(*) FROM steel.assembly) AS assemblies,
       (SELECT count(*) FROM steel.assembly_item) AS assembly_items;
