import { $t } from '@vben/locales';

import {
  getFormDataLabelFields,
  getFormDataLabelSeparator,
  getSelectorLabelFields,
  getSelectorLabelSeparator,
} from '#/components/form-design/utils/displayLabelFields';
import { extractFieldDataSourceMapFromItems } from '#/views/online-dev/form-manager/utils/extractFormDesignFields';

export type SidebarDisplayStyle = 'facet' | 'form' | 'tree';

export type SidebarFacetHeightMode = 'fixed' | 'fill';

const SELECTOR_COMPONENTS = new Set([
  'department-selector',
  'dept-select',
  'dept-selector',
  'form-selector',
  'position-selector',
  'post-selector',
  'post-select',
  'table-selector',
  'user-select',
  'user-selector',
]);

const TREE_COMPONENTS = new Set(['cascader', 'tree-select']);

const FACET_COMPONENTS = new Set(['select', 'radio', 'checkbox', 'transfer', 'switch']);

const FORM_ONLY_COMPONENTS = new Set([
  'date',
  'date-picker',
  'time',
  'time-picker',
]);

/** 查询表单 Select：默认可搜索，表单设计显式关闭时继承 false */
export function isQuerySelectFilterable(field: any): boolean {
  return field?.props?.filterable !== false;
}

/** 开关组件在列表筛选中统一为 select + 是/否选项 */
export function normalizeSwitchQueryField(field: any) {
  if (
    field.originalComponent === 'switch' &&
    field.component !== 'select'
  ) {
    return {
      ...field,
      component: 'select',
      type: 'eq',
      options: field.options?.length
        ? field.options
        : [
            { label: $t('common.yes'), value: true },
            { label: $t('common.no'), value: false },
          ],
    };
  }
  return field;
}

export function canUseSidebarTreeStyle(field: any): boolean {
  const comp = field.originalComponent || field.component || '';
  return TREE_COMPONENTS.has(comp);
}

export function canUseSidebarFacetStyle(field: any): boolean {
  const comp = field.originalComponent || field.component || '';
  if (TREE_COMPONENTS.has(comp) || FORM_ONLY_COMPONENTS.has(comp)) {
    return false;
  }
  if (SELECTOR_COMPONENTS.has(comp)) return false;
  return true;
}

export function inferDefaultSidebarDisplayStyle(field: any): SidebarDisplayStyle {
  const comp = field.originalComponent || field.component || '';
  if (TREE_COMPONENTS.has(comp)) return 'tree';
  if (FORM_ONLY_COMPONENTS.has(comp) || SELECTOR_COMPONENTS.has(comp)) {
    return 'form';
  }
  if (FACET_COMPONENTS.has(comp) || comp === 'input' || !comp) {
    return 'facet';
  }
  return 'form';
}

export function resolveSidebarDisplayStyle(field: any): SidebarDisplayStyle {
  const raw = field.sidebarDisplayStyle as SidebarDisplayStyle | undefined;
  if (raw === 'tree' && canUseSidebarTreeStyle(field)) return 'tree';
  if (raw === 'facet' && canUseSidebarFacetStyle(field)) return 'facet';
  if (raw === 'form') return 'form';
  return inferDefaultSidebarDisplayStyle(field);
}

/** 侧栏 facet 是否多选（与 buildFilterQueryParams 一致） */
export function isSidebarFacetMultiple(field: any): boolean {
  if (field.type === 'eq' && !field.multiple) return false;
  return (
    field.multiple === true ||
    field.type === 'in' ||
    field.type === 'range'
  );
}

export interface ListFilterFieldLookupOptions {
  /**
   * 分栏+右侧顶部搜索：与 getMergedSplitFilterValues 一致，同字段以 queryFields 为准。
   * 未开启时默认侧栏优先（纯侧栏筛选场景）。
   */
  preferQueryFields?: boolean;
}

/** 从 list_config 中查找筛选字段配置（顶部查询 + 侧栏筛选） */
export function getListFilterFieldConfig(
  fieldName: string,
  listConfig?: {
    queryFields?: any[];
    sidebarFilterFields?: any[];
  },
  options?: ListFilterFieldLookupOptions,
) {
  const sidebar = listConfig?.sidebarFilterFields || [];
  const queryFields = listConfig?.queryFields || [];

  if (options?.preferQueryFields) {
    const fromQuery = queryFields.find((f: any) => f.field === fieldName);
    if (fromQuery) return fromQuery;
    return sidebar.find((f: any) => f.field === fieldName);
  }

  const fromSidebar = sidebar.find((f: any) => f.field === fieldName);
  if (fromSidebar) return fromSidebar;
  return queryFields.find((f: any) => f.field === fieldName);
}

/** 从 form_config.items 提取字段 -> dataSource */
export function extractFieldDataSourceMap(
  items: any[],
): Record<string, { componentType: string; dataSource: any }> {
  return extractFieldDataSourceMapFromItems(items);
}

