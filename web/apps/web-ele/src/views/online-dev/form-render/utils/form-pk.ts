/**
 * 表单业务行主键读取（支持非 id 单列主键）
 */

export type FormPkMeta = {
  pk_field?: string | null;
  pkField?: string | null;
};

export type FormSubPkSource = {
  sub_tables?: Array<{
    table_name?: string;
    alias?: string;
    pk_field?: string | null;
    pkField?: string | null;
  }> | null;
  form_config?: {
    tableConfigs?: Array<{
      type?: string;
      tableName?: string;
      alias?: string;
      fields?: Array<{ name?: string; isPrimaryKey?: boolean }>;
    }> | null;
  } | null;
} | null;

export function resolveFormPkField(
  meta?: FormPkMeta | null,
  fallback = 'id',
): string {
  const field = (meta?.pk_field || meta?.pkField || '').trim();
  return field || fallback;
}

/** 按子表 table_name / alias / 表单 field 解析子表主键列名 */
export function resolveSubTablePkField(
  meta: FormSubPkSource,
  tableKey: string,
  fallback = 'id',
): string {
  const key = (tableKey || '').trim();
  if (!key) return fallback;

  for (const sub of meta?.sub_tables || []) {
    if (!sub) continue;
    if (sub.table_name === key || sub.alias === key) {
      return resolveFormPkField(sub, fallback);
    }
  }

  for (const cfg of meta?.form_config?.tableConfigs || []) {
    if (!cfg || cfg.type === 'main') continue;
    if (cfg.tableName !== key && cfg.alias !== key) continue;
    const pks = (cfg.fields || [])
      .filter((f) => f?.isPrimaryKey && f?.name)
      .map((f) => String(f.name).trim())
      .filter(Boolean);
    if (pks.length === 1) return pks[0]!;
  }

  return fallback;
}

export function getRowPk(
  row: Record<string, any> | null | undefined,
  pkField: string,
): any {
  if (!row || !pkField) return undefined;
  if (row[pkField] !== undefined && row[pkField] !== null) {
    return row[pkField];
  }
  // 兼容大小写差异
  const lower = pkField.toLowerCase();
  for (const [k, v] of Object.entries(row)) {
    if (k.toLowerCase() === lower) return v;
  }
  return undefined;
}

export function getRowPkString(
  row: Record<string, any> | null | undefined,
  pkField: string,
): string | undefined {
  const val = getRowPk(row, pkField);
  if (val === undefined || val === null || val === '') return undefined;
  return String(val);
}

/** 行 UI key：优先主键，再回退 id/_id，最后随机（用于子表行等） */
export function getRowUiKey(
  row: Record<string, any> | null | undefined,
  pkField?: string,
): string {
  if (pkField) {
    const pk = getRowPkString(row, pkField);
    if (pk !== undefined) return pk;
  }
  if (row?.id !== undefined && row?.id !== null && row.id !== '') {
    return String(row.id);
  }
  if (row?._id !== undefined && row?._id !== null && row._id !== '') {
    return String(row._id);
  }
  return `${Date.now()}_${Math.random()}`;
}
