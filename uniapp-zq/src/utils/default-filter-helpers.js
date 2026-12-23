/**
 * 默认过滤条件：变量解析与查询参数构建
 */

export function resolveDefaultFilterValue(condition, ctx = {}) {
  const valueType = condition.valueType || 'fixed'
  if (valueType === 'variable') {
    if (condition.valueVariable === 'currentUserId') {
      return ctx.userId || undefined
    }
    if (condition.valueVariable === 'currentDeptId') {
      return ctx.deptId || undefined
    }
  }

  const rawValue = condition.value
  if (rawValue === '{currentUserId}') {
    return ctx.userId || undefined
  }
  if (rawValue === '{currentDeptId}') {
    return ctx.deptId || undefined
  }

  return rawValue
}

function buildConditionsQueryParam(defaultFilters, defaultFilterLogic, ctx = {}) {
  if (!Array.isArray(defaultFilters) || defaultFilters.length === 0) {
    return {}
  }

  const logic = defaultFilterLogic === 'or' ? 'or' : 'and'
  const conditions = []

  for (const condition of defaultFilters) {
    if (!condition.field || !condition.operator) {
      continue
    }

    const { field, operator } = condition
    if (operator === 'null' || operator === 'not_null') {
      conditions.push({ field, operator })
      continue
    }

    const resolved = resolveDefaultFilterValue(condition, ctx)
    if (resolved === undefined || resolved === null || resolved === '') {
      continue
    }

    conditions.push({
      field,
      operator,
      value: String(resolved),
    })
  }

  if (conditions.length === 0) {
    return {}
  }

  return {
    defaultFiltersConfig: JSON.stringify({ logic, conditions }),
  }
}

export function buildDefaultFiltersQueryParam(tableConfig, ctx = {}) {
  if (!tableConfig) {
    return {}
  }

  const mode = tableConfig.defaultFilterMode === 'sql' ? 'sql' : 'conditions'
  if (mode === 'sql') {
    const sql = (tableConfig.defaultFilterSql || '').trim()
    if (!sql) {
      return {}
    }
    return { defaultFilterSql: sql }
  }

  return buildConditionsQueryParam(
    tableConfig.defaultFilters,
    tableConfig.defaultFilterLogic,
    ctx,
  )
}

export function getDefaultFilterContext(userStore) {
  const info = userStore?.userInfo || {}
  return {
    userId: info.userId || info.user_id || info.id || '',
    deptId: info.dept_id || info.deptId || '',
  }
}
