import {
  cascadeNestedChildrenAfterParentReplace,
  collectNestedChildEdges,
  ensureSubTableRowAutoUuid,
  findSubTableSchema,
  getParentRowKey,
  normalizeNestedChildTables,
  removeNestedChildRowsForParent,
  resolveSubTablePkField,
} from './nestedChildTables';
import {
  FIELD_PROP_WRITE_BLACKLIST,
  FIELD_STATES_KEY,
  getFieldStates,
  isMainFormFieldKey,
  resolveFormItemSchemaByField,
} from './fieldPropRuntime';

export { FIELD_STATES_KEY } from './fieldPropRuntime';

export interface FieldControlHelperOptions {
  formItems?: any[] | null;
}

function warnInvalidField(field: string, action: string) {
  if (!field) {
    console.warn(`[FormScript] ${action}: field name is required`);
    return false;
  }
  if (!isMainFormFieldKey(field)) {
    console.warn(
      `[FormScript] ${action}: sub-table field paths are not supported in v1 (${field})`,
    );
    return false;
  }
  return true;
}

function ensureFieldPropBucket(
  states: Record<string, any>,
  field: string,
): Record<string, any> {
  if (!states[field]) states[field] = {};
  if (!states[field].props || typeof states[field].props !== 'object') {
    states[field].props = {};
  }
  return states[field].props;
}

export function createFieldControlHelpers(
  root: any,
  options?: FieldControlHelperOptions,
) {
  const states = getFieldStates(root);
  const formItems = options?.formItems || [];

  const $show = (field: string) => {
    if (!states[field]) states[field] = {};
    states[field].hidden = false;
  };
  const $hide = (field: string) => {
    if (!states[field]) states[field] = {};
    states[field].hidden = true;
  };
  const $disable = (field: string) => {
    if (!states[field]) states[field] = {};
    states[field].disabled = true;
  };
  const $enable = (field: string) => {
    if (!states[field]) states[field] = {};
    states[field].disabled = false;
  };

  const $setFieldProp = (field: string, key: string, value: any) => {
    if (!warnInvalidField(field, '$setFieldProp')) return;
    if (!key) {
      console.warn('[FormScript] $setFieldProp: prop key is required');
      return;
    }
    if (FIELD_PROP_WRITE_BLACKLIST.has(key)) {
      console.warn(`[FormScript] $setFieldProp: "${key}" cannot be overridden`);
      return;
    }
    const bucket = ensureFieldPropBucket(states, field);
    if (value === undefined) {
      delete bucket[key];
      return;
    }
    bucket[key] = value;
  };

  const $setFieldProps = (field: string, propsObj: Record<string, any>) => {
    if (!warnInvalidField(field, '$setFieldProps')) return;
    if (!propsObj || typeof propsObj !== 'object') return;
    for (const [key, value] of Object.entries(propsObj)) {
      $setFieldProp(field, key, value);
    }
  };

  const $resetFieldProp = (field: string, key?: string) => {
    if (!warnInvalidField(field, '$resetFieldProp')) return;
    if (!states[field]?.props) return;
    if (!key) {
      delete states[field].props;
      return;
    }
    delete states[field].props[key];
  };

  const $getFieldProp = (field: string, key: string) => {
    if (!warnInvalidField(field, '$getFieldProp')) return undefined;
    if (!key) return undefined;
    const override = states[field]?.props?.[key];
    if (override !== undefined) return override;
    const schema = resolveFormItemSchemaByField(formItems, field);
    return schema?.props?.[key];
  };

  const $setRequired = (field: string, required: boolean) => {
    $setFieldProp(field, 'required', !!required);
  };

  return {
    $show,
    $hide,
    $disable,
    $enable,
    $setFieldProp,
    $getFieldProp,
    $setFieldProps,
    $resetFieldProp,
    $setRequired,
  };
}

export interface ButtonScriptHelperOptions {
  formItems?: any[] | null;
  tableConfigs?: any[] | null;
}

