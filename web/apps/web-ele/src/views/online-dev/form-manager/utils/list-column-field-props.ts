import type { ListColumnLeaf } from '#/views/online-dev/form-manager/types/list-column';
import type { FormViewKanbanCardFieldProps } from '#/views/online-dev/form-manager/views/types';

import { generateDisplayField } from './list-field-display';

export interface FormFieldLike {
  component?: string;
  field: string;
  label?: string;
  options?: any[];
  props?: Record<string, any>;
  dbType?: string;
  isNumeric?: boolean;
  dataSourceType?: string;
  dictCode?: string;
  dataSourceCode?: string;
  formCode?: string;
  valueField?: string;
  labelField?: string;
  columns?: any[];
  searchFields?: any[];
}

export function isOptionComponent(componentType?: string): boolean {
  return ['cascader', 'checkbox', 'radio', 'select', 'tree-select', 'transfer'].includes(
    componentType || '',
  );
}

export function isRelationComponent(componentType?: string): boolean {
  return [
    'department-selector',
    'dept-select',
    'dept-selector',
    'org-selector',
    'position-selector',
    'post-selector',
    'region-selector',
    'role-selector',
    'user-select',
    'user-selector',
  ].includes(componentType || '');
}

export function isUserSelectorComponent(componentType?: string): boolean {
  return ['user-select', 'user-selector', 'UserSelector'].includes(
    componentType || '',
  );
}

export function isFormDataSelectorComponent(field: FormFieldLike): boolean {
  return (
    field.component === 'form-selector' ||
    field.component === 'table-selector' ||
    (!!field.formCode && isOptionComponent(field.component))
  );
}

/** 是否展示逐项 Tag 样式配置（静态 / 字典 / 开关） */
export function supportsPerOptionTagConfig(col: {
  component?: string;
  originalComponent?: string;
  dataSourceType?: string;
  dictCode?: string;
}): boolean {
  const component = col.originalComponent || col.component;
  if (component === 'switch') return true;
  const ds = col.dataSourceType || 'static';
  if (ds === 'formData' || ds === 'dataSource') return false;
  if (ds === 'dict') return !!col.dictCode;
  return ds === 'static' || !ds;
}

/** 从表单字段推断列表列初始 options（含 tagType 占位） */
export function resolveColumnOptionsForField(
  field: FormFieldLike,
  translate?: (key: string) => string,
): Array<{ label: string; value: any; tagType?: string }> | undefined {
  const t = translate || ((key: string) => key);
  if (field.component === 'switch') {
    return [
      { label: t('common.yes'), value: true, tagType: 'success' },
      { label: t('common.no'), value: false, tagType: 'danger' },
    ];
  }
  const ds = field.dataSourceType || field.props?.dataSourceType || 'static';
  if (ds === 'formData' || ds === 'dataSource') {
    return undefined;
  }
  if (ds === 'dict' && field.dictCode) {
    return undefined;
  }
  if (field.options?.length) {
    return field.options.map((opt: any) => ({
      ...opt,
      tagType: opt.tagType || '',
    }));
  }
  const propOptions = field.props?.options;
  if (Array.isArray(propOptions) && propOptions.length) {
    return propOptions.map((opt: any) => ({
      ...opt,
      tagType: opt.tagType || '',
    }));
  }
  return undefined;
}

function getDefaultFilterType(
  componentType: string,
): 'date-range' | 'dept-select' | 'input' | 'select' | 'user-select' {
  switch (componentType) {
    case 'date-picker':
      return 'date-range';
    case 'department-selector':
    case 'dept-select':
    case 'dept-selector':
      return 'dept-select';
    case 'user-select':
    case 'user-selector':
      return 'user-select';
    case 'switch':
      return 'select';
    default:
      if (isOptionComponent(componentType)) return 'select';
  }
  return 'input';
}

