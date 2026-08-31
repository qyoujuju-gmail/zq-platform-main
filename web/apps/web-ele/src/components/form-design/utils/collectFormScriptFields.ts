/** 脚本编辑器字段列表中应跳过的容器/布局/非数据组件 */
export const SCRIPT_FIELD_SKIP_TYPES = new Set([
  'alert',
  'button',
  'button-dropdown',
  'collapse',
  'divider',
  'grid',
  'spacer',
  'steps',
  'sub-table',
  'tabs',
  'title',
  'timeline',
  'qrcode-generator',
  'barcode-generator',
]);

export interface FormScriptFieldInfo {
  field: string;
  label: string;
  type?: string;
  group?: string;
  insertCode?: string;
}

function isGridContainer(item: any): boolean {
  return (
    item?.type === 'grid' ||
    (Array.isArray(item?.columns) &&
      item.columns.some(
        (col: any) =>
          col &&
          typeof col.span === 'number' &&
          Array.isArray(col.children),
      ))
  );
}

function isLayoutContainer(item: any): boolean {
  if (!item?.type) {
    return isGridContainer(item);
  }
  return SCRIPT_FIELD_SKIP_TYPES.has(item.type) || isGridContainer(item);
}

/** 递归进入布局容器内部的表单项 */
function walkContainerChildren(item: any, walk: (items: any[]) => void) {
  if (item.columns) {
    for (const col of item.columns) {
      walk(col.children || []);
    }
  }
  if (item.items) {
    for (const subItem of item.items) {
      walk(subItem.children || []);
    }
  }
  if (item.children && item.type !== 'sub-table') {
    walk(item.children);
  }
}

export interface CollectSimpleFormFieldsOptions {
  /** 排除的 field（如当前编辑字段） */
  excludeField?: string;
}

/**
 * 简单字段列表（生命周期钩子参数映射、字段下拉等）
 */
export function collectSimpleFormScriptFields(
  items: any[],
  options: CollectSimpleFormFieldsOptions = {},
): Array<{ field: string; label: string }> {
  const { excludeField } = options;
  const fields: Array<{ field: string; label: string }> = [];
  const seen = new Set<string>();

  function addField(field: string, label: string) {
    if (!field || field === excludeField || seen.has(field)) return;
    seen.add(field);
    fields.push({ field, label: label || field });
  }

  function walk(list: any[]) {
    if (!list?.length) return;
    for (const item of list) {
      if (item.type === 'sub-table') {
        if (item.field) {
          addField(item.field, item.label || item.field);
        }
        walk(item.children || []);
        continue;
      }
      if (isLayoutContainer(item)) {
        walkContainerChildren(item, walk);
        continue;
      }
      if (item.field) {
        addField(item.field, item.label || item.field);
      }
      if (item.children) {
        walk(item.children);
      }
    }
  }

  walk(items);
  return fields;
}

export interface CollectScriptDialogFieldsOptions {
  activeField?: string;
  isInsideSubTable?: boolean;
  parentSubTable?: any | null;
  mainFormGroupLabel: string;
  currentRowGroupSuffix: string;
  rootGroupSuffix: string;
}

/**
 * 脚本编辑器弹窗左侧「可用字段」（组件/按钮/生命周期脚本）
 */
export function collectScriptDialogFormFields(
  items: any[],
  options: CollectScriptDialogFieldsOptions,
): FormScriptFieldInfo[] {
  const {
    activeField,
    isInsideSubTable = false,
    parentSubTable = null,
    mainFormGroupLabel,
    currentRowGroupSuffix,
    rootGroupSuffix,
  } = options;

  const fields: FormScriptFieldInfo[] = [];
  const seen = new Set<string>();

  function addField(entry: FormScriptFieldInfo) {
    if (!entry.field || entry.field === activeField) return;
    const dedupeKey = `${entry.group || ''}::${entry.field}::${entry.insertCode || ''}`;
    if (seen.has(dedupeKey)) return;
    seen.add(dedupeKey);
    fields.push({
      ...entry,
      label: entry.label || entry.field,
    });
  }

  if (isInsideSubTable && parentSubTable?.children) {
    const rowGroup = `${parentSubTable.label || parentSubTable.field}（${currentRowGroupSuffix}）`;
    for (const child of parentSubTable.children) {
      if (child.field && child.field !== activeField) {
        addField({
          field: child.field,
          label: child.label || child.field,
          type: child.type,
          group: rowGroup,
          insertCode: `model.${child.field}`,
        });
      }
    }

    const collectRootFields = (mainItems: any[]) => {
      for (const item of mainItems) {
        if (item.type === 'sub-table') {
          addField({
            field: item.field,
            label: item.label || item.field,
            type: 'sub-table',
            group: `$root（${rootGroupSuffix}）`,
            insertCode: `$root.${item.field}`,
          });
          continue;
        }
        if (isLayoutContainer(item)) {
          walkContainerChildren(item, collectRootFields);
          continue;
        }
        if (item.field) {
          addField({
            field: item.field,
            label: item.label || item.field,
            type: item.type,
            group: `$root（${rootGroupSuffix}）`,
            insertCode: `$root.${item.field}`,
          });
        }
      }
    };
    collectRootFields(items);
    return fields;
  }

  const collectMainFields = (mainItems: any[]) => {
    for (const item of mainItems) {
      if (item.type === 'sub-table') {
        addField({
          field: item.field,
          label: item.label || item.field,
          type: 'sub-table',
          group: mainFormGroupLabel,
          insertCode: `model.${item.field}`,
        });
        if (item.children) {
          for (const child of item.children) {
            if (child.field) {
              addField({
                field: `${item.field}.*.${child.field}`,
                label: child.label || child.field,
                type: child.type,
                group: item.label || item.field,
                insertCode: `model.${item.field}.map(r => r.${child.field})`,
              });
            }
          }
        }
        continue;
      }
      if (isLayoutContainer(item)) {
        walkContainerChildren(item, collectMainFields);
        continue;
      }
      if (item.field) {
        addField({
          field: item.field,
          label: item.label || item.field,
          type: item.type,
          group: mainFormGroupLabel,
          insertCode: `model.${item.field}`,
        });
      }
    }
  };

  collectMainFields(items);
  return fields;
}
