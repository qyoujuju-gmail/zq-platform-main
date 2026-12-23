import {
  quoteIdentifier,
  quoteTable,
} from '#/views/_core/database-manager/utils/sql-identifier';

export function normalizeManagerDbType(dbType: string): string {
  const db = (dbType || 'postgresql').toLowerCase().trim();
  if (
    db === 'sql server' ||
    db === 'mssql' ||
    db === 'azure_sql' ||
    db === 'azuresql' ||
    db === 'azure sql'
  ) {
    return 'sqlserver';
  }
  if (db === 'postgres' || db === 'psql') {
    return 'postgresql';
  }
  if (db === 'dm' || db === 'dameng' || db === 'dm8') {
    return 'dameng';
  }
  return db;
}

/** 表重命名 DDL（达梦/Oracle 使用 RENAME TO，仅新表名不带 schema） */
export function buildTableRenameSql(
  oldName: string,
  newName: string,
  dbType: string,
  schema?: string,
): string {
  const db = normalizeManagerDbType(dbType);
  const oldRef = quoteTable(schema, oldName, db);

  switch (db) {
    case 'mysql': {
      return `RENAME TABLE ${oldRef} TO ${quoteTable(schema, newName, db)};`;
    }
    case 'sqlserver': {
      const qualified = schema ? `${schema}.${oldName}` : oldName;
      return `EXEC sp_rename '${qualified}', '${newName}';`;
    }
    case 'oracle':
    case 'dameng':
    case 'postgresql':
    default: {
      return `ALTER TABLE ${oldRef} RENAME TO ${quoteIdentifier(newName, db)};`;
    }
  }
}

/** 列重命名 DDL（达梦/Oracle: RENAME COLUMN） */
export function buildRenameColumnSql(
  tableRef: string,
  oldName: string,
  newName: string,
  dbType: string,
): string | null {
  const db = normalizeManagerDbType(dbType);
  const oldCol = quoteIdentifier(oldName, db);
  const newCol = quoteIdentifier(newName, db);

  switch (db) {
    case 'postgresql':
    case 'oracle':
    case 'dameng': {
      return `ALTER TABLE ${tableRef} RENAME COLUMN ${oldCol} TO ${newCol};`;
    }
    case 'mysql': {
      return null;
    }
    case 'sqlserver': {
      return `EXEC sp_rename '${tableRef}.${oldName}', '${newName}', 'COLUMN';`;
    }
    default: {
      return null;
    }
  }
}
