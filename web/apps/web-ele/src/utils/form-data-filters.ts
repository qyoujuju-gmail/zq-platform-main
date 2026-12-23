import type {
  FormDataFilter,
  FormDataFilterCondition,
  FormDataFilterMode,
  FormDataSourceFilterSettings,
} from '#/components/form-design/store/formDesignStore';

import { getFormDataListApi } from '#/api/online-dev/form-data-api';
import type {
  DefaultFilterContext,
} from '#/views/online-dev/form-render/utils/default-filter-helpers';
import {
  resolveDefaultFilterValue,
} from '#/views/online-dev/form-render/utils/default-filter-helpers';

/** 合并主表与子表行数据，供选项过滤 / 数据源参数取值 */
export function mergeOptionsDataModel(
  rootModel?: Record<string, any> | null,
  rowModel?: Record<string, any> | null,
): Record<string, any> {
  return { ...(rootModel || {}), ...(rowModel || {}) };
}

/** 该条件是否需要「当前表单字段」提供值。固定值、为空、不为空都不需要（本地补丁 §003） */
function needsSourceValue(filter: FormDataFilter): boolean {
  if (filter.valueSource === 'fixed') return false;
  return filter.filterType !== 'null' && filter.filterType !== 'not_null';
}

/** 取条件用于比较的值：固定值优先，否则取当前表单对应字段的值 */
export function resolveFormDataFilterValue(
  filter: FormDataFilter,
  modelValue: Record<string, any>,
): any {
  if (filter.valueSource === 'fixed') return filter.fixedValue;
  return modelValue[filter.sourceField];
}

/** 值是否为空（不需要比较） */
function isEmptyValue(value: any): boolean {
  return value === undefined || value === null || value === '';
}

export function getEffectiveFormFilterMode(
  settings: FormDataSourceFilterSettings | undefined,
): FormDataFilterMode {
  if (settings?.formFilterMode) {
    return settings.formFilterMode;
  }
  if (settings?.formFilters?.length) {
    return 'fieldMapping';
  }
  if ((settings?.formFilterSql || '').trim()) {
    return 'sql';
  }
  if (settings?.formFilterConditions?.length) {
    return 'conditions';
  }
  return 'conditions';
}

export function hasFormDataSourceFilters(
  settings: FormDataSourceFilterSettings | undefined,
): boolean {
  if (!settings) return false;
  const mode = getEffectiveFormFilterMode(settings);
  if (mode === 'sql') {
    return !!(settings.formFilterSql || '').trim();
  }
  if (mode === 'fieldMapping') {
    return !!(settings.formFilters?.length);
  }
  return !!(settings.formFilterConditions?.length);
}

function operatorNeedsValue(operator: string): boolean {
  return !['null', 'not_null'].includes(operator);
}

export function resolveFormDataFilterConditionValue(
  condition: FormDataFilterCondition,
  modelValue: Record<string, any>,
  ctx: DefaultFilterContext = {},
): string | undefined {
  if (condition.valueSource === 'field') {
    if (!condition.sourceField) return undefined;
    const raw = modelValue[condition.sourceField];
    if (raw === undefined || raw === null || raw === '') {
      return undefined;
    }
    return Array.isArray(raw) ? raw.join(',') : String(raw);
  }

  if (condition.valueSource === 'variable') {
    return resolveDefaultFilterValue(
      {
        field: condition.field,
        operator: condition.operator,
        valueType: 'variable',
        valueVariable: condition.valueVariable,
      },
      ctx,
    );
  }

  const rawValue = condition.value;
  if (rawValue === undefined || rawValue === null || rawValue === '') {
    return undefined;
  }
  return String(rawValue);
}

/** 表单数据过滤：除 null/not_null 外，所有源字段均须有值后才可加载（字段联动模式） */
export function areFormDataFilterDepsReady(
  filters: FormDataFilter[],
  modelValue: Record<string, any>,
): boolean {
  if (!filters?.length) return true;

  for (const filter of filters) {
    if (!filter.targetField) continue;
    // 固定值 / 为空 / 不为空 不依赖当前表单字段
    if (!needsSourceValue(filter)) continue;
    if (!filter.sourceField) continue;
    if (isEmptyValue(modelValue[filter.sourceField])) return false;
  }

  return true;
}

