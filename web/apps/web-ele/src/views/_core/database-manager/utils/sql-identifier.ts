/**
 * SQL 标识符转义（按数据库类型）
 */
export function quoteIdentifier(name: string, dbType: string): string {
  const db = (dbType || 'postgresql').toLowerCase();
  if (db === 'mysql') {
    return `\`${name.replace(/`/g, '``')}\``;
  }
  if (db === 'sqlserver' || db === 'mssql') {
    return `[${name.replace(/]/g, ']]')}]`;
  }
  if (db === 'oracle' || db === 'postgresql') {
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
