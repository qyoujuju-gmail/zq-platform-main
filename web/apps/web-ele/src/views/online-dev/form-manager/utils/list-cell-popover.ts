/**
 * 列表单元格数据源 Popover：结果解析、字段探测与参数就绪判断
 *
 * 平台数据源常见 execute 返回：
 * - list:        Record[] 数组
 * - paged:       { items, total, page, page_size }
 * - object:      单条 Record | null
 * - value:       标量
 * - tree:        树节点数组（含 children）
 * - chart-table: { header?: string[], dataset: string[][] } 滚动表格
 */
import { extractListRows } from '#/components/form-design/utils/table-selector-field-probe';
import type { DataSourceParamConfig } from '#/components/form-design/store/formDesignStore';

export type PopoverResultKind =
  | 'list'
  | 'paged'
  | 'object'
  | 'value'
  | 'tree'
  | 'chart-table'
  | 'unknown';

export interface PopoverFieldOption {
  field: string;
  label: string;
}

export interface PopoverParsedResult {
  kind: PopoverResultKind;
  rows: Record<string, any>[];
  /** chart-table / field_mapping 推断的字段目录 */
  fields: PopoverFieldOption[];
  /** value 类型的标量 */
  scalar?: string | number | boolean | null;
  total?: number;
}

const META_KEYS = new Set([
  'total',
  'page',
  'pageSize',
  'page_size',
  'limited',
  'items',
  'list',
  'records',
  'rows',
  'data',
  'header',
  'dataset',
  'children',
]);

function isPlainObject(value: unknown): value is Record<string, any> {
  return !!value && typeof value === 'object' && !Array.isArray(value);
}

function applyFieldMapping(
  fields: PopoverFieldOption[],
  fieldMapping?: Record<string, string> | null,
): PopoverFieldOption[] {
  if (!fieldMapping || !Object.keys(fieldMapping).length) {
    return fields;
  }
  const map = new Map(fields.map((item) => [item.field, { ...item }]));
  for (const [field, label] of Object.entries(fieldMapping)) {
    const key = String(field || '').trim();
    if (!key) continue;
    const existing = map.get(key);
    if (existing) {
      if (label) existing.label = String(label);
    } else {
      map.set(key, { field: key, label: String(label || key) });
    }
  }
  return Array.from(map.values()).sort((a, b) =>
    a.field.localeCompare(b.field),
  );
}

function inferFieldsFromRows(
  rows: Record<string, any>[],
  fieldMapping?: Record<string, string> | null,
): PopoverFieldOption[] {
  const keys = new Set<string>();
  for (const row of rows.slice(0, 10)) {
    if (!isPlainObject(row)) continue;
    Object.keys(row).forEach((key) => {
      if (!META_KEYS.has(key)) keys.add(key);
    });
  }
  const fields = Array.from(keys)
    .sort((a, b) => a.localeCompare(b))
    .map((field) => ({
      field,
      label: fieldMapping?.[field] || field,
    }));
  return applyFieldMapping(fields, fieldMapping);
}

function convertChartTable(response: Record<string, any>): {
  rows: Record<string, any>[];
  fields: PopoverFieldOption[];
} {
  const dataset = Array.isArray(response.dataset) ? response.dataset : [];
  const rawHeader = Array.isArray(response.header) ? response.header : [];
  const colCount = Math.max(
    rawHeader.length,
    ...dataset.map((row: unknown) => (Array.isArray(row) ? row.length : 0)),
    0,
  );

  const fields: PopoverFieldOption[] = [];
  for (let i = 0; i < colCount; i++) {
    const header = rawHeader[i];
    const label =
      header !== undefined && header !== null && String(header).trim()
        ? String(header).trim()
        : `col_${i}`;
    // 字段名优先用表头；重复表头加后缀保证唯一
    let field = label;
    let dup = 1;
    while (fields.some((f) => f.field === field)) {
      field = `${label}_${dup++}`;
    }
    fields.push({ field, label });
  }

  const rows = dataset
    .filter((row: unknown) => Array.isArray(row))
    .map((row: any[]) => {
      const obj: Record<string, any> = {};
      fields.forEach((f, index) => {
        obj[f.field] = row[index] ?? '';
      });
      return obj;
    });

  return { rows, fields };
}