export function resolveFilterFieldSourceMeta(
  field: any,
  formDataSourceMap?: Record<string, { componentType: string; dataSource: any }>,
) {
  const fromForm = formDataSourceMap?.[field.field]?.dataSource;
  const dataSourceType =
    field.dataSourceType ||
    field.props?.dataSourceType ||
    fromForm?.type ||
    'static';

  // 勿用 `[] || x`：空数组为 truthy，会挡住列表/遗留配置中的多字段
  const pickNonEmptyFields = (
    ...candidates: Array<null | string[] | undefined>
  ): string[] | undefined => {
    for (const c of candidates) {
      if (Array.isArray(c) && c.some((f) => String(f || '').trim())) {
        return c;
      }
    }
    return undefined;
  };

  const labelSource = {
    formLabelField:
      fromForm?.formLabelField || field.labelField || fromForm?.labelField,
    formLabelFields: pickNonEmptyFields(
      fromForm?.formLabelFields,
      field.labelFields,
      field.formLabelFields,
      fromForm?.labelFields,
    ),
    formLabelSeparator:
      fromForm?.formLabelSeparator ??
      field.labelSeparator ??
      field.formLabelSeparator ??
      fromForm?.labelSeparator,
    labelField:
      field.labelField || fromForm?.labelField || fromForm?.formLabelField,
    labelFields: pickNonEmptyFields(
      field.labelFields,
      fromForm?.labelFields,
      fromForm?.formLabelFields,
      field.formLabelFields,
    ),
    labelSeparator:
      field.labelSeparator ??
      fromForm?.labelSeparator ??
      fromForm?.formLabelSeparator ??
      field.formLabelSeparator,
  };

  const formDataLabels = getFormDataLabelFields(labelSource);
  const selectorLabels = getSelectorLabelFields(labelSource);
  const labelFields =
    formDataLabels.length > 0
      ? formDataLabels
      : selectorLabels.length > 0
        ? selectorLabels
        : undefined;
  const labelField = labelFields?.[0] || labelSource.labelField || 'name';
  const labelSeparator =
    formDataLabels.length > 0
      ? getFormDataLabelSeparator(labelSource)
      : getSelectorLabelSeparator(labelSource);

  return {
    dataSourceType,
    dictCode: field.dictCode || fromForm?.dictCode || '',
    dataSourceCode:
      field.dataSourceCode ||
      field.props?.dataSourceCode ||
      fromForm?.dataSourceCode ||
      '',
    formCode: field.formCode || fromForm?.formCode || '',
    valueField:
      field.valueField ||
      fromForm?.formValueField ||
      fromForm?.valueField ||
      'id',
    labelField,
    labelFields,
    labelSeparator,
    labelSource: {
      formLabelField: labelField,
      formLabelFields: labelFields,
      formLabelSeparator: labelSeparator,
      labelField,
      labelFields,
      labelSeparator,
    },
  };
}

/** 是否使用字典 / 表单数据 / 外部数据源（非静态选项） */
export function usesDynamicFilterOptions(
  field: any,
  formDataSourceMap?: Record<string, { componentType: string; dataSource: any }>,
): boolean {
  const meta = resolveFilterFieldSourceMeta(field, formDataSourceMap);
  if (meta.dataSourceType === 'dict') return !!meta.dictCode;
  if (meta.dataSourceType === 'formData') return !!meta.formCode;
  if (meta.dataSourceType === 'dataSource') return !!meta.dataSourceCode;
  return false;
}

/** 是否应使用设计器中的静态 options */
export function shouldUseStaticFilterOptions(
  field: any,
  formDataSourceMap?: Record<string, { componentType: string; dataSource: any }>,
): boolean {
  if (
    field.originalComponent === 'switch' ||
    field.component === 'switch'
  ) {
    return true;
  }
  return !usesDynamicFilterOptions(field, formDataSourceMap);
}

/** 运行时：从表单配置补全筛选字段的数据源，并去掉无效的静态占位选项 */
export function enrichFilterFieldFromFormConfig(
  field: any,
  formItems: any[],
): any {
  const map =
    formItems?.length > 0 ? extractFieldDataSourceMap(formItems) : undefined;
  const meta = resolveFilterFieldSourceMeta(field, map);
  const next = {
    ...field,
    ...meta,
  };
  if (!shouldUseStaticFilterOptions(next, map)) {
    return { ...next, options: undefined };
  }
  return next;
}

