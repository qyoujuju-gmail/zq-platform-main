/** 列表/看板共用的默认排序与默认过滤配置 */

export type DataQueryFilterOperator =
  | 'eq'
  | 'gt'
  | 'gte'
  | 'in'
  | 'like'
  | 'lt'
  | 'lte'
  | 'ne'
  | 'not_null'
  | 'null';

export interface DataQuerySortRule {
  field: string;
  order: 'asc' | 'desc';
}

export interface DataQueryFilterCondition {
  field: string;
  operator: DataQueryFilterOperator | string;
  value: string;
  valueType?: 'fixed' | 'variable';
  valueVariable?: 'currentDeptId' | 'currentUserId';
}

export interface FormViewDataQuerySettings {
  defaultSort: DataQuerySortRule[];
  defaultFilterMode: 'conditions' | 'sql';
  defaultFilterSql: string;
  defaultFilterLogic: 'and' | 'or';
  defaultFilters: DataQueryFilterCondition[];
}

export function createDefaultDataQuerySettings(): FormViewDataQuerySettings {
  return {
    defaultSort: [],
    defaultFilterMode: 'conditions',
    defaultFilterSql: '',
    defaultFilterLogic: 'and',
    defaultFilters: [],
  };
}

export function normalizeDataQuerySettings(
  raw?: Partial<FormViewDataQuerySettings> | Record<string, any> | null,
): FormViewDataQuerySettings {
  const defaults = createDefaultDataQuerySettings();
  if (!raw || typeof raw !== 'object') {
    return defaults;
  }

  let defaultSort: DataQuerySortRule[] = [];
  if (Array.isArray(raw.defaultSort)) {
    defaultSort = raw.defaultSort;
  } else if (raw.defaultSort?.field) {
    defaultSort = [
      {
        field: raw.defaultSort.field,
        order: raw.defaultSort.order === 'asc' ? 'asc' : 'desc',
      },
    ];
  }

  return {
    defaultSort,
    defaultFilterMode: raw.defaultFilterMode === 'sql' ? 'sql' : 'conditions',
    defaultFilterSql: raw.defaultFilterSql || '',
    defaultFilterLogic: raw.defaultFilterLogic === 'or' ? 'or' : 'and',
    defaultFilters: Array.isArray(raw.defaultFilters) ? raw.defaultFilters : [],
  };
}

export function filterOperatorNeedsValue(operator: string): boolean {
  return !['null', 'not_null'].includes(operator);
}

export function getFilterValueSource(condition: {
  valueType?: string;
  valueVariable?: string;
}): string {
  if (condition.valueType === 'variable' && condition.valueVariable) {
    return condition.valueVariable;
  }
  return 'fixed';
}

export function setFilterValueSource(
  condition: {
    value: string;
    valueType?: string;
    valueVariable?: string;
  },
  source: string,
) {
  if (source === 'fixed') {
    condition.valueType = 'fixed';
    condition.valueVariable = undefined;
    return;
  }
  condition.valueType = 'variable';
  condition.valueVariable = source as 'currentDeptId' | 'currentUserId';
  condition.value = '';
}

export function getFilterValueType(
  fieldConfig?: { component?: string; options?: any[] } | null,
): string {
  if (!fieldConfig) return 'text';
  const comp = fieldConfig.component || '';
  if (comp === 'switch') return 'boolean';
  if (['number', 'slider', 'rate', 'stepper'].includes(comp)) return 'number';
  if (
    ['select', 'radio', 'checkbox', 'transfer'].includes(comp) &&
    fieldConfig.options?.length
  ) {
    return 'select';
  }
  if (['date', 'date-picker'].includes(comp)) return 'date';
  if (['datetime', 'datetime-picker'].includes(comp)) return 'datetime';
  if (['time', 'time-picker'].includes(comp)) return 'time';
  if (['user-selector', 'user-select'].includes(comp)) return 'user';
  if (['department-selector', 'dept-selector', 'dept-select'].includes(comp)) {
    return 'dept';
  }
  if (['position-selector', 'post-selector'].includes(comp)) return 'post';
  if (comp === 'role-selector') return 'role';
  if (comp === 'form-selector') return 'form-selector';
  return 'text';
}