/** 从表单字段创建列表列叶子配置（与 list-design.addListColumn 对齐） */
export function createListColumnFromFormField(
  field: FormFieldLike,
  translate?: (key: string) => string,
): ListColumnLeaf {
  const hasOptions = isOptionComponent(field.component);
  const isRelation = isRelationComponent(field.component);
  const isFormDataSelector = isFormDataSelectorComponent(field);
  const isSwitch = field.component === 'switch';
  const dataSourceType =
    field.dataSourceType || field.props?.dataSourceType || '';
  const isStaticOptions =
    hasOptions && !field.dictCode && (!dataSourceType || dataSourceType === 'static');
  const clonedOptions = resolveColumnOptionsForField(field, translate);
  const isDatetimeField =
    field.dbType?.toLowerCase().includes('timestamp') ||
    field.dbType?.toLowerCase().includes('datetime') ||
    false;
  const defaultFilterType = getDefaultFilterType(field.component || '');

  return {
    type: 'field',
    label: field.label || field.field,
    field: field.field,
    sortable: false,
    sortType: 'frontend',
    filterable: false,
    filterType: defaultFilterType,
    filterQueryType: 'range',
    filterShowTime: isDatetimeField,
    filterMultiple: true,
    fixed: false,
    align: 'left',
    width: '',
    minWidth: '',
    resizable: true,
    showOverflowTooltip: true,
    ellipsis: true,
    copyable: false,
    formatter: 'none',
    formatPattern: '',
    prefix: '',
    suffix: '',
    originalComponent: field.component,
    options: clonedOptions,
    showAsTag: hasOptions || isSwitch,
    isRelation,
    showDisplayName: isRelation,
    displayField: isRelation
      ? generateDisplayField(field.field)
      : isStaticOptions
        ? `${field.field}_label`
        : field.dataSourceType === 'dict' && field.dictCode
          ? `${field.field}_label`
          : '',
    isUserSelector: isUserSelectorComponent(field.component),
    showAsAvatar: isUserSelectorComponent(field.component),
    dbType: field.dbType || '',
    isNumeric: field.isNumeric ?? false,
    summaryEnabled: false,
    isFormDataSelector,
    formCode: field.formCode || field.props?.formCode || '',
    valueField: field.valueField || field.props?.valueField || 'id',
    labelField: field.labelField || field.props?.labelField || 'name',
    labelFields: field.labelFields,
    labelSeparator: field.labelSeparator,
    dataSourceType,
    dictCode: field.dictCode || field.props?.dictCode || '',
    dataSourceCode: field.dataSourceCode || field.props?.dataSourceCode || '',
    columns: field.columns || field.props?.columns,
    searchFields: field.searchFields || field.props?.searchFields,
    displayFieldName: '',
    displayFieldOptions: [],
    displayFieldOptionsLoading: false,
    optionsLoading: false,
    isVirtualField: field.props?.isVirtualField ?? false,
    valueSourceField: field.props?.valueSourceField || '',
    valueDisplayField: field.props?.valueDisplayField || '',
    showVirtualValue: true,
  };
}

/** 列表列配置 -> 看板卡片 fieldProps */
export function listColumnToKanbanFieldProps(
  col: ListColumnLeaf,
): FormViewKanbanCardFieldProps {
  const keepPerOptionTag = supportsPerOptionTagConfig(col);
  return {
    showAsAvatar:
      col.showAsAvatar === true
        ? true
        : col.showAsAvatar === false
          ? false
          : undefined,
    showAsTag: col.showAsTag ? true : col.showAsTag === false ? false : undefined,
    showDisplayName: col.showDisplayName ? true : undefined,
    displayField: col.displayField || undefined,
    formatter: col.formatter && col.formatter !== 'none' ? col.formatter : 'none',
    prefix: col.prefix || '',
    suffix: col.suffix || '',
    tagEffect: (col as any).tagEffect || undefined,
    tagRound:
      (col as any).tagRound === true
        ? true
        : (col as any).tagRound === false
          ? false
          : undefined,
    options:
      keepPerOptionTag && Array.isArray(col.options)
        ? col.options.map((opt: any) => ({
            label: String(opt?.label ?? opt?.value ?? ''),
            value: opt?.value ?? opt?.key,
            tagType: opt?.tagType || '',
            color: opt?.color,
          }))
        : undefined,
  };
}

/** 看板 fieldProps 变更 -> 列表列 patch */
export function kanbanFieldPropsToListColumnPatch(
  patch: Partial<FormViewKanbanCardFieldProps>,
): Record<string, any> {
  const result: Record<string, any> = {};
  if (patch.showAsAvatar !== undefined) result.showAsAvatar = patch.showAsAvatar;
  if (patch.showAsTag !== undefined) result.showAsTag = patch.showAsTag;
  if (patch.showDisplayName !== undefined) result.showDisplayName = patch.showDisplayName;
  if (patch.displayField !== undefined) result.displayField = patch.displayField;
  if (patch.formatter !== undefined) result.formatter = patch.formatter;
  if (patch.prefix !== undefined) result.prefix = patch.prefix;
  if (patch.suffix !== undefined) result.suffix = patch.suffix;
  if (patch.tagEffect !== undefined) result.tagEffect = patch.tagEffect;
  if (patch.tagRound !== undefined) result.tagRound = patch.tagRound;
  if (patch.options !== undefined) {
    result.options = patch.options.map((opt) => ({
      label: opt.label,
      value: opt.value,
      tagType: opt.tagType || '',
      color: opt.color,
    }));
  }
  return result;
}

/** 合并列表列与看板 fieldProps（列表列优先，与 FormDataList 卡片逻辑一致） */
export function mergeKanbanFieldProps(
  field: string,
  fieldProps: Record<string, FormViewKanbanCardFieldProps> | undefined,
  listColumn: ListColumnLeaf | null | undefined,
): FormViewKanbanCardFieldProps {
  const kanbanProps = fieldProps?.[field] || {};
  if (!listColumn) return kanbanProps;
  return {
    ...kanbanProps,
    ...listColumnToKanbanFieldProps(listColumn),
  };
}

export type TagEffect = 'dark' | 'light' | 'plain';

/** 解析 ElTag 的 effect / round（列表列、看板 fieldProps 通用） */
export function resolveTagElProps(config?: {
  tagEffect?: string;
  tagRound?: boolean;
}): { effect: TagEffect; round: boolean } {
  const effect = config?.tagEffect;
  return {
    effect:
      effect === 'dark' || effect === 'light' || effect === 'plain' ? effect : 'light',
    round: !!config?.tagRound,
  };
}
