export interface ListScriptFieldInfo {
  field: string;
  label: string;
  group?: string;
  insertCode?: string;
}

function collectFromColumns(
  columns: any[],
  fields: ListScriptFieldInfo[],
  seen: Set<string>,
  group: string,
  pkField = 'id',
) {
  for (const col of columns || []) {
    if (col.children?.length) {
      collectFromColumns(col.children, fields, seen, group, pkField);
      continue;
    }
    if (!col.field || col.field === pkField || seen.has(col.field)) continue;
    seen.add(col.field);
    fields.push({
      field: col.field,
      label: col.label || col.field,
      group,
      insertCode: `row.${col.field}`,
    });
  }
}

/**
 * 列表按钮脚本编辑器可用字段（来自 columns / queryFields）
 */
export function collectListScriptFields(options: {
  columns?: any[];
  queryFields?: any[];
  listGroupLabel?: string;
  queryGroupLabel?: string;
  /** 业务主键字段名，默认 id */
  pkField?: string;
}): ListScriptFieldInfo[] {
  const {
    columns = [],
    queryFields = [],
    listGroupLabel = '列表字段',
    queryGroupLabel = '查询字段',
    pkField = 'id',
  } = options;

  const pk = (pkField || 'id').trim() || 'id';
  const fields: ListScriptFieldInfo[] = [];
  const seen = new Set<string>();

  collectFromColumns(columns, fields, seen, listGroupLabel, pk);

  for (const qf of queryFields || []) {
    if (!qf.field || seen.has(qf.field)) continue;
    seen.add(qf.field);
    fields.push({
      field: qf.field,
      label: qf.label || qf.field,
      group: queryGroupLabel,
      insertCode: `row.${qf.field}`,
    });
  }

  if (!seen.has(pk)) {
    fields.unshift({
      field: pk,
      label: pk === 'id' ? 'ID' : `主键(${pk})`,
      group: listGroupLabel,
      insertCode: `row.${pk}`,
    });
  }

  return fields;
}

/**
 * 数据源/工作流参数字段下拉（固定值 + row 字段）
 */
export function collectListParamFields(options: {
  columns?: any[];
  queryFields?: any[];
  pkField?: string;
}): Array<{ field: string; label: string }> {
  return collectListScriptFields({
    columns: options.columns,
    queryFields: options.queryFields,
    pkField: options.pkField,
  }).map((f) => ({ field: f.field, label: f.label }));
}
