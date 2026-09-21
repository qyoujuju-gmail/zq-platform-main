import { mapToDbType } from '#/utils/database-types';
import {
  quoteIdentifier,
  quoteTable,
} from '#/views/_core/database-manager/utils/sql-identifier';

export interface ColumnFieldDefinition {
  name: string;
  type: string;
  length?: number;
  precision?: number;
  scale?: number;
  nullable: boolean;
  default?: string;
  primaryKey: boolean;
  unique: boolean;
  comment?: string;
  /**
   * 该行对应的数据库原列名。只有「从库里读出来的既有列」才有值，新增列为 undefined。
   * 用来把「改名」识别为 RENAME COLUMN，而不是「删一列 + 加一列」。
   */
  originalName?: string;
}

function normalizeDbType(dbType: string): string {
  const db = (dbType || 'postgresql').toLowerCase();
  if (db === 'sql server' || db === 'mssql') {
    return 'sqlserver';
  }
  return db;
}

function escapeSqlString(value: string): string {
  return value.replaceAll("'", "''");
}

function buildTypeDef(field: ColumnFieldDefinition, dbType: string): string {
  const db = normalizeDbType(dbType);
  let typeDef = mapToDbType(field.type, dbType);

  const typesWithLength = [
    'varchar',
    'char',
    'nvarchar',
    'nchar',
    'varbinary',
    'binary',
  ];
  const typesWithPrecision = ['decimal', 'numeric'];
  const mysqlTypesWithPrecision = ['float'];
  const lowerType = field.type.toLowerCase();

  if (
    typesWithLength.includes(lowerType) &&
    field.length &&
    field.length > 0
  ) {
    typeDef += `(${field.length})`;
  } else if (typesWithPrecision.includes(lowerType) && field.precision) {
    typeDef += field.scale
      ? `(${field.precision}, ${field.scale})`
      : `(${field.precision})`;
  } else if (
    db === 'mysql' &&
    mysqlTypesWithPrecision.includes(lowerType) &&
    field.precision
  ) {
    typeDef += field.scale
      ? `(${field.precision}, ${field.scale})`
      : `(${field.precision})`;
  }

  return typeDef;
}

export function buildColumnDefinition(
  field: ColumnFieldDefinition,
  dbType: string,
): string {
  const db = normalizeDbType(dbType);
  const col = quoteIdentifier(field.name, db);
  let def = `${col} ${buildTypeDef(field, dbType)}`;

  if (!field.nullable) {
    def += ' NOT NULL';
  }

  if (field.default) {
    def += ` DEFAULT ${field.default}`;
  }

  if (field.comment && db === 'mysql') {
    def += ` COMMENT '${escapeSqlString(field.comment)}'`;
  }

  return def;
}

function buildSqlServerColumnExtendedProperty(
  tableName: string,
  columnName: string,
  comment: string,
  schema: string,
  isUpdate: boolean,
): string {
  const proc = isUpdate ? 'sp_updateextendedproperty' : 'sp_addextendedproperty';
  return `EXEC ${proc} @name=N'MS_Description', @value=N'${escapeSqlString(comment)}', @level0type=N'SCHEMA', @level0name=N'${escapeSqlString(schema)}', @level1type=N'TABLE', @level1name=N'${escapeSqlString(tableName)}', @level2type=N'COLUMN', @level2name=N'${escapeSqlString(columnName)}';`;
}

function buildSqlServerDropDefaultSql(
  tableRef: string,
  tableName: string,
  columnName: string,
  schema: string,
): string {
  const schemaName = escapeSqlString(schema || 'dbo');
  const table = escapeSqlString(tableName);
  const column = escapeSqlString(columnName);
  return `DECLARE @sql NVARCHAR(MAX);
SELECT @sql = N'ALTER TABLE ${tableRef} DROP CONSTRAINT ' + QUOTENAME(dc.name)
FROM sys.default_constraints dc
INNER JOIN sys.columns col ON dc.parent_object_id = col.object_id AND dc.parent_column_id = col.column_id
INNER JOIN sys.tables tab ON col.object_id = tab.object_id
INNER JOIN sys.schemas sch ON tab.schema_id = sch.schema_id
WHERE sch.name = N'${schemaName}' AND tab.name = N'${table}' AND col.name = N'${column}';
IF @sql IS NOT NULL EXEC sp_executesql @sql;`;
}

