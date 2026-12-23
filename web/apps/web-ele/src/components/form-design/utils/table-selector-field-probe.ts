import type { DataSourceParamConfig } from '../store/formDesignStore';

export interface TableSelectorFieldOption {
  field: string;
  label: string;
}

/** 设计态构建数据源参数（仅固定值与默认值，不含表单字段绑定） */
export function buildDesignTimeDataSourceParams(
  params?: DataSourceParamConfig[],
): Record<string, any> {
  const result: Record<string, any> = {};
  for (const param of params ?? []) {
    if (
      param.valueSource === 'fixed' &&
      param.fixedValue !== undefined &&
      param.fixedValue !== ''
    ) {
      result[param.name] = param.fixedValue;
      continue;
    }
    if (param.default !== undefined && param.default !== '') {
      result[param.name] = param.default;
    }
  }
  return result;
}

/**
 * 设计态「探测字段」参数：在固定/默认值之外，为行字段绑定补占位值，
 * 避免必填参数缺失导致 execute 直接 400。
 *
 * @param sampleOverrides 可选探测样例值（优先于占位符，用于行字段绑定）
 */
export function buildProbeDataSourceParams(
  params?: DataSourceParamConfig[],
  sampleOverrides?: Record<string, any> | null,
): Record<string, any> {
  const result = buildDesignTimeDataSourceParams(params);
  const samples = sampleOverrides || {};
  for (const param of params ?? []) {
    if (!param?.name || result[param.name] !== undefined) continue;
    if (param.valueSource !== 'field') continue;

    const sample = samples[param.name];
    if (sample !== undefined && sample !== null && sample !== '') {
      result[param.name] = sample;
      continue;
    }

    if (param.default !== undefined && param.default !== '') {
      result[param.name] = param.default;
      continue;
    }
    if (!param.required) continue;

    const type = String(param.type || 'string').toLowerCase();
    if (type === 'number' || type === 'integer' || type === 'float') {
      result[param.name] = 0;
    } else if (type === 'boolean') {
      result[param.name] = true;
    } else {
      // 占位：保证必填校验通过；无匹配行时需靠 SQL/field_mapping 回退
      result[param.name] = '__probe__';
    }
  }
  return result;
}

/**
 * 从 SQL SELECT 列表粗略提取字段名（显式列；SELECT * 无法推断）
 */
