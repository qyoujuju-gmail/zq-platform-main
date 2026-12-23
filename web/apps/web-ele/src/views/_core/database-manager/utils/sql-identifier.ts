/**
 * SQL 标识符转义（按数据库类型）
 */
function normalizeQuoteDbType(dbType: string): string {
  const db = (dbType || 'postgresql').toLowerCase().trim();
  if (
    db === 'sqlserver' ||
    db === 'mssql' ||
    db === 'sql server' ||
    db === 'azure_sql' ||
    db === 'azuresql' ||
    db === 'azure sql'
  ) {
    return 'sqlserver';
  }
  if (db === 'dm' || db === 'dameng' || db === 'dm8') {
    return 'dameng';
  }
  return db;
}

export function quoteIdentifier(name: string, dbType: string): string {
  const db = normalizeQuoteDbType(dbType);
  if (db === 'mysql') {
    return `\`${name.replace(/`/g, '``')}\``;
  }
  if (db === 'sqlserver') {
    return `[${name.replace(/]/g, ']]')}]`;
  }
  if (db === 'oracle' || db === 'dameng' || db === 'postgresql') {
    return `"${name.replace(/"/g, '""')}"`;
  }
  return `"${name.replace(/"/g, '""')}"`;
}

export function quoteTable(
  schema: string | undefined,
  table: string,
  dbType: string,
): string {
  if (schema) {
    return `${quoteIdentifier(schema, dbType)}.${quoteIdentifier(table, dbType)}`;
  }
  return quoteIdentifier(table, dbType);
}

export function buildDropTableSql(
  schema: string | undefined,
  table: string,
  dbType: string,
): string {
  return `DROP TABLE ${quoteTable(schema, table, dbType)};`;
}