function flattenTreeRows(
  nodes: unknown,
  childrenField = 'children',
): Record<string, any>[] {
  const result: Record<string, any>[] = [];
  const walk = (list: unknown) => {
    if (!Array.isArray(list)) return;
    for (const node of list) {
      if (!isPlainObject(node)) continue;
      const rest: Record<string, any> = { ...node };
      const children = rest[childrenField];
      delete rest[childrenField];
      result.push(rest);
      if (Array.isArray(children) && children.length) {
        walk(children);
      }
    }
  };
  walk(nodes);
  return result;
}

function looksLikeChartTable(response: Record<string, any>): boolean {
  if (!Array.isArray(response.dataset)) return false;
  // header 存在，或 dataset 行为二维数组（滚动表格协议）
  if (Array.isArray(response.header)) return true;
  if (response.dataset.length === 0) return true;
  return response.dataset.some((row) => Array.isArray(row));
}

function looksLikePaged(response: Record<string, any>): boolean {
  return (
    Array.isArray(response.items) ||
    (typeof response.total === 'number' &&
      (Array.isArray(response.list) ||
        Array.isArray(response.records) ||
        Array.isArray(response.rows) ||
        Array.isArray(response.data)))
  );
}

/**
 * 解包 execute API 外壳：后端返回 { data: <payload> }，
 * requestClient responseReturn=body 时需剥掉一层。
 */
export function unwrapPopoverExecutePayload(raw: unknown): unknown {
  if (raw == null || typeof raw !== 'object' || Array.isArray(raw)) {
    return raw;
  }
  const obj = raw as Record<string, any>;
  if (!('data' in obj) || obj.data === undefined) {
    return raw;
  }
  // 若自身已是 paged/chart-table，不要误剥业务字段
  if (looksLikePaged(obj) || looksLikeChartTable(obj)) {
    return raw;
  }
  const keys = Object.keys(obj);
  const isEnvelope =
    (keys.length === 1 && keys[0] === 'data') ||
    (keys.includes('data') &&
      keys.every((k) =>
        ['data', 'code', 'message', 'msg', 'success', 'total', 'limited'].includes(
          k,
        ),
      ));
  if (!isEnvelope) {
    return raw;
  }
  return obj.data;
}

/**
 * 解析数据源 execute 结果为统一行结构
 * @param preferredKind 设计态已知的 result_type，用于优先走对应分支
 */