function buildSqlServerTableExtendedProperty(
  tableName: string,
  comment: string,
  schema: string,
  isUpdate: boolean,
): string {
  const proc = isUpdate ? 'sp_updateextendedproperty' : 'sp_addextendedproperty';
  return `EXEC ${proc} @name=N'MS_Description', @value=N'${escapeSqlString(comment)}', @level0type=N'SCHEMA', @level0name=N'${escapeSqlString(schema)}', @level1type=N'TABLE', @level1name=N'${escapeSqlString(tableName)}';`;
}

export function buildAddColumnSql(
  tableRef: string,
  field: ColumnFieldDefinition,
  dbType: string,
  options?: { schema?: string; tableName?: string; hadComment?: boolean },
): string[] {
  const db = normalizeDbType(dbType);
  const columnDef = buildColumnDefinition(field, dbType);
  const statements: string[] = [];

  switch (db) {
    case 'mysql': {
      statements.push(`ALTER TABLE ${tableRef} ADD COLUMN ${columnDef};`);
      break;
    }
    case 'sqlserver': {
      statements.push(`ALTER TABLE ${tableRef} ADD ${columnDef};`);
      if (field.comment && options?.tableName) {
        statements.push(
          buildSqlServerColumnExtendedProperty(
            options.tableName,
            field.name,
            field.comment,
            options.schema || 'dbo',
            false,
          ),
        );
      }
      break;
    }
    case 'oracle': {
      statements.push(`ALTER TABLE ${tableRef} ADD (${columnDef});`);
      if (field.comment) {
        statements.push(
          `COMMENT ON COLUMN ${tableRef}.${quoteIdentifier(field.name, db)} IS '${escapeSqlString(field.comment)}';`,
        );
      }
      break;
    }
    case 'postgresql':
    default: {
      statements.push(`ALTER TABLE ${tableRef} ADD COLUMN ${columnDef};`);
      if (field.comment) {
        statements.push(
          `COMMENT ON COLUMN ${tableRef}.${quoteIdentifier(field.name, db)} IS '${escapeSqlString(field.comment)}';`,
        );
      }
      break;
    }
  }

  return statements;
}

export function buildDropColumnSql(
  tableRef: string,
  columnName: string,
  dbType: string,
): string {
  const db = normalizeDbType(dbType);
  return `ALTER TABLE ${tableRef} DROP COLUMN ${quoteIdentifier(columnName, db)};`;
}

export function buildTableCommentAlterSql(
  tableRef: string,
  tableName: string,
  comment: string,
  dbType: string,
  schema?: string,
  hadComment?: boolean,
): string | null {
  const db = normalizeDbType(dbType);
  const escaped = escapeSqlString(comment);

  switch (db) {
    case 'postgresql':
    case 'oracle': {
      return `COMMENT ON TABLE ${tableRef} IS '${escaped}';`;
    }
    case 'mysql': {
      return `ALTER TABLE ${tableRef} COMMENT = '${escaped}';`;
    }
    case 'sqlserver': {
      return buildSqlServerTableExtendedProperty(
        tableName,
        comment,
        schema || 'dbo',
        Boolean(hadComment),
      );
    }
    default: {
      return null;
    }
  }
}