/** 补全表单选择器 / 表格选择器在列表筛选中的数据源配置 */
export function enrichSelectorFilterField(
  qf: any,
  availableFields: any[],
) {
  const comp = qf.originalComponent || qf.component;
  let field = qf;
  const sourceField = availableFields.find((f: any) => f.field === qf.field);
  if (sourceField) {
    const dsType =
      sourceField.dataSourceType ||
      sourceField.props?.dataSourceType ||
      field.dataSourceType ||
      '';
    field = {
      ...field,
      dataSourceType: dsType || field.dataSourceType || '',
      dictCode: field.dictCode || sourceField.dictCode || '',
      dataSourceCode: field.dataSourceCode || sourceField.dataSourceCode || '',
      formCode: field.formCode || sourceField.formCode || '',
      valueField: field.valueField || sourceField.valueField || 'id',
      labelField: field.labelField || sourceField.labelField || 'name',
      labelFields: field.labelFields || sourceField.labelFields,
      labelSeparator:
        field.labelSeparator ?? sourceField.labelSeparator,
    };
    if (!shouldUseStaticFilterOptions(field)) {
      field = { ...field, options: undefined };
    }
  }
  if (
    (comp === 'form-selector' || comp === 'table-selector') &&
    !field.formCode &&
    !field.dictCode &&
    !field.dataSourceCode &&
    sourceField
  ) {
    field = {
      ...field,
      formCode: sourceField.formCode || '',
      valueField: sourceField.valueField || 'id',
      labelField: sourceField.labelField || 'name',
      labelFields: sourceField.labelFields || field.labelFields,
      labelSeparator:
        sourceField.labelSeparator ?? field.labelSeparator,
      dataSourceType: sourceField.dataSourceType || '',
      dictCode: sourceField.dictCode || '',
      dataSourceCode: sourceField.dataSourceCode || '',
      columns: sourceField.columns,
      searchFields: sourceField.searchFields,
    };
  }
  return normalizeSwitchQueryField(field);
}

export function normalizeSidebarFilterFieldMeta(qf: any) {
  return {
    ...qf,
    sidebarDisplayStyle: resolveSidebarDisplayStyle(qf),
    facetShowSearch: qf.facetShowSearch ?? true,
    facetShowCheckbox: qf.facetShowCheckbox ?? true,
    facetHeightMode:
      qf.facetHeightMode === 'fill' ? 'fill' : ('fixed' as SidebarFacetHeightMode),
    facetMaxHeight: qf.facetMaxHeight ?? 160,
  };
}

/** 侧栏 / 卡片展示用：合并动态选项后的字段列表 */
export function resolveFilterFieldsForDisplay(
  fields: any[],
  dynamicOptions: Record<string, any[]>,
  formItems?: any[],
) {
  const dsMap =
    formItems?.length > 0 ? extractFieldDataSourceMap(formItems) : undefined;
  return fields.map((field: any) => {
    const normalized = normalizeSwitchQueryField(field);
    const withMeta = normalizeSidebarFilterFieldMeta(normalized);
    const dynamicOpts = dynamicOptions[withMeta.field];
    if (dynamicOpts && dynamicOpts.length > 0) {
      return { ...withMeta, options: dynamicOpts };
    }
    if (!shouldUseStaticFilterOptions(withMeta, dsMap)) {
      return { ...withMeta, options: undefined };
    }
    return withMeta;
  });
}

/** ElTree 数据：保证 label / value / children */
export function normalizeTreeFilterNodes(
  nodes: any[],
): Array<{ label: string; value: any; children?: any[] }> {
  if (!Array.isArray(nodes)) return [];
  return nodes.map((node) => ({
    label: node.label ?? String(node.value ?? ''),
    value: node.value,
    children: node.children?.length
      ? normalizeTreeFilterNodes(node.children)
      : undefined,
  }));
}

/** 扁平 options 转 facet 列表项 */
export function flattenFacetOptions(
  options: any[],
): Array<{ label: string; value: any }> {
  if (!Array.isArray(options)) return [];
  return options.map((opt) => ({
    label: opt.label ?? String(opt.value ?? ''),
    value: opt.value,
  }));
}

/** options 是否含子节点（级联/树形数据源） */
export function hasHierarchicalOptions(options: any[]): boolean {
  if (!Array.isArray(options)) return false;
  return options.some(
    (opt) => Array.isArray(opt.children) && opt.children.length > 0,
  );
}

/** 侧栏列表/树形展示：统一转为 ElTree 节点 */
export function buildSidebarFilterTreeData(
  options: any[],
): Array<{ label: string; value: any; children?: any[] }> {
  if (!Array.isArray(options) || options.length === 0) return [];
  if (hasHierarchicalOptions(options)) {
    return normalizeTreeFilterNodes(options);
  }
  return flattenFacetOptions(options).map((opt) => ({
    label: opt.label,
    value: opt.value,
  }));
}

export function isSidebarOptionsTreeStyle(style?: string): boolean {
  return style === 'facet' || style === 'tree';
}

export function isSidebarFacetFillHeight(field: any): boolean {
  return field.facetHeightMode === 'fill';
}
