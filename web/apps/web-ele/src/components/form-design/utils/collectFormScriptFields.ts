/** 脚本编辑器字段列表中应跳过的容器/布局/非数据组件 */
import {
  collectSchemasFromTemplateNodes,
  parseScriptTemplateStructure,
} from './parseScriptTemplate';

export const SCRIPT_FIELD_SKIP_TYPES = new Set([
  'alert',
  'button',
  'button-dropdown',
  'collapse',
  'custom-block',
  'divider',
  'grid',
  'spacer',
  'steps',
  'sub-table',
  'tabs',
  'zq-collapse',
  'zq-tabs',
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
  if (item.type === 'custom-block') {
    const templateHtml = item.props?.templateHtml || '';
    if (templateHtml.trim()) {
      const { nodes } = parseScriptTemplateStructure(templateHtml);
      walk(collectSchemasFromTemplateNodes(nodes));
    }
  }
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

export interface CollectAllFormFieldsOptions {
  mainFormGroupLabel: string;
}

/**
 * 自定义区块脚本编辑器：收集表单内全部数据字段（含布局容器内的字段、子表列）
 */
export function collectAllFormFieldsForCustomBlock(
  items: any[],
  options: CollectAllFormFieldsOptions,
): FormScriptFieldInfo[] {
  const { mainFormGroupLabel } = options;
  const fields: FormScriptFieldInfo[] = [];
  const seen = new Set<string>();

  function addField(entry: FormScriptFieldInfo) {
    if (!entry.field) return;
    const dedupeKey = `${entry.group || ''}::${entry.field}`;
    if (seen.has(dedupeKey)) return;
    seen.add(dedupeKey);
    fields.push({
      ...entry,
      label: entry.label || entry.field,
    });
  }

  function collect(mainItems: any[]) {
    if (!mainItems?.length) return;
    for (const item of mainItems) {
      if (item.type === 'sub-table') {
        if (item.field) {
          addField({
            field: item.field,
            label: item.label || item.field,
            type: 'sub-table',
            group: mainFormGroupLabel,
            insertCode: `$getSubTable('${item.field}')`,
          });
        }
        for (const child of item.children || []) {
          if (!child.field) continue;
          addField({
            field: `${item.field}.${child.field}`,
            label: `${item.label || item.field} · ${child.label || child.field}`,
            type: child.type,
            group: item.label || item.field,
            insertCode: `row.${child.field}`,
          });
        }
        continue;
      }
      if (isLayoutContainer(item)) {
        walkContainerChildren(item, collect);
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
      if (item.children && item.type !== 'sub-table') {
        collect(item.children);
      }
    }
  }

  collect(items);
  return fields;
}

export interface ScriptDependencyFieldInfo {
  field: string;
  label: string;
  group: string;
}

export interface ScriptDependencySelectorSection {
  /** 分区 key：__main__ | 子表 field | __current_row__ */
  key: string;
  label: string;
  options: Array<{ field: string; label: string }>;
}

export interface CollectScriptDependencyFieldsOptions {
  activeField?: string;
  isInsideSubTable?: boolean;
  parentSubTable?: any | null;
  mainFormGroupLabel: string;
  subTableSectionLabelPrefix: string;
  subTableWholeSuffix: string;
  subTableAllRowsSuffix: string;
}

function listSubTableItems(items: any[]): any[] {
  const subTables: any[] = [];

  function walk(list: any[]) {
    if (!list?.length) return;
    for (const item of list) {
      if (item.type === 'sub-table' && item.field) {
        subTables.push(item);
      }
      if (isLayoutContainer(item)) {
        walkContainerChildren(item, walk);
      }
    }
  }

  walk(items);
  return subTables;
}

/** 递归收集从表列字段（支持从表内栅格等布局） */
function walkSubTableColumnFields(
  items: any[],
  callback: (field: string, label: string) => void,
) {
  if (!items?.length) return;
  for (const item of items) {
    if (isLayoutContainer(item)) {
      walkContainerChildren(item, (list) => walkSubTableColumnFields(list, callback));
      continue;
    }
    if (item.field) {
      callback(item.field, item.label || item.field);
    }
  }
}

/** 返回从表 children（支持布局容器内嵌套字段） */
export function findParentSubTableChildrenForTarget(
  items: any[],
  targetId: string,
): any[] | null {
  const parent = findParentSubTableItemForTarget(items, targetId);
  return parent?.children || null;
}

/** 判断 targetId 是否位于 items 树中（含布局容器内） */
export function containsFormItemInTree(items: any[], targetId: string): boolean {
  if (!items?.length || !targetId) return false;
  for (const item of items) {
    if (item.id === targetId) return true;
    if (isLayoutContainer(item)) {
      let found = false;
      walkContainerChildren(item, (list) => {
        if (containsFormItemInTree(list, targetId)) {
          found = true;
        }
      });
      if (found) return true;
    }
    if (item.children && containsFormItemInTree(item.children, targetId)) {
      return true;
    }
  }
  return false;
}

export function findParentSubTableItemForTarget(
  items: any[],
  targetId: string,
): any | null {
  if (!items?.length || !targetId) return null;
  for (const item of items) {
    if (
      item.type === 'sub-table' &&
      item.field &&
      containsFormItemInTree(item.children || [], targetId)
    ) {
      return item;
    }
    if (isLayoutContainer(item)) {
      let found: any = null;
      walkContainerChildren(item, (list) => {
        if (!found) {
          found = findParentSubTableItemForTarget(list, targetId);
        }
      });
      if (found) return found;
    }
    if (item.children && item.type !== 'sub-table') {
      const found = findParentSubTableItemForTarget(item.children, targetId);
      if (found) return found;
    }
  }
  return null;
}

/**
 * 字段 JS「依赖字段变化」分区选项（主表一个区、每个从表一个区）
 */
export function buildScriptDependencySelectorSections(
  items: any[],
  options: CollectScriptDependencyFieldsOptions,
): ScriptDependencySelectorSection[] {
  const {
    activeField,
    isInsideSubTable = false,
    parentSubTable = null,
    mainFormGroupLabel,
    subTableSectionLabelPrefix,
    subTableWholeSuffix,
    subTableAllRowsSuffix,
  } = options;

  const sections: ScriptDependencySelectorSection[] = [];

  function formatSubTableSectionLabel(subTable: any) {
    const name = subTable.label || subTable.field;
    return `${subTableSectionLabelPrefix} · ${name}`;
  }

  function createSection(
    key: string,
    label: string,
  ): ScriptDependencySelectorSection {
    return { key, label, options: [] };
  }

  function addOption(
    section: ScriptDependencySelectorSection,
    field: string,
    label: string,
  ) {
    if (!field || field === activeField) return;
    if (section.options.some((item) => item.field === field)) return;
    section.options.push({ field, label: label || field });
  }

  if (isInsideSubTable && parentSubTable) {
    const mainSection = createSection('__main__', mainFormGroupLabel);

    const collectMainRootFields = (mainItems: any[]) => {
      if (!mainItems?.length) return;
      for (const item of mainItems) {
        if (item.type === 'sub-table') {
          continue;
        }
        if (isLayoutContainer(item)) {
          walkContainerChildren(item, collectMainRootFields);
          continue;
        }
        if (item.field) {
          addOption(mainSection, `$root.${item.field}`, item.label || item.field);
        }
      }
    };
    collectMainRootFields(items);

    if (mainSection.options.length > 0) {
      sections.push(mainSection);
    }

    for (const subTable of listSubTableItems(items)) {
      const isCurrentSubTable = parentSubTable.field === subTable.field;
      const section = createSection(
        subTable.field,
        formatSubTableSectionLabel(subTable),
      );
      addOption(
        section,
        `$root.${subTable.field}`,
        `${subTable.label || subTable.field}${subTableWholeSuffix}`,
      );
      walkSubTableColumnFields(subTable.children || [], (colField, colLabel) => {
        if (isCurrentSubTable && colField === activeField) {
          return;
        }
        if (isCurrentSubTable) {
          addOption(section, colField, colLabel);
          addOption(
            section,
            `$root.${subTable.field}.${colField}`,
            `${colLabel}${subTableAllRowsSuffix}`,
          );
        } else {
          addOption(
            section,
            `$root.${subTable.field}.${colField}`,
            colLabel,
          );
        }
      });
      if (section.options.length > 0) {
        sections.push(section);
      }
    }

    return sections;
  }

  const mainSection = createSection('__main__', mainFormGroupLabel);
  const collectMainFields = (mainItems: any[]) => {
    if (!mainItems?.length) return;
    for (const item of mainItems) {
      if (item.type === 'sub-table') {
        continue;
      }
      if (isLayoutContainer(item)) {
        walkContainerChildren(item, collectMainFields);
        continue;
      }
      if (item.field && item.field !== activeField) {
        addOption(mainSection, item.field, item.label || item.field);
      }
    }
  };
  collectMainFields(items);

  if (mainSection.options.length > 0) {
    sections.push(mainSection);
  }

  for (const subTable of listSubTableItems(items)) {
    const section = createSection(
      subTable.field,
      formatSubTableSectionLabel(subTable),
    );
    addOption(
      section,
      subTable.field,
      `${subTable.label || subTable.field}${subTableWholeSuffix}`,
    );
    walkSubTableColumnFields(subTable.children || [], (colField, colLabel) => {
      if (colField === activeField) return;
      addOption(section, `${subTable.field}.${colField}`, colLabel);
    });
    if (section.options.length > 0) {
      sections.push(section);
    }
  }

  return sections;
}

/** @deprecated 使用 buildScriptDependencySelectorSections */
export function collectScriptDependencyFields(
  items: any[],
  options: CollectScriptDependencyFieldsOptions,
): ScriptDependencyFieldInfo[] {
  return buildScriptDependencySelectorSections(items, options).flatMap(
    (section) =>
      section.options.map((option) => ({
        field: option.field,
        label: option.label,
        group: section.label,
      })),
  );
}

export function getScriptDepsForSection(
  section: ScriptDependencySelectorSection,
  scriptDeps: string[] = [],
): string[] {
  const optionFields = new Set(section.options.map((item) => item.field));
  return scriptDeps.filter((dep) => optionFields.has(dep));
}

export function mergeScriptDepsForSection(
  section: ScriptDependencySelectorSection,
  selected: string[],
  scriptDeps: string[] = [],
): string[] {
  const optionFields = new Set(section.options.map((item) => item.field));
  const others = scriptDeps.filter((dep) => !optionFields.has(dep));
  return [...others, ...selected];
}

export function pruneScriptDeps(
  scriptDeps: string[] = [],
  sections: ScriptDependencySelectorSection[] = [],
): string[] {
  const validFields = new Set(
    sections.flatMap((section) => section.options.map((item) => item.field)),
  );
  return scriptDeps.filter((dep) => validFields.has(dep));
}

export function groupScriptDependencyFields(
  fields: ScriptDependencyFieldInfo[],
): Array<{ group: string; fields: ScriptDependencyFieldInfo[] }> {
  const groupMap = new Map<string, ScriptDependencyFieldInfo[]>();
  for (const field of fields) {
    const group = field.group || '';
    if (!groupMap.has(group)) {
      groupMap.set(group, []);
    }
    groupMap.get(group)!.push(field);
  }
  return [...groupMap.entries()].map(([group, groupFields]) => ({
    group,
    fields: groupFields,
  }));
}

function componentTypeToI18nKey(type: string): string {
  const map: Record<string, string> = {
    'sub-table': 'subTable',
    'button-dropdown': 'buttonDropdown',
    'zq-tabs': 'zqTabs',
    'zq-collapse': 'zqCollapse',
    'custom-block': 'customBlock',
    'tree-select': 'treeSelect',
    'money-input': 'moneyInput',
    'formula-input': 'formulaInput',
    'linked-field': 'linkedField',
    'region-selector': 'regionSelector',
    'ai-image-ocr': 'aiImageOcr',
    'table-selector': 'tableSelector',
    'form-selector': 'formSelector',
    'signature-pad': 'signaturePad',
    'qrcode-generator': 'qrcodeGenerator',
    'barcode-generator': 'barcodeGenerator',
    'scan-input': 'scanInput',
    'code-editor': 'codeEditor',
    'json-visual-editor': 'jsonVisualEditor',
    'zq-mark': 'zqMark',
    'code-generator': 'codeGenerator',
    'current-user': 'currentUser',
    'current-datetime': 'currentDatetime',
  };
  if (map[type]) return map[type];
  return type.replace(/-([a-z])/g, (_, char: string) => char.toUpperCase());
}

export function getFormFieldTypeLabel(type?: string): string {
  if (!type) return '—';
  const key = componentTypeToI18nKey(type);
  return `form-design.material.components.${key}`;
}