export function areFormDataSourceFilterDepsReady(
  settings: FormDataSourceFilterSettings | undefined,
  modelValue: Record<string, any>,
): boolean {
  if (!settings || !hasFormDataSourceFilters(settings)) {
    return true;
  }

  const mode = getEffectiveFormFilterMode(settings);
  if (mode === 'sql') {
    return true;
  }
  if (mode === 'fieldMapping') {
    return areFormDataFilterDepsReady(settings.formFilters || [], modelValue);
  }

  for (const condition of settings.formFilterConditions || []) {
    if (!condition.field || !condition.operator) continue;
    if (!operatorNeedsValue(condition.operator)) continue;
    if (condition.valueSource !== 'field') continue;
    if (!condition.sourceField) return false;
    const sourceValue = modelValue[condition.sourceField];
    if (
      sourceValue === undefined ||
      sourceValue === null ||
      sourceValue === ''
    ) {
      return false;
    }
  }

  return true;
}

/** 表单数据过滤依赖签名（用于 watch 触发重载） */
export function getFormDataFilterDepSignature(
  filters: FormDataFilter[],
  modelValue: Record<string, any>,
): string {
  return filters
    .filter((f) => needsSourceValue(f) && f.sourceField)
    .map((f) => `${f.sourceField}:${modelValue[f.sourceField] ?? ''}`)
    .join('|');
}

export function getFormDataSourceFilterDepSignature(
  settings: FormDataSourceFilterSettings | undefined,
  modelValue: Record<string, any>,
): string {
  if (!settings) return '';

  const mode = getEffectiveFormFilterMode(settings);
  if (mode === 'fieldMapping') {
    return getFormDataFilterDepSignature(settings.formFilters || [], modelValue);
  }
  if (mode === 'sql') {
    return `sql:${(settings.formFilterSql || '').trim()}`;
  }

  return (settings.formFilterConditions || [])
    .map((c) => {
      if (c.valueSource === 'field' && c.sourceField) {
        return `${c.field}:${c.sourceField}:${modelValue[c.sourceField] ?? ''}`;
      }
      if (c.valueSource === 'fixed') {
        return `${c.field}:fixed:${c.value ?? ''}`;
      }
      if (c.valueSource === 'variable') {
        return `${c.field}:var:${c.valueVariable ?? ''}`;
      }
      return `${c.field}:${c.operator}`;
    })
    .join('|');
}

/** 数据源 field 类型参数：所有绑定字段均须有值后才可加载 */
export function areDataSourceFieldDepsReady(
  config: { dataSourceParams?: Array<{ valueSource?: string; sourceField?: string }> },
  modelValue: Record<string, any>,
): boolean {
  const fieldParams =
    config.dataSourceParams?.filter(
      (p) => p.valueSource === 'field' && p.sourceField,
    ) ?? [];

  if (!fieldParams.length) return true;

  return fieldParams.every((p) => {
    const val = modelValue[p.sourceField!];
    return val !== undefined && val !== null && val !== '';
  });
}

/** 数据源 field 参数依赖签名 */
export function getDataSourceFieldDepSignature(
  config: { dataSourceParams?: Array<{ valueSource?: string; sourceField?: string }> },
  modelValue: Record<string, any>,
): string {
  return (
    config.dataSourceParams
      ?.filter((p) => p.valueSource === 'field' && p.sourceField)
      .map((p) => `${p.sourceField}:${modelValue[p.sourceField!] ?? ''}`)
      .join('|') ?? ''
  );
}

function appendFieldMappingFilterParams(
  params: Record<string, any>,
  filters: FormDataFilter[],
  modelValue: Record<string, any>,
): void {
  for (const filter of filters) {
    if (!filter.targetField) continue;

    // 固定值取 fixedValue，否则取当前表单字段的值
    const sourceValue = resolveFormDataFilterValue(filter, modelValue);

    if (filter.filterType === 'null') {
      params[`${filter.targetField}__null`] = 'true';
      continue;
    }
    if (filter.filterType === 'not_null') {
      params[`${filter.targetField}__not_null`] = 'true';
      continue;
    }

    if (
      sourceValue === undefined ||
      sourceValue === null ||
      sourceValue === ''
    ) {
      continue;
    }

    switch (filter.filterType) {
      case 'eq': {
        params[filter.targetField] = sourceValue;
        break;
      }
      case 'gt': {
        params[`${filter.targetField}__gt`] = sourceValue;
        break;
      }
      case 'gte': {
        params[`${filter.targetField}__gte`] = sourceValue;
        break;
      }
      case 'in': {
        const values = Array.isArray(sourceValue)
          ? sourceValue.join(',')
          : sourceValue;
        params[`filter_${filter.targetField}`] = values;
        break;
      }
      case 'like': {
        params[`${filter.targetField}__like`] = sourceValue;
        break;
      }
      case 'lt': {
        params[`${filter.targetField}__lt`] = sourceValue;
        break;
      }
      case 'lte': {
        params[`${filter.targetField}__lte`] = sourceValue;
        break;
      }
      case 'ne': {
        params[`${filter.targetField}__ne`] = sourceValue;
        break;
      }
      default: {
        break;
      }
    }
  }
}

