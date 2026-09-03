/** 子表单允许的最小行数（删除下限；必填时至少 1 行） */
export function getSubTableMinRows(props?: {
  minRows?: number;
  required?: boolean;
}): number {
  const minRows = Math.max(0, Number(props?.minRows) || 0);
  if (props?.required) {
    return Math.max(minRows, 1);
  }
  return minRows;
}

/** 新增表单时子表单的默认初始化行数 */
export function getSubTableInitialRowCount(props?: {
  minRows?: number;
  required?: boolean;
  autoRowsFromField?: string;
}): number {
  if (props?.autoRowsFromField) {
    return 0;
  }
  return getSubTableMinRows(props);
}

export interface SyncSubTableRowsOptions {
  subTableItem: {
    children?: Array<{ field: string; props?: Record<string, any> }>;
  };
  columnField: string;
  options: Array<{ label?: any; value: any; _raw?: any }>;
  rows: any[];
  getColumnDefaultValue: (col: any) => any;
}

/** 子表按选项自动行：写入驱动列的值与选中项缓存 */
export function applyAutoRowColumnValue(
  row: Record<string, any>,
  columnField: string,
  opt: { label?: any; value: any; _raw?: any },
) {
  row[columnField] = opt.value;
  const raw =
    opt._raw ??
    ({
      label: opt.label ?? opt.value,
      value: opt.value,
    } as Record<string, any>);
  row[`${columnField}_selectedItem`] = raw;
  row[`${columnField}_selectedItems`] = [raw];
}

/**
 * 按选项列表同步子表行：每个选项对应一行，驱动列写入 option.value。
 * 已存在相同驱动值的行会保留（含用户填写的其它列）。
 */
export function syncSubTableRowsFromColumnOptions(
  params: SyncSubTableRowsOptions,
): any[] {
  const { subTableItem, columnField, options, rows, getColumnDefaultValue } =
    params;

  const validOptions = options.filter(
    (o) => o.value !== undefined && o.value !== null && o.value !== '',
  );
  if (validOptions.length === 0) {
    return [];
  }

  const existingByValue = new Map<string, any>();
  for (const row of rows) {
    const v = row[columnField];
    if (v !== undefined && v !== null && v !== '') {
      existingByValue.set(String(v), row);
    }
  }

  const syncedRows: any[] = [];
  for (const opt of validOptions) {
    const key = String(opt.value);
    let row = existingByValue.get(key);
    if (!row) {
      row = {
        _id: `${Date.now()}_${Math.random().toString(36).slice(2)}`,
        _isEditing: true,
      };
      subTableItem.children?.forEach((col) => {
        row[col.field] = getColumnDefaultValue(col);
      });
    }
    applyAutoRowColumnValue(row, columnField, opt);
    syncedRows.push(row);
  }

  return syncedRows;
}

/** 子表行是否缺少驱动列自动填充值 */
export function subTableRowsNeedAutoRowSync(
  rows: any[],
  columnField: string,
): boolean {
  if (!rows.length) return true;
  return rows.every((row) => {
    const v = row[columnField];
    return v === undefined || v === null || v === '';
  });
}

/** provide/inject：子表按选项自动行上下文 */
export const SUB_TABLE_AUTO_ROWS_KEY = Symbol('subTableAutoRows');

export interface SubTableAutoRowsContext {
  driverField: string;
  options: Array<{ label?: any; value: any; _raw?: any }>;
}
