import type {
  FormImportCheckInput,
  FormImportInput,
} from '#/api/online-dev/form-manager';

import {
  hasSchemaLayer,
  isOracleLikeDbType,
  normalizeDbType,
} from '#/views/_core/database-manager/utils/db-type-capabilities';

export interface ImportTargetSelection {
  dbConfig: string;
  database: string;
  dbType?: string;
}

export interface ImportConnectionLike {
  db_name?: string;
  db_type?: string;
  database?: string;
}

/** 是否支持从连接拉取 database/catalog 列表 */
export function supportsDatabaseCatalog(dbType?: string): boolean {
  const type = normalizeDbType(dbType);
  return type === 'postgresql' || type === 'mysql' || type === 'sqlserver';
}

/** 达梦/Oracle 为单实例，database 字段表示连接实例名（不可新建） */
export function isOracleLikeImportTarget(dbType?: string): boolean {
  return isOracleLikeDbType(dbType);
}

/** 解析达梦/Oracle 连接的虚拟实例名 */
export function resolveVirtualInstanceName(
  dbType?: string,
  connDatabase?: string,
): string {
  const type = normalizeDbType(dbType);
  const configured = (connDatabase || '').trim();
  if (type === 'dameng') {
    return configured || 'DAMENG';
  }
  if (type === 'oracle') {
    return configured || 'ORCL';
  }
  return configured;
}

/** 应用导入 create_new：按库类型解析默认 database / schema */
export function resolveCreateNewImportTargetDefaults(
  appCode: string,
  conn?: ImportConnectionLike | null,
): { database: string; schema: string } {
  const code = (appCode || '').trim();
  const dbType = normalizeDbType(conn?.db_type || '');
  if (isOracleLikeDbType(dbType)) {
    return {
      database: resolveVirtualInstanceName(dbType, conn?.database),
      schema: code,
    };
  }
  return {
    database: (conn?.database || code || '').trim(),
    schema: hasSchemaLayer(dbType) ? code : '',
  };
}

/** 迁移导入时解析目标 database（达梦/Oracle 固定为连接实例名） */
export function resolveMigrationTargetDatabase(
  conn: ImportConnectionLike | null | undefined,
  exportDatabase: string,
  useExportDatabase: boolean,
): string {
  const dbType = normalizeDbType(conn?.db_type || '');
  if (isOracleLikeDbType(dbType)) {
    return resolveVirtualInstanceName(dbType, conn?.database);
  }
  const connDefault = (conn?.database || '').trim();
  const exportDb = (exportDatabase || '').trim();
  if (useExportDatabase && exportDb) {
    return exportDb;
  }
  return connDefault || exportDb;
}

/** 达梦/Oracle 拉取 Schema 列表不依赖 database 参数 */
export function canLoadImportSchemas(
  dbType?: string,
  database?: string,
): boolean {
  if (isOracleLikeDbType(dbType)) {
    return true;
  }
  return !!(database || '').trim();
}

/** 深拷贝导入数据（避免 structuredClone 无法克隆 Vue Proxy） */
export function cloneImportData<T>(data: T): T {
  return JSON.parse(JSON.stringify(data)) as T;
}

/** 将目标连接与 database 覆盖到导入/预检查请求体 */
export function applyImportTargetSelection<
  T extends FormImportCheckInput | FormImportInput,
>(data: T, target: ImportTargetSelection): T {
  const dbConfig = (target.dbConfig || 'default').trim() || 'default';
  const database = (target.database || '').trim();

  const cloned = cloneImportData(data);
  cloned.db_config = dbConfig;
  cloned.main_table_database = database;

  if (cloned.sub_tables?.length) {
    for (const sub of cloned.sub_tables) {
      sub.table_database = database;
    }
  }

  const formConfig = cloned.form_config as Record<string, any> | undefined;
  const tableConfigs = formConfig?.tableConfigs as
    | Array<Record<string, any>>
    | undefined;
  if (tableConfigs?.length) {
    for (const tc of tableConfigs) {
      if (!tc.meta) {
        tc.meta = {};
      }
      tc.meta.dbName = dbConfig;
      tc.meta.database = database;
      if (target.dbType) {
        tc.meta.dbType = target.dbType;
      }
    }
  }

  return cloned;
}

export function resolveDefaultTargetDatabase(
  dbConfig: string,
  exportDatabase: string | undefined,
  connections: Array<{ db_name: string; database?: string }>,
): string {
  const exportDb = (exportDatabase || '').trim();
  if (exportDb) {
    return exportDb;
  }
  const conn = connections.find((c) => c.db_name === dbConfig);
  return (conn?.database || '').trim();
}

export function resolveImportTargetSelection(
  data: FormImportInput,
  connections: Array<{ db_name: string; database?: string }>,
): ImportTargetSelection {
  const dbConfig = (data.db_config || 'default').trim() || 'default';
  return {
    dbConfig,
    database: resolveDefaultTargetDatabase(
      dbConfig,
      data.main_table_database,
      connections,
    ),
  };
}
