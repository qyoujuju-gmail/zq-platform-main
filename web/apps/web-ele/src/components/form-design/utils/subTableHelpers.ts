import {
  normalizeSelectorModelValue,
  parseListLikeValue,
} from '#/components/zq-form/shared/parseListLikeValue';

/** 子表列是否为「多选展开为多行」（单元格存单个关联 id，不是数组） */
export function isExpandMultipleToRowsField(item?: {
  props?: { expandMultipleToRows?: boolean };
} | null): boolean {
  return !!item?.props?.expandMultipleToRows;
}

/**
 * 是否按多选数组存储。
 * 展开为多行时虽然 UI 多选，落库仍是单值，不能当成数组字段。
 */
export function isMultipleStorageField(item?: {
  type?: string;
  props?: { expandMultipleToRows?: boolean; multiple?: boolean };
} | null): boolean {
  if (!item?.type) return false;
  if (isExpandMultipleToRowsField(item)) return false;
  if (item.type === 'checkbox' || item.type === 'transfer') return true;
  return !!item.props?.multiple;
}

/** 将展开为多行单元格规范为单个 id（兼容历史数组 / JSON 字符串） */
export function coerceExpandMultipleToRowsCellValue(
  val: unknown,
): string | null {
  const normalized = normalizeSelectorModelValue(val, false);
  return typeof normalized === 'string' ? normalized : null;
}

/** 解析子表单元格中的全部 id（标量 / 数组 / JSON 字符串） */
export function collectSubTableCellIds(val: unknown): string[] {
  return parseListLikeValue(val);
}

/** 选择类字段的空值：展开为多行按单值用 null，真正多选用 [] */
export function emptySelectableFieldValue(item?: {
  props?: { expandMultipleToRows?: boolean; multiple?: boolean };
} | null): [] | null {
  if (isExpandMultipleToRowsField(item)) return null;
  return item?.props?.multiple ? [] : null;
}

const EXPAND_ROW_UI_KEYS = ['_id', '_isEditing', '_originalData'] as const;

/**
 * 回显时把「一个单元格里的多个关联 id」拆成多行。
 * 额外行去掉业务主键，保存时作为新增，避免覆盖原行。
 */
export function healExpandMultipleToRowsRows(
  rows: Record<string, any>[],
  children: Array<{
    field?: string;
    props?: { expandMultipleToRows?: boolean };
  }>,
  pkField = 'id',
): Record<string, any>[] {
  const expandFields = children
    .filter((col) => col?.field && isExpandMultipleToRowsField(col))
    .map((col) => String(col.field));
  if (!expandFields.length) return rows;

  const result: Record<string, any>[] = [];
  for (const row of rows) {
    if (!row || typeof row !== 'object') {
      result.push(row);
      continue;
    }

    const extraPairs: Array<{ extraId: string; field: string }> = [];
    for (const field of expandFields) {
      if (row[field] === undefined) continue;
      const ids = [...new Set(collectSubTableCellIds(row[field]))];
      row[field] = ids[0] ?? null;
      for (const extraId of ids.slice(1)) {
        extraPairs.push({ field, extraId });
      }
    }

    result.push(row);

    for (const { field, extraId } of extraPairs) {
      const clone: Record<string, any> = { ...row };
      delete clone[pkField];
      for (const key of EXPAND_ROW_UI_KEYS) {
        delete clone[key];
      }
      clone._id = `${Date.now()}_${Math.random().toString(36).slice(2)}`;
      clone[field] = extraId;
      result.push(clone);
    }
  }
  return result;
}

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

/**
 * 「风险列」：值是算出来 / 由系统维护的列，被同步覆盖会丢计算结果。
 * 设计器下拉里把这类列置灰，旧配置（整表继承）自动跳过它们。（本地补丁 §023）
 */
export function isRiskyAutoFillColumn(col: any, table?: any): boolean {
  const field = col?.field;
  if (typeof field === 'string' && field.startsWith('_')) return true; // _id / _isEditing
  if (['id', 'record_id', 'sort'].includes(field)) return true; // 系统列
  if (col?.props?.enableValueLink) return true; // 值关联（页码等）
  // 子表字段 JS：开关开着但脚本为空（常见于建列时默认打开、尚未写脚本）不算风险
  if (
    col?.props?.enableCustomScript &&
    String(col?.props?.customScript ?? '').trim()
  ) {
    return true;
  }
  if (table?.props?.autoRowsFromField === field) return true; // 按选项自动行的源列
  return false;
}

/**
 * 子表「同步主表字段」名单。（本地补丁 §023）
 * - 新配置：`props.autoFillFields`，字符串数组（同名匹配）
 * - 旧配置兜底：`props.inheritMainFields: true`（整表继承）→ 所有能命中列字段名的
 *   子表列，但跳过风险列。
 * 返回 `{target: 子表列字段, source: 主表字段}`。
 */
export function getAutoFillFields(
  item: any,
): Array<{ target: string; source: string }> {
  const raw = item?.props?.autoFillFields;
  // 只有「新 key 不存在」时才回落旧开关：新 key 存在（哪怕是空数组）就以新 key 为准
  if (!Array.isArray(raw)) {
    if (item?.props?.inheritMainFields) {
      const legacy: any[] = (item?.children || [])
        .filter((c: any) => c?.field && !isRiskyAutoFillColumn(c, item))
        .map((c: any) => c?.field);
      return legacy.map((f: string) => ({ target: f, source: f }));
    }
    return [];
  }
  return raw
    .map((r: any) => (typeof r === 'string' ? { target: r, source: r } : r))
    .filter((m: any) => m && m.target && m.source);
}
