/** 数据库管理器：按库类型判断 UI/操作能力 */

export function normalizeDbType(dbType?: string): string {
  const type = (dbType || '').toLowerCase().trim();
  if (type === 'mssql' || type === 'sql server') {
    return 'sqlserver';
  }
  if (type === 'postgres' || type === 'psql') {
    return 'postgresql';
  }
  return type;
}

export function hasSchemaLayer(dbType?: string): boolean {
  const type = normalizeDbType(dbType);
  return type === 'postgresql' || type === 'sqlserver' || type === 'oracle';
}

/** 支持创建 / 删除 Schema（PG、SQL Server） */
export function supportsSchemaOps(dbType?: string): boolean {
  const type = normalizeDbType(dbType);
  return type === 'postgresql' || type === 'sqlserver';
}

/** 支持重命名 Database（PG、SQL Server） */
export function supportsDatabaseRename(dbType?: string): boolean {
  const type = normalizeDbType(dbType);
  return type === 'postgresql' || type === 'sqlserver';
}

/** 支持删除 Database（Oracle 为虚拟库，不支持） */
export function supportsDatabaseDrop(dbType?: string): boolean {
  return normalizeDbType(dbType) !== 'oracle';
}

/** 支持创建 Database（Oracle 不支持） */
export function supportsDatabaseCreate(dbType?: string): boolean {
  return normalizeDbType(dbType) !== 'oracle';
}

/** 支持重命名 Schema（仅 PostgreSQL） */
export function supportsSchemaRename(dbType?: string): boolean {
  return normalizeDbType(dbType) === 'postgresql';
}

/** 支持删除 Schema（PG、SQL Server） */
export function supportsSchemaDrop(dbType?: string): boolean {
  const type = normalizeDbType(dbType);
  return type === 'postgresql' || type === 'sqlserver';
}
