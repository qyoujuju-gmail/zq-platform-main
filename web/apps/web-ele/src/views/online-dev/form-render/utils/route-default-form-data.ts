/** 从路由 query 中读取 default_{field} 并写入表单数据 */
export function applyRouteDefaultFormData(
  formData: Record<string, any>,
  routeQuery?: Record<string, any> | null,
) {
  if (!routeQuery) return;

  Object.entries(routeQuery).forEach(([key, rawValue]) => {
    if (!key.startsWith('default_')) return;
    if (rawValue === undefined || rawValue === null || rawValue === '') return;

    const field = key.slice('default_'.length);
    if (!field) return;

    formData[field] = Array.isArray(rawValue) ? rawValue[0] : rawValue;
  });
}

/** 构建 default_{field} 形式的路由 query */
export function buildDefaultFormRouteQuery(
  defaultData: Record<string, any>,
): Record<string, string> {
  const query: Record<string, string> = {};
  Object.entries(defaultData).forEach(([field, value]) => {
    if (value === undefined || value === null || value === '') return;
    query[`default_${field}`] = String(value);
  });
  return query;
}
