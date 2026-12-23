import {
  collectSchemasFromTemplateNodes,
  parseScriptTemplateStructure,
} from './parseScriptTemplate';

export const FIELD_STATES_KEY = '__fieldStates__';

/** v1: 禁止脚本覆盖的结构键 */
export const FIELD_PROP_WRITE_BLACKLIST = new Set([
  'type',
  'field',
  'id',
  'label',
]);

export interface FieldRuntimeState {
  hidden?: boolean;
  disabled?: boolean;
  props?: Record<string, any>;
}

export function getFieldStates(root: any): Record<string, FieldRuntimeState> {
  if (!root || typeof root !== 'object') return {};
  if (!root[FIELD_STATES_KEY]) {
    root[FIELD_STATES_KEY] = {};
  }
  return root[FIELD_STATES_KEY];
}

export function getFieldPropOverrides(
  root: any,
  field: string,
): Record<string, any> {
  if (!field || !root) return {};
  const states = root[FIELD_STATES_KEY];
  const props = states?.[field]?.props;
  if (!props || typeof props !== 'object' || Array.isArray(props)) {
    return {};
  }
  return props;
}

export function mergeFieldProps(
  baseProps: Record<string, any> | undefined | null,
  overrides: Record<string, any> | undefined | null,
): Record<string, any> {
  const base = baseProps && typeof baseProps === 'object' ? baseProps : {};
  const ovr =
    overrides && typeof overrides === 'object' && !Array.isArray(overrides)
      ? overrides
      : {};
  if (!Object.keys(ovr).length) return { ...base };
  return { ...base, ...ovr };
}

export function resolveEffectiveFieldProps(
  item: { field?: string; props?: Record<string, any> } | null | undefined,
  rootData: any,
): Record<string, any> {
  if (!item) return {};
  const overrides = item.field ? getFieldPropOverrides(rootData, item.field) : {};
  return mergeFieldProps(item.props, overrides);
}

export function fixConditionExpr(expr: string): string {
  if (!expr) return expr;
  return expr.replace(
    /model\.([a-zA-Z_]\w*(?:-[a-zA-Z0-9_]+)+)/g,
    "model['$1']",
  );
}

export function evaluateFormCondition(
  expr: string | null | undefined,
  model: any,
): boolean {
  if (!expr?.trim()) return true;
  const fn = new Function('model', `return ${fixConditionExpr(expr)}`);
  return !!fn(model ?? {});
}

/**
 * 合并主表与当前 model（子表行为行数据）。行字段优先，未出现的键回落到主表。
 * 使用 Proxy，避免展开拷贝打断 Vue 响应式追踪。
 */
export function createConditionEvalModel(rootData: any, model: any): any {
  const current = model ?? rootData ?? {};
  const root = rootData ?? current;
  if (!current || typeof current !== 'object') {
    return root && typeof root === 'object' ? root : {};
  }
  if (current === root || !root || typeof root !== 'object') {
    return current;
  }
  if (typeof Proxy === 'undefined') {
    return { ...root, ...current };
  }
  return new Proxy(current, {
    get(target, prop, receiver) {
      if (typeof prop === 'symbol') {
        return Reflect.get(target, prop, receiver);
      }
      if (Object.prototype.hasOwnProperty.call(target, prop)) {
        return Reflect.get(target, prop, receiver);
      }
      return root[prop as keyof typeof root];
    },
    has(target, prop) {
      return prop in target || prop in root;
    },
  });
}

function isStaticallyRequired(item: {
  props?: Record<string, any>;
  rules?: any[];
}): boolean {
  if (item.props?.required) return true;
  const rules = item.rules || [];
  return rules.some((rule) => rule?.required);
}

export function resolveEffectiveRequired(
  item: {
    field?: string;
    props?: Record<string, any>;
    rules?: any[];
    requiredCondition?: string;
  } | null | undefined,
  rootData: any,
  model: any = rootData,
): boolean {
  if (!item) return false;
  const overrides = item.field ? getFieldPropOverrides(rootData, item.field) : {};
  if (typeof overrides.required === 'boolean') {
    return overrides.required;
  }
  if (!isStaticallyRequired(item)) return false;
  const condition = item.requiredCondition?.trim();
  if (!condition) return true;
  try {
    return evaluateFormCondition(
      condition,
      createConditionEvalModel(rootData, model),
    );
  } catch (error) {
    console.warn(
      `Required condition error for field ${item.field || ''}:`,
      error,
    );
    return true;
  }
}

/** 遍历表单 schema 树（含 custom-block 模板内 fd-field） */
export function visitFormSchemas(
  items: any[] | null | undefined,
  visitor: (item: any) => void,
) {
  if (!items?.length) return;

  for (const item of items) {
    visitor(item);

    if (item.type === 'custom-block') {
      const templateHtml = item.props?.templateHtml || '';
      if (templateHtml.trim()) {
        const { nodes } = parseScriptTemplateStructure(templateHtml);
        visitFormSchemas(collectSchemasFromTemplateNodes(nodes), visitor);
      }
    }

    if (item.columns) {
      item.columns.forEach((col: any) =>
        visitFormSchemas(col.children || [], visitor),
      );
    }
    if (item.items) {
      item.items.forEach((sub: any) =>
        visitFormSchemas(sub.children || [], visitor),
      );
    }
    if (item.children && item.type !== 'sub-table') {
      visitFormSchemas(item.children, visitor);
    }
  }
}

export function resolveFormItemSchemaByField(
  items: any[] | null | undefined,
  field: string,
): any | null {
  if (!field || !items?.length) return null;
  let found: any | null = null;
  visitFormSchemas(items, (item) => {
    if (found) return;
    if (item.field === field) {
      found = item;
    }
  });
  return found;
}

export function isMainFormFieldKey(field: string): boolean {
  return !!field && !field.includes('.');
}
