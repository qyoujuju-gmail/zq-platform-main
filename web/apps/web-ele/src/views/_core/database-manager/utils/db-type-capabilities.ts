/** 数据库管理器：按库类型判断 UI/操作能力 */

export function normalizeDbType(dbType?: string): string {
  const type = (dbType || '').toLowerCase().trim();
  if (
    type === 'mssql' ||
    type === 'sql server' ||
    type === 'azure_sql' ||
    type === 'azuresql' ||
    type === 'azure sql'
  ) {
    return 'sqlserver';
  }
  if (type === 'postgres' || type === 'psql') {
    return 'postgresql';
  }
  if (type === 'dm' || type === 'dameng' || type === 'dm8') {
    return 'dameng';
  }
  return type;
}

/** 支持在 UI 中选择 Database/Catalog（Oracle/达梦 为单实例，不展示库选择） */
export function supportsDatabaseCatalog(dbType?: string): boolean {
  const type = normalizeDbType(dbType);
  return type === 'postgresql' || type === 'mysql' || type === 'sqlserver';
}

export function hasSchemaLayer(dbType?: string): boolean {
  const type = normalizeDbType(dbType);
  return type === 'postgresql' || type === 'sqlserver' || type === 'oracle' || type === 'dameng';
}

/** 支持创建 / 删除 Schema（PG、SQL Server、达梦） */
export function supportsSchemaOps(dbType?: string): boolean {
  const type = normalizeDbType(dbType);
  return type === 'postgresql' || type === 'sqlserver' || type === 'dameng';
}

/** 支持重命名 Database（PG、SQL Server） */
export function supportsDatabaseRename(dbType?: string): boolean {
  const type = normalizeDbType(dbType);
  return type === 'postgresql' || type === 'sqlserver';
}

/** 支持删除 Database（Oracle/达梦 为虚拟库，不支持） */
export function supportsDatabaseDrop(dbType?: string): boolean {
  const type = normalizeDbType(dbType);
  return type !== 'oracle' && type !== 'dameng';
}

/** 达梦与 Oracle 在 DML/DDL 语法上接近 */
export function isOracleLikeDbType(dbType?: string): boolean {
  const type = normalizeDbType(dbType);
  return type === 'oracle' || type === 'dameng';
}

/** 支持创建 Database（Oracle/达梦 为单实例，不支持多库创建） */
export function supportsDatabaseCreate(dbType?: string): boolean {
  const type = normalizeDbType(dbType);
  return type !== 'oracle' && type !== 'dameng';
}

/** 支持重命名 Schema（仅 PostgreSQL） */
export function supportsSchemaRename(dbType?: string): boolean {
  return normalizeDbType(dbType) === 'postgresql';
}

/** 支持删除 Schema（PG、SQL Server、达梦） */
export function supportsSchemaDrop(dbType?: string): boolean {
  const type = normalizeDbType(dbType);
  return type === 'postgresql' || type === 'sqlserver' || type === 'dameng';
}