export function parsePopoverExecuteResult(
  response: unknown,
  options?: {
    preferredKind?: string | null;
    fieldMapping?: Record<string, string> | null;
  },
): PopoverParsedResult {
  const preferred = String(options?.preferredKind || '').trim();
  const fieldMapping = options?.fieldMapping || null;
  const payload = unwrapPopoverExecutePayload(response);

  // null：仅 value（或无 preferred）视为标量空值；object 空结果返回空行
  if (payload === null) {
    if (preferred === 'object') {
      return { kind: 'object', rows: [], fields: [] };
    }
    if (!preferred || preferred === 'value') {
      return { kind: 'value', rows: [], fields: [], scalar: null };
    }
    return { kind: 'unknown', rows: [], fields: [] };
  }

  // preferred=object：整对象作单行，优先于 paged/list 结构启发式
  if (preferred === 'object' && isPlainObject(payload)) {
    const rows = [payload];
    return {
      kind: 'object',
      rows,
      fields: inferFieldsFromRows(rows, fieldMapping),
    };
  }

  // value：标量
  if (
    preferred === 'value' ||
    typeof payload === 'string' ||
    typeof payload === 'number' ||
    typeof payload === 'boolean'
  ) {
    if (
      typeof payload === 'string' ||
      typeof payload === 'number' ||
      typeof payload === 'boolean'
    ) {
      return {
        kind: 'value',
        rows: [],
        fields: [],
        scalar: payload,
      };
    }
    // preferred=value 但实际非标量：继续按结构解析
  }

  // chart-table：{ header?, dataset }
  if (
    preferred === 'chart-table' ||
    (isPlainObject(payload) && looksLikeChartTable(payload))
  ) {
    if (isPlainObject(payload) && looksLikeChartTable(payload)) {
      const converted = convertChartTable(payload);
      // 保持列顺序；有 mapping 时只改 label，不重排
      const fields =
        fieldMapping && Object.keys(fieldMapping).length
          ? converted.fields.map((f) => ({
              ...f,
              label: fieldMapping[f.field] || f.label,
            }))
          : converted.fields;
      return {
        kind: 'chart-table',
        rows: converted.rows,
        fields,
      };
    }
  }

  // paged：{ items, total, page, page_size }
  // preferred 已明确为 list/tree/object/value/chart-table 时不做结构误判
  const skipPagedHeuristic =
    preferred === 'list' ||
    preferred === 'tree' ||
    preferred === 'object' ||
    preferred === 'value' ||
    preferred === 'chart-table';
  if (
    preferred === 'paged' ||
    (!skipPagedHeuristic &&
      isPlainObject(payload) &&
      looksLikePaged(payload))
  ) {
    if (isPlainObject(payload)) {
      const rows = extractListRows(payload);
      return {
        kind: 'paged',
        rows,
        fields: inferFieldsFromRows(rows, fieldMapping),
        total:
          typeof payload.total === 'number' ? payload.total : rows.length,
      };
    }
  }

  // tree
  if (preferred === 'tree' && Array.isArray(payload)) {
    const rows = flattenTreeRows(payload);
    return {
      kind: 'tree',
      rows,
      fields: inferFieldsFromRows(rows, fieldMapping),
    };
  }

  // list：数组
  if (preferred === 'list' || Array.isArray(payload)) {
    if (Array.isArray(payload)) {
      // 树形数组也可能是 list 分支误标，若节点含 children 则展平
      const hasChildren = payload.some(
        (item) => isPlainObject(item) && Array.isArray(item.children),
      );
      const rows = hasChildren
        ? flattenTreeRows(payload)
        : extractListRows(payload);
      return {
        kind: hasChildren ? 'tree' : 'list',
        rows,
        fields: inferFieldsFromRows(rows, fieldMapping),
      };
    }
  }

  // object：单对象（无 preferred 时）
  if (isPlainObject(payload)) {
    // 仅「纯列表包装壳」才当列表
    const ownKeys = Object.keys(payload);
    const nestedList = extractListRows(payload);
    const looksLikePureListWrapper =
      nestedList.length > 0 &&
      ownKeys.every((k) => META_KEYS.has(k)) &&
      (Array.isArray(payload.items) ||
        Array.isArray(payload.list) ||
        Array.isArray(payload.records) ||
        Array.isArray(payload.rows) ||
        Array.isArray(payload.data));
    if (looksLikePureListWrapper) {
      return {
        kind: 'paged',
        rows: nestedList,
        fields: inferFieldsFromRows(nestedList, fieldMapping),
        total:
          typeof payload.total === 'number'
            ? payload.total
            : nestedList.length,
      };
    }

    const nested = payload.result ?? payload.record;
    if (isPlainObject(nested) && !Array.isArray(nested)) {
      const rows = [nested];
      return {
        kind: 'object',
        rows,
        fields: inferFieldsFromRows(rows, fieldMapping),
      };
    }

    if (ownKeys.length > 0) {
      const rows = [payload];
      return {
        kind: 'object',
        rows,
        fields: inferFieldsFromRows(rows, fieldMapping),
      };
    }
  }

  // fallback
  const rows = extractListRows(payload);
  if (rows.length > 0) {
    return {
      kind: 'list',
      rows,
      fields: inferFieldsFromRows(rows, fieldMapping),
    };
  }

  return { kind: 'unknown', rows: [], fields: [] };
}

/** @deprecated 使用 parsePopoverExecuteResult；保留兼容 */
export function extractPopoverDataRows(
  response: unknown,
): Record<string, any>[] {
  return parsePopoverExecuteResult(response).rows;
}

export function inferPopoverDisplayMode(
  parsed: PopoverParsedResult,
  configured?: 'auto' | 'descriptions' | 'table',
): 'descriptions' | 'table' | 'value' {
  // value 结果强制纯文本，避免历史配置的 table/descriptions 导致空白
  if (parsed.kind === 'value') return 'value';
  if (configured === 'descriptions' || configured === 'table') {
    return configured;
  }
  if (parsed.rows.length <= 1) return 'descriptions';
  return 'table';
}

/**
 * Popover 参数就绪：校验必填 field / fixed 参数。
 */
export function arePopoverFieldDepsReady(
  params: DataSourceParamConfig[] | undefined,
  rowData: Record<string, any>,
): boolean {
  for (const p of params || []) {
    if (!p.required) continue;
    if (p.valueSource === 'field') {
      if (!p.sourceField) return false;
      const val = rowData[p.sourceField];
      if (val === undefined || val === null || val === '') return false;
      continue;
    }
    // fixed：fixedValue / default 都空则未就绪
    const fixed = p.fixedValue;
    const fallback = p.default;
    const hasFixed = fixed !== undefined && fixed !== null && fixed !== '';
    const hasDefault =
      fallback !== undefined && fallback !== null && fallback !== '';
    if (!hasFixed && !hasDefault) return false;
  }
  return true;
}
