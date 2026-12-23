import type { TableConfig } from '../modules/data-source-config.vue';

import { getDatabaseConfigsApi } from '#/api/core/database-manager';
import { normalizeDbType as normalizeEngineDbType } from '#/views/_core/database-manager/utils/db-type-capabilities';

/** 将 FormMeta.db_config 同步到 tableConfigs 主表 meta，避免编辑保存落回 default */
export async function applyFormDbConfigToTableConfigs(
  tableConfigs: TableConfig[],
  dbConfig?: string | null,
): Promise<void> {
  const main = tableConfigs.find((t) => t.type === 'main');
  if (!main) return;

  const code = (dbConfig || 'default').trim() || 'default';
  if (!main.meta) {
    main.meta = {};
  }
  main.meta.dbName = code;

  let dbType = 'postgresql';
  try {
    const configs = await getDatabaseConfigsApi();
    const conn = configs.find((c) => c.db_name === code);
    if (conn?.db_type) {
      dbType = normalizeEngineDbType(conn.db_type);
    }
  } catch {
    /* 连接列表加载失败时保留默认 PG 类型展示 */
  }
  main.meta.dbType = dbType;

  for (const sub of tableConfigs.filter((t) => t.type === 'sub')) {
    if (!sub.meta) {
      sub.meta = {};
    }
    if (!sub.meta.dbName) {
      sub.meta.dbName = code;
    }
    if (!sub.meta.dbType) {
      sub.meta.dbType = dbType;
    }
  }
}