/** 根据 formFilters 与当前表单值构建列表 API 查询参数 */
export function buildFormDataFilterParams(
  filters: FormDataFilter[],
  modelValue: Record<string, any>,
): Record<string, any> {
  const params: Record<string, any> = {};
  appendFieldMappingFilterParams(params, filters, modelValue);
  return params;
}

function buildConditionsFilterParams(
  settings: FormDataSourceFilterSettings,
  modelValue: Record<string, any>,
  ctx: DefaultFilterContext,
): Record<string, any> {
  const conditions: Array<{
    field: string;
    operator: string;
    value?: string;
  }> = [];

  for (const condition of settings.formFilterConditions || []) {
    if (!condition.field || !condition.operator) continue;

    if (!operatorNeedsValue(condition.operator)) {
      conditions.push({
        field: condition.field,
        operator: condition.operator,
      });
      continue;
    }

    const resolved = resolveFormDataFilterConditionValue(
      condition,
      modelValue,
      ctx,
    );
    if (resolved === undefined || resolved === '') {
      continue;
    }

    conditions.push({
      field: condition.field,
      operator: condition.operator,
      value: resolved,
    });
  }

  if (conditions.length === 0) {
    return {};
  }

  const logic = settings.formFilterLogic === 'or' ? 'or' : 'and';
  return {
    defaultFiltersConfig: JSON.stringify({ logic, conditions }),
  };
}

/** 构建表单数据源完整过滤参数（条件 / 字段联动 / SQL） */
export function buildFormDataSourceFilterParams(
  settings: FormDataSourceFilterSettings | undefined,
  modelValue: Record<string, any>,
  ctx: DefaultFilterContext = {},
): Record<string, any> {
  if (!settings) return {};

  const mode = getEffectiveFormFilterMode(settings);
  if (mode === 'sql') {
    const sql = (settings.formFilterSql || '').trim();
    return sql ? { defaultFilterSql: sql } : {};
  }
  if (mode === 'fieldMapping') {
    return buildFormDataFilterParams(settings.formFilters || [], modelValue);
  }
  return buildConditionsFilterParams(settings, modelValue, ctx);
}

/** 将 formFilters 转为 FormDataList.initialFilters 格式（字段联动，兼容旧逻辑） */
export function buildFormSelectorInitialFilters(
  filters: FormDataFilter[],
  modelValue: Record<string, any>,
): Record<string, { type: string; value: any }> {
  const result: Record<string, { type: string; value: any }> = {};

  for (const filter of filters) {
    if (!filter.targetField) continue;

    // 固定值取 fixedValue，否则取当前表单字段的值
    const sourceValue = resolveFormDataFilterValue(filter, modelValue);

    if (filter.filterType === 'null') {
      result[filter.targetField] = { type: 'null', value: true };
      continue;
    }
    if (filter.filterType === 'not_null') {
      result[filter.targetField] = { type: 'not_null', value: true };
      continue;
    }

    if (
      sourceValue === undefined ||
      sourceValue === null ||
      sourceValue === ''
    ) {
      continue;
    }

    const type =
      filter.filterType === 'in' ? 'in' : filter.filterType || 'eq';
    result[filter.targetField] = { type, value: sourceValue };
  }

  return result;
}

/** 分页拉取全部表单数据（用于一对多关联自动填充） */
export async function fetchAllFormDataPages(
  formCode: string,
  filterParams: Record<string, any>,
  pageSize = 500,
): Promise<Record<string, any>[]> {
  const allItems: Record<string, any>[] = [];
  let page = 1;
  let total = Number.POSITIVE_INFINITY;

  while (allItems.length < total) {
    const res = await getFormDataListApi(formCode, {
      ...filterParams,
      page,
      pageSize,
    });
    const items = res?.items || [];
    total = res?.total ?? items.length;
    allItems.push(...items);
    if (items.length < pageSize) break;
    page += 1;
  }

  return allItems;
}
