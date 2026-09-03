export type DefaultFilterLogic = 'and' | 'or';

export type DefaultFilterMode = 'conditions' | 'sql';

export type DefaultFilterValueType = 'fixed' | 'variable';

export type DefaultFilterVariable = 'currentDeptId' | 'currentUserId';

export interface DefaultFilterCondition {
  field: string;
  operator: string;
  value?: string;
  valueType?: DefaultFilterValueType;
  valueVariable?: DefaultFilterVariable;
}

export interface DefaultFilterTableConfig {
  defaultFilterMode?: DefaultFilterMode;
  defaultFilters?: DefaultFilterCondition[];
  defaultFilterLogic?: DefaultFilterLogic;
  defaultFilterSql?: string;
}

export interface DefaultFilterContext {
  userId?: string;
  deptId?: string;
}

export function getDefaultFilterContext(userStore: {
  userInfo?: Record<string, any> | null;
}): DefaultFilterContext {
  const info = userStore?.userInfo || {};
  return {
    userId: info.userId || info.user_id || info.id || '',
    deptId: info.dept_id || info.deptId || '',
  };
}

export function resolveDefaultFilterValue(
  condition: DefaultFilterCondition,
  ctx: DefaultFilterContext,
): string | undefined {
  const valueType = condition.valueType || 'fixed';
  if (valueType === 'variable') {
    if (condition.valueVariable === 'currentUserId') {
      return ctx.userId || undefined;
    }
    if (condition.valueVariable === 'currentDeptId') {
      return ctx.deptId || undefined;
    }
  }

  const rawValue = condition.value;
  if (rawValue === '{currentUserId}') {
    return ctx.userId || undefined;
  }
  if (rawValue === '{currentDeptId}') {
    return ctx.deptId || undefined;
  }

  return rawValue;
}

function buildConditionsQueryParam(
  defaultFilters: DefaultFilterCondition[] | undefined,
  defaultFilterLogic: DefaultFilterLogic | undefined,
  ctx: DefaultFilterContext,
): Record<string, string> {
  if (!Array.isArray(defaultFilters) || defaultFilters.length === 0) {
    return {};
  }

  const logic: DefaultFilterLogic =
    defaultFilterLogic === 'or' ? 'or' : 'and';
  const conditions: Array<{
    field: string;
    operator: string;
    value?: string;
  }> = [];

  for (const condition of defaultFilters) {
    if (!condition.field || !condition.operator) {
      continue;
    }

    const { field, operator } = condition;
    if (operator === 'null' || operator === 'not_null') {
      conditions.push({ field, operator });
      continue;
    }

    const resolved = resolveDefaultFilterValue(condition, ctx);
    if (resolved === undefined || resolved === null || resolved === '') {
      continue;
    }

    conditions.push({
      field,
      operator,
      value: String(resolved),
    });
  }

  if (conditions.length === 0) {
    return {};
  }

  return {
    defaultFiltersConfig: JSON.stringify({ logic, conditions }),
  };
}

export function buildDefaultFiltersQueryParam(
  tableConfig: DefaultFilterTableConfig | undefined,
  ctx: DefaultFilterContext,
): Record<string, string> {
  if (!tableConfig) {
    return {};
  }

  const mode = tableConfig.defaultFilterMode === 'sql' ? 'sql' : 'conditions';
  if (mode === 'sql') {
    const sql = (tableConfig.defaultFilterSql || '').trim();
    if (!sql) {
      return {};
    }
    return { defaultFilterSql: sql };
  }

  return buildConditionsQueryParam(
    tableConfig.defaultFilters,
    tableConfig.defaultFilterLogic,
    ctx,
  );
}