export function buildColumnCommentAlterSql(
  tableRef: string,
  tableName: string,
  field: ColumnFieldDefinition,
  dbType: string,
  schema?: string,
  hadComment?: boolean,
): string[] {
  const db = normalizeDbType(dbType);
  const col = quoteIdentifier(field.name, db);
  const comment = field.comment || '';
  const statements: string[] = [];

  switch (db) {
    case 'postgresql':
    case 'oracle': {
      statements.push(
        `COMMENT ON COLUMN ${tableRef}.${col} IS '${escapeSqlString(comment)}';`,
      );
      break;
    }
    case 'mysql': {
      const columnDef = buildColumnDefinition(field, dbType);
      statements.push(`ALTER TABLE ${tableRef} MODIFY COLUMN ${columnDef};`);
      break;
    }
    case 'sqlserver': {
      statements.push(
        buildSqlServerColumnExtendedProperty(
          tableName,
          field.name,
          comment,
          schema || 'dbo',
          Boolean(hadComment),
        ),
      );
      break;
    }
    default: {
      break;
    }
  }

  return statements;
}

function escapeRegExp(value: string): string {
  return value.replaceAll(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

/** 生成「改列名」语句。用原生 RENAME COLUMN，数据与依赖对象（索引/约束/默认值）都会保留 */
function buildRenameColumnSql(
  tableRef: string,
  tableName: string,
  from: string,
  to: string,
  dbType: string,
  schema?: string,
): string {
  const db = normalizeDbType(dbType);

  if (db === 'sqlserver') {
    const qualified = `${schema ? `${schema}.` : ''}${tableName}.${from}`;
    return `EXEC sp_rename '${escapeSqlString(qualified)}', '${escapeSqlString(to)}', 'COLUMN';`;
  }

  // mysql 需要 8.0+；不用 CHANGE COLUMN，因为它会重写列定义、丢掉未建模的属性
  return `ALTER TABLE ${tableRef} RENAME COLUMN ${quoteIdentifier(from, db)} TO ${quoteIdentifier(to, db)};`;
}

/** 比较两列的「定义」是否一致，忽略仅用于识别的 originalName */
function stripOriginalName(
  field: ColumnFieldDefinition,
): ColumnFieldDefinition {
  const copy: ColumnFieldDefinition = { ...field };
  delete copy.originalName;
  return copy;
}

function sameFieldDefinition(
  left: ColumnFieldDefinition,
  right: ColumnFieldDefinition,
): boolean {
  return (
    JSON.stringify(stripOriginalName(left)) ===
    JSON.stringify(stripOriginalName(right))
  );
}

/**
 * 找出本次编辑里的「改列名」。
 * 判定依据：该行带 originalName（说明是从库里读出来的既有列）、原列名与新列名不同、
 * 原列名确实在原列表中、且新列名没有被别的原列占用。
 */
export function detectColumnRenames(
  originalFields: ColumnFieldDefinition[],
  currentFields: ColumnFieldDefinition[],
): Array<{ from: string; to: string }> {
  const renames: Array<{ from: string; to: string }> = [];

  for (const field of currentFields) {
    const from = field.originalName;
    if (!from || !field.name || from === field.name) continue;
    if (!originalFields.some((f) => f.name === from)) continue;
    if (originalFields.some((f) => f.name === field.name)) continue;
    renames.push({ from, to: field.name });
  }

  return renames;
}

/** 按改名映射重写一串列名（用于索引/约束里存的 columns） */
export function renameColumnsInList(
  columns: string[] | undefined,
  renames: Array<{ from: string; to: string }>,
): string[] | undefined {
  if (!columns?.length || !renames.length) return columns;
  return columns.map((name) => renames.find((r) => r.from === name)?.to ?? name);
}

/**
 * 按改名映射重写文本里的列名（用于约束的 definition 原文，如 CHECK / FOREIGN KEY）。
 * 用整词匹配，避免误伤同前缀的其它标识符。
 */
export function renameColumnsInText(
  text: string | undefined,
  renames: Array<{ from: string; to: string }>,
): string | undefined {
  if (!text || !renames.length) return text;

  let result = text;
  for (const { from, to } of renames) {
    if (!from || from === to) continue;
    const pattern = new RegExp(`(^|[^\\w$])${escapeRegExp(from)}(?![\\w$])`, 'g');
    result = result.replaceAll(pattern, (_match, prefix: string) => prefix + to);
  }
  return result;
}

/**
 * 从生成的 SQL 里提取所有 DROP COLUMN 的列名。
 *
 * 刻意从 SQL 文本反推、不依赖改名判断 —— 这样它是**独立的一道防线**：
 * 即使改名识别有遗漏，执行前也能把「要删掉的列」明确摆给人看。
 */
export function extractDroppedColumns(statements: string[]): string[] {
  const names: string[] = [];
  const pattern =
    /\bDROP\s+COLUMN\s+(?:IF\s+EXISTS\s+)?(?:"([^"]+)"|`([^`]+)`|\[([^\]]+)\]|([A-Za-z_][\w$]*))/gi;

  for (const statement of statements) {
    for (const match of statement.matchAll(pattern)) {
      const name = match[1] ?? match[2] ?? match[3] ?? match[4];
      if (name && !names.includes(name)) names.push(name);
    }
  }

  return names;
}

export function buildFieldAlterSql(
  originalFields: ColumnFieldDefinition[],
  currentFields: ColumnFieldDefinition[],
  tableRef: string,
  tableName: string,
  dbType: string,
  schema?: string,
): string[] {
  const db = normalizeDbType(dbType);
  const statements: string[] = [];
  const colRef = (name: string) => quoteIdentifier(name, db);

  // 先识别「改名」。顺序很关键：DROP → RENAME → ADD，
  // 这样即使新名刚好是本次被删掉的旧名，也能先腾出名字再改。
  const renames = detectColumnRenames(originalFields, currentFields);
  const renamedFrom = new Set(renames.map((r) => r.from));

  // 1) 删除列：原列既没留在当前字段名里，也不是某一行改名的来源
  for (const origField of originalFields) {
    const stillPresent =
      currentFields.some((f) => f.name === origField.name) ||
      renamedFrom.has(origField.name);
    if (!stillPresent) {
      statements.push(buildDropColumnSql(tableRef, origField.name, dbType));
    }
  }

  // 2) 改名列：用原生 RENAME COLUMN，保留数据与依赖对象
  for (const r of renames) {
    statements.push(
      buildRenameColumnSql(tableRef, tableName, r.from, r.to, dbType, schema),
    );
  }

  // 3) 新增列：当前列既不在原列表中，也不是由某个原列改名而来
  for (const field of currentFields) {
    const existed = originalFields.some(
      (f) => f.name === (field.originalName ?? field.name),
    );
    if (!existed) {
      statements.push(
        ...buildAddColumnSql(tableRef, field, dbType, {
          schema,
          tableName,
        }),
      );
    }
  }

  for (const field of currentFields) {
    // 改过名的列要按「原列名」找回它原来的定义，否则比对不上、本分支会被静默跳过
    const origField = originalFields.find(
      (f) => f.name === (field.originalName ?? field.name),
    );
    if (!origField || sameFieldDefinition(field, origField)) {
      continue;
    }

    const col = colRef(field.name);
    const typeDef = buildTypeDef(field, dbType);
    const origTypeDef = buildTypeDef(origField, dbType);

    if (db === 'postgresql') {
      const typeChanged =
        field.type !== origField.type ||
        field.length !== origField.length ||
        field.precision !== origField.precision ||
        field.scale !== origField.scale;

      if (typeChanged) {
        statements.push(
          `ALTER TABLE ${tableRef} ALTER COLUMN ${col} TYPE ${typeDef} USING ${col}::${typeDef};`,
        );
      }
      if (field.nullable !== origField.nullable) {
        statements.push(
          `ALTER TABLE ${tableRef} ALTER COLUMN ${col} ${field.nullable ? 'DROP NOT NULL' : 'SET NOT NULL'};`,
        );
      }
      if (field.default !== origField.default) {
        if (field.default) {
          statements.push(
            `ALTER TABLE ${tableRef} ALTER COLUMN ${col} SET DEFAULT ${field.default};`,
          );
        } else {
          statements.push(
            `ALTER TABLE ${tableRef} ALTER COLUMN ${col} DROP DEFAULT;`,
          );
        }
      }
      if (field.unique !== origField.unique) {
        if (field.unique) {
          statements.push(
            `ALTER TABLE ${tableRef} ADD CONSTRAINT ${colRef(`${tableName}_${field.name}_key`)} UNIQUE (${col});`,
          );
        } else {
          statements.push(
            `ALTER TABLE ${tableRef} DROP CONSTRAINT IF EXISTS ${colRef(`${tableName}_${field.name}_key`)};`,
          );
        }
      }
      if (field.primaryKey !== origField.primaryKey) {
        if (field.primaryKey) {
          statements.push(
            `ALTER TABLE ${tableRef} ADD PRIMARY KEY (${col});`,
          );
        } else {
          statements.push(
            `ALTER TABLE ${tableRef} DROP CONSTRAINT IF EXISTS ${colRef(`${tableName}_pkey`)};`,
          );
        }
      }
      if (field.comment !== origField.comment) {
        statements.push(
          ...buildColumnCommentAlterSql(
            tableRef,
            tableName,
            field,
            dbType,
            schema,
            Boolean(origField.comment),
          ),
        );
      }
    } else if (db === 'mysql') {
      statements.push(
        `ALTER TABLE ${tableRef} MODIFY COLUMN ${buildColumnDefinition(field, dbType)};`,
      );

      if (field.unique !== origField.unique) {
        if (field.unique) {
          statements.push(
            `ALTER TABLE ${tableRef} ADD UNIQUE INDEX ${colRef(`${tableName}_${field.name}_key`)} (${col});`,
          );
        } else {
          statements.push(
            `ALTER TABLE ${tableRef} DROP INDEX IF EXISTS ${colRef(`${tableName}_${field.name}_key`)};`,
          );
        }
      }
      if (field.primaryKey !== origField.primaryKey) {
        if (field.primaryKey) {
          statements.push(`ALTER TABLE ${tableRef} ADD PRIMARY KEY (${col});`);
        } else {
          statements.push(`ALTER TABLE ${tableRef} DROP PRIMARY KEY;`);
        }
      }
    } else if (db === 'sqlserver') {
      if (typeDef !== origTypeDef) {
        let alterDef = `${col} ${typeDef}`;
        alterDef += field.nullable ? ' NULL' : ' NOT NULL';
        statements.push(`ALTER TABLE ${tableRef} ALTER COLUMN ${alterDef};`);
      } else if (field.nullable !== origField.nullable) {
        let alterDef = `${col} ${typeDef}`;
        alterDef += field.nullable ? ' NULL' : ' NOT NULL';
        statements.push(`ALTER TABLE ${tableRef} ALTER COLUMN ${alterDef};`);
      }

      if (field.default !== origField.default) {
        if (field.default) {
          statements.push(
            `ALTER TABLE ${tableRef} ADD DEFAULT ${field.default} FOR ${col};`,
          );
        } else if (origField.default) {
          statements.push(
            buildSqlServerDropDefaultSql(
              tableRef,
              tableName,
              field.name,
              schema || 'dbo',
            ),
          );
        }
      }

      if (field.comment !== origField.comment) {
        statements.push(
          ...buildColumnCommentAlterSql(
            tableRef,
            tableName,
            field,
            dbType,
            schema,
            Boolean(origField.comment),
          ),
        );
      }

      if (field.unique !== origField.unique) {
        if (field.unique) {
          statements.push(
            `ALTER TABLE ${tableRef} ADD CONSTRAINT ${colRef(`${tableName}_${field.name}_key`)} UNIQUE (${col});`,
          );
        } else {
          statements.push(
            `ALTER TABLE ${tableRef} DROP CONSTRAINT ${colRef(`${tableName}_${field.name}_key`)};`,
          );
        }
      }
      if (field.primaryKey !== origField.primaryKey) {
        if (field.primaryKey) {
          statements.push(`ALTER TABLE ${tableRef} ADD PRIMARY KEY (${col});`);
        } else {
          statements.push(
            `ALTER TABLE ${tableRef} DROP CONSTRAINT ${colRef(`${tableName}_pkey`)};`,
          );
        }
      }
    } else if (db === 'oracle') {
      const structureChanged =
        typeDef !== origTypeDef ||
        field.nullable !== origField.nullable ||
        field.default !== origField.default;

      if (structureChanged) {
        let modifyDef = `${col} ${typeDef}`;
        modifyDef += field.nullable ? ' NULL' : ' NOT NULL';
        if (field.default !== origField.default) {
          modifyDef += field.default
            ? ` DEFAULT ${field.default}`
            : ' DEFAULT NULL';
        }
        statements.push(`ALTER TABLE ${tableRef} MODIFY (${modifyDef});`);
      }

      if (field.comment !== origField.comment) {
        statements.push(
          ...buildColumnCommentAlterSql(
            tableRef,
            tableName,
            field,
            dbType,
            schema,
            Boolean(origField.comment),
          ),
        );
      }

      if (field.unique !== origField.unique) {
        if (field.unique) {
          statements.push(
            `ALTER TABLE ${tableRef} ADD CONSTRAINT ${colRef(`${tableName}_${field.name}_key`)} UNIQUE (${col});`,
          );
        } else {
          statements.push(
            `ALTER TABLE ${tableRef} DROP CONSTRAINT ${colRef(`${tableName}_${field.name}_key`)};`,
          );
        }
      }
      if (field.primaryKey !== origField.primaryKey) {
        if (field.primaryKey) {
          statements.push(`ALTER TABLE ${tableRef} ADD PRIMARY KEY (${col});`);
        } else {
          statements.push(
            `ALTER TABLE ${tableRef} DROP CONSTRAINT ${colRef(`${tableName}_pk`)};`,
          );
        }
      }
    }
  }

  return statements;
}

/** 建表后追加表/列注释 SQL */
export function buildCreateTableCommentSql(
  tableName: string,
  schema: string | undefined,
  dbType: string,
  tableComment: string,
  fields: ColumnFieldDefinition[],
): string[] {
  const db = normalizeDbType(dbType);
  const tableRef = quoteTable(schema, tableName, db);
  const statements: string[] = [];

  if (tableComment) {
    switch (db) {
      case 'postgresql':
      case 'oracle': {
        statements.push(
          `COMMENT ON TABLE ${tableRef} IS '${escapeSqlString(tableComment)}';`,
        );
        break;
      }
      case 'mysql': {
        statements.push(
          `ALTER TABLE ${tableRef} COMMENT = '${escapeSqlString(tableComment)}';`,
        );
        break;
      }
      case 'sqlserver': {
        statements.push(
          buildSqlServerTableExtendedProperty(
            tableName,
            tableComment,
            schema || 'dbo',
            false,
          ),
        );
        break;
      }
      default: {
        break;
      }
    }
  }

  for (const field of fields) {
    if (!field.comment) {
      continue;
    }
    switch (db) {
      case 'postgresql':
      case 'oracle': {
        statements.push(
          `COMMENT ON COLUMN ${tableRef}.${quoteIdentifier(field.name, db)} IS '${escapeSqlString(field.comment)}';`,
        );
        break;
      }
      case 'sqlserver': {
        statements.push(
          buildSqlServerColumnExtendedProperty(
            tableName,
            field.name,
            field.comment,
            schema || 'dbo',
            false,
          ),
        );
        break;
      }
      default: {
        break;
      }
    }
  }

  return statements;
}