export function createButtonScriptHelpers(
  rootData: any,
  options?: ButtonScriptHelperOptions,
) {
  const formItems = options?.formItems || [];
  const tableConfigs = options?.tableConfigs || [];
  const nestedEdges = collectNestedChildEdges(formItems);
  const nestedByParent = new Map<
    string,
    ReturnType<typeof normalizeNestedChildTables>
  >();
  for (const edge of nestedEdges) {
    if (!nestedByParent.has(edge.parentTable)) {
      const schema = findSubTableSchema(formItems, edge.parentTable);
      nestedByParent.set(
        edge.parentTable,
        normalizeNestedChildTables(schema?.props?.nestedChildTables),
      );
    }
  }

  const resolvePk = (tableField: string) => {
    const schema = findSubTableSchema(formItems, tableField);
    return resolveSubTablePkField(
      schema || { field: tableField },
      tableConfigs,
      'id',
    );
  };

  const cascadeRemoveForRow = (tableField: string, row: any) => {
    const nested = nestedByParent.get(tableField) || [];
    if (!nested.length || !row) return;
    const pkField = resolvePk(tableField);
    const parentKey = getParentRowKey(row, pkField);
    if (!parentKey) return;
    for (const cfg of nested) {
      if (!cfg.childTable || !cfg.parentFkField) continue;
      rootData[cfg.childTable] = removeNestedChildRowsForParent(
        rootData[cfg.childTable],
        cfg.parentFkField,
        parentKey,
      );
    }
  };

  const ensureNestParentPk = (tableField: string, row: any) => {
    const nested = nestedByParent.get(tableField) || [];
    const schema = findSubTableSchema(formItems, tableField);
    const cfg = (tableConfigs || []).find(
      (t: any) => t?.type === 'sub' && t.tableName === tableField,
    );
    const strategy = cfg?.pkStrategy || 'auto_uuid';
    if (nested.length > 0 || strategy === 'auto_uuid') {
      ensureSubTableRowAutoUuid(row, resolvePk(tableField));
    }
    // schema 未注入时：若配置了 nestedChildTables 仍尽量写 uuid
    if (
      !nested.length &&
      normalizeNestedChildTables(schema?.props?.nestedChildTables).length > 0
    ) {
      ensureSubTableRowAutoUuid(row, resolvePk(tableField));
    }
  };

  const $setValue = (field: string, value: any) => {
    if (field.includes('.')) {
      const parts = field.split('.');
      const table = parts[0] as string;
      const subField = parts[1] as string;
      if (Array.isArray(rootData[table])) {
        rootData[table].forEach((row: any) => {
          row[subField] = value;
        });
      }
    } else {
      rootData[field] = value;
    }
  };

  const $setValues = (obj: Record<string, any>) => {
    for (const [field, value] of Object.entries(obj)) {
      $setValue(field, value);
    }
  };

  const $getValue = (field: string) => {
    if (field.includes('.')) {
      const parts = field.split('.');
      const table = parts[0] as string;
      const subField = parts[1] as string;
      if (Array.isArray(rootData[table])) {
        return rootData[table].map((row: any) => row[subField]);
      }
      return undefined;
    }
    return rootData[field];
  };

  const $getSubTable = (field: string) => rootData[field] || [];

  const $setSubTable = (field: string, rows: any[]) => {
    const previous = Array.isArray(rootData[field]) ? [...rootData[field]] : [];
    const next = Array.isArray(rows) ? rows : [];
    const nested = nestedByParent.get(field) || [];
    if (nested.length > 0) {
      cascadeNestedChildrenAfterParentReplace(
        rootData,
        previous,
        next,
        nested,
        resolvePk(field),
      );
      for (const row of next) {
        if (row) ensureNestParentPk(field, row);
      }
    }
    rootData[field] = next;
  };

  const $addRow = (field: string, row: any) => {
    if (!Array.isArray(rootData[field])) {
      rootData[field] = [];
    }
    const newRow = { _id: `${Date.now()}_${Math.random()}`, ...row };
    ensureNestParentPk(field, newRow);
    rootData[field].push(newRow);
  };

  const $removeRow = (field: string, index: number) => {
    if (Array.isArray(rootData[field])) {
      const row = rootData[field][index];
      cascadeRemoveForRow(field, row);
      rootData[field].splice(index, 1);
    }
  };

  const $updateRow = (field: string, index: number, data: any) => {
    if (Array.isArray(rootData[field]) && rootData[field][index]) {
      Object.assign(rootData[field][index], data);
    }
  };

  const $clearSubTable = (field: string) => {
    const previous = Array.isArray(rootData[field]) ? [...rootData[field]] : [];
    const nested = nestedByParent.get(field) || [];
    if (nested.length > 0) {
      cascadeNestedChildrenAfterParentReplace(
        rootData,
        previous,
        [],
        nested,
        resolvePk(field),
      );
    }
    rootData[field] = [];
  };

  return {
    $setValue,
    $setValues,
    $getValue,
    $getSubTable,
    $setSubTable,
    $addRow,
    $removeRow,
    $updateRow,
    $clearSubTable,
  };
}

export function createSafeProxy(obj: any) {
  if (!obj || typeof obj !== 'object') return obj;
  return new Proxy(obj, {
    get(target, prop) {
      if (typeof prop === 'symbol') return target[prop];
      const val = target[prop];
      if (val === null) return '';
      return val;
    },
  });
}