export function extractFieldsFromSqlSelect(
  sql?: string | null,
): TableSelectorFieldOption[] {
  const text = String(sql || '')
    .replace(/\/\*[\s\S]*?\*\//g, ' ')
    .replace(/--[^\n]*/g, ' ')
    .trim();
  if (!text) return [];

  const match = text.match(/\bselect\b\s+([\s\S]+?)\s+\bfrom\b/i);
  if (!match?.[1]) return [];
  const selectList = match[1].trim();
  if (!selectList || selectList === '*' || /^\*\s*,/i.test(selectList)) {
    return [];
  }

  const parts: string[] = [];
  let current = '';
  let depth = 0;
  for (const ch of selectList) {
    if (ch === '(') depth += 1;
    if (ch === ')') depth = Math.max(0, depth - 1);
    if (ch === ',' && depth === 0) {
      if (current.trim()) parts.push(current.trim());
      current = '';
      continue;
    }
    current += ch;
  }
  if (current.trim()) parts.push(current.trim());

  const fields: TableSelectorFieldOption[] = [];
  const seen = new Set<string>();
  for (const part of parts) {
    if (!part || part === '*') continue;
    // alias: expr AS name / expr name
    const asMatch = part.match(/\bas\s+([`"'\[\]]?)([\w$]+)\1\s*$/i);
    let name = '';
    if (asMatch?.[2]) {
      name = asMatch[2];
    } else {
      const tokens = part.trim().split(/\s+/);
      if (tokens.length >= 2 && !/[()]/.test(tokens[tokens.length - 1] || '')) {
        const last = tokens[tokens.length - 1] || '';
        if (/^[`"'\[]?[\w$]+[`"'\]]?$/.test(last) && !/^(asc|desc)$/i.test(last)) {
          name = last.replace(/^[`"'\[]|[`"'\]]$/g, '');
        }
      }
      if (!name) {
        const simple = part.match(/(?:^|[.\s])([`"'\[]?)([\w$]+)\1\s*$/);
        name = simple?.[2] || '';
      }
    }
    name = String(name || '').trim();
    if (!name || seen.has(name) || name === '*') continue;
    seen.add(name);
    fields.push({ field: name, label: name });
  }
  return fields;
}

/** 从数据源 / API 响应中提取列表行 */
export function extractListRows(response: unknown): Record<string, any>[] {
  if (Array.isArray(response)) {
    return response.filter(
      (item) => item && typeof item === 'object' && !Array.isArray(item),
    );
  }
  if (response && typeof response === 'object') {
    const obj = response as Record<string, any>;
    const nested = obj.items ?? obj.list ?? obj.data ?? obj.records;
    if (Array.isArray(nested)) {
      return nested.filter(
        (item) => item && typeof item === 'object' && !Array.isArray(item),
      );
    }
  }
  return [];
}

/** 从样本行推断字段列表 */
export function inferFieldOptionsFromRows(
  rows: Record<string, any>[],
  fieldMapping?: Record<string, string>,
  sampleSize = 10,
): TableSelectorFieldOption[] {
  const keys = new Set<string>();
  for (const row of rows.slice(0, sampleSize)) {
    Object.keys(row).forEach((key) => keys.add(key));
  }
  return Array.from(keys)
    .sort((a, b) => a.localeCompare(b))
    .map((field) => ({
      field,
      label: fieldMapping?.[field] || field,
    }));
}

/** 合并 field_mapping 中尚未出现在样本行里的字段 */
export function applyFieldMappingOptions(
  options: TableSelectorFieldOption[],
  fieldMapping?: Record<string, string>,
): TableSelectorFieldOption[] {
  if (!fieldMapping || !Object.keys(fieldMapping).length) {
    return options;
  }
  const map = new Map(options.map((item) => [item.field, { ...item }]));
  for (const [field, label] of Object.entries(fieldMapping)) {
    if (!field) continue;
    const existing = map.get(field);
    if (existing) {
      if (label) existing.label = label;
    } else {
      map.set(field, { field, label: label || field });
    }
  }
  return Array.from(map.values()).sort((a, b) =>
    a.field.localeCompare(b.field),
  );
}

/** 运行态构建数据源执行参数（fixed / field / search） */
export function buildRuntimeDataSourceParams(
  paramConfigs: DataSourceParamConfig[] | undefined,
  modelValue: Record<string, any>,
  searchKeyword?: string,
): Record<string, any> {
  const result: Record<string, any> = {};
  for (const param of paramConfigs ?? []) {
    let value: any;
    switch (param.valueSource) {
      case 'fixed': {
        if (param.fixedValue !== undefined && param.fixedValue !== '') {
          value = param.fixedValue;
        } else if (param.default !== undefined && param.default !== '') {
          value = param.default;
        }
        break;
      }
      case 'field': {
        if (param.sourceField) {
          value = modelValue[param.sourceField];
        }
        break;
      }
      case 'search': {
        value = searchKeyword || undefined;
        break;
      }
      default: {
        break;
      }
    }
    if (value !== undefined && value !== '') {
      result[param.name] = value;
    } else if (
      param.valueSource !== 'search' &&
      param.required &&
      param.default !== undefined &&
      param.default !== ''
    ) {
      result[param.name] = param.default;
    }
  }
  return result;
}

export function resolveTableSelectorLabelField(
  dataSource?: {
    formLabelField?: string;
    formLabelFields?: string[];
    labelField?: string;
    labelFields?: string[];
  },
): string {
  if (dataSource?.formLabelFields?.length) {
    return dataSource.formLabelFields[0]!;
  }
  if (dataSource?.labelFields?.length) {
    return dataSource.labelFields[0]!;
  }
  return dataSource?.formLabelField || dataSource?.labelField || 'label';
}

export function resolveTableSelectorValueField(
  dataSource?: {
    formValueField?: string;
    valueField?: string;
  },
): string {
  return dataSource?.formValueField || dataSource?.valueField || 'value';
}

/** 合并多组字段选项（后者不覆盖已有 field 的 label） */
export function mergeTableSelectorFieldOptions(
  ...sources: TableSelectorFieldOption[][]
): TableSelectorFieldOption[] {
  const map = new Map<string, TableSelectorFieldOption>();
  for (const list of sources) {
    for (const item of list) {
      if (!item.field) continue;
      if (!map.has(item.field)) {
        map.set(item.field, { ...item });
      }
    }
  }
  return Array.from(map.values()).sort((a, b) =>
    a.field.localeCompare(b.field),
  );
}
