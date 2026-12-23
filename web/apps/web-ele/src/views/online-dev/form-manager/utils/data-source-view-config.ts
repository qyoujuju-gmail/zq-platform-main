/**
 * 数据源视图配置：与列表视图 list_config 展示段对齐，并保留数据源专属字段。
 */
import type { ListColumnLeaf, ListColumnNode } from '../types/list-column';
import {
  createDefaultListCellPopoverConfig,
  isListColumnGroup,
  normalizeListCellPopoverConfig,
} from '../types/list-column';
import { flattenListColumns, normalizeListColumns } from '#/utils/list-column-tree';

import {
  createDefaultDataQuerySettings,
  normalizeDataQuerySettings,
} from './list-data-query-settings';
import {
  createCardTemplateBlocks,
  createDefaultListFixedCardFields,
  normalizeListCardBlocks,
  type FormViewCardBlock,
} from './card-blocks';
import {
  getDefaultQueryType,
  mapQueryComponent,
} from './list-query-field-design';
import { isUserSelectorComponent } from './list-column-field-props';

export type FormContainerType = 'dialog' | 'drawer' | 'layout' | 'page';

export interface FormContainerSettings {
  containerType: FormContainerType;
  dialog: {
    width: string;
    fullscreen: boolean;
    draggable: boolean;
    closeOnClickModal: boolean;
    closeOnPressEscape: boolean;
  };
  drawer: {
    size: string;
    direction: 'btt' | 'ltr' | 'rtl' | 'ttb';
    withHeader: boolean;
    closeOnClickModal: boolean;
    closeOnPressEscape: boolean;
  };
  page: {
    showBackButton: boolean;
    openInNewTab: boolean;
  };
  layout: {
    showBackButton: boolean;
    renderMode: 'condition' | 'route';
  };
  showConfirmButton: boolean;
  afterSaveAction: 'close' | 'continueAdd' | 'editMode';
}

function createDefaultContainerSettings(): FormContainerSettings {
  return {
    containerType: 'drawer',
    dialog: {
      width: '800px',
      fullscreen: false,
      draggable: true,
      closeOnClickModal: true,
      closeOnPressEscape: true,
    },
    drawer: {
      size: '800px',
      direction: 'rtl',
      withHeader: true,
      closeOnClickModal: true,
      closeOnPressEscape: true,
    },
    page: {
      showBackButton: true,
      openInNewTab: true,
    },
    layout: {
      showBackButton: true,
      renderMode: 'condition',
    },
    showConfirmButton: true,
    afterSaveAction: 'close',
  };
}

export interface FormViewDataSourceFieldCatalogItem {
  field: string;
  label: string;
}

/** 与列表 queryFields 对齐，另保留 paramName */
export interface FormViewDataSourceQueryField {
  field: string;
  label: string;
  type: string;
  component?: string;
  originalComponent?: string;
  /** 栅格宽度 3/4/6/8/12/24；旧配置可能为 px */
  width?: number;
  hidden?: boolean;
  showTime?: boolean;
  multiple?: boolean;
  caseSensitive?: boolean;
  options?: Array<{ label: string; value: any; tagType?: string; color?: string }>;
  props?: Record<string, any>;
  formCode?: string;
  valueField?: string;
  labelField?: string;
  dataSourceType?: string;
  dictCode?: string;
  dataSourceCode?: string;
  columns?: any[];
  searchFields?: any[];
  dbType?: string;
  defaultValue?: any;
  /** 映射到数据源入参名，默认与 field 同名 */
  paramName?: string;
  /** 分栏：侧栏 / 顶部 */
  filterPlacement?: 'sidebar' | 'top';
  sidebarDisplayStyle?: string;
  facetShowSearch?: boolean;
  facetShowCheckbox?: boolean;
  facetMaxHeight?: number;
}

export interface FormViewDataSourceStaticParam {
  name: string;
  value: any;
  /** 展示名（来自数据源参数定义） */
  label?: string;
  type?: string;
  required?: boolean;
  /** 数据源参数默认值 */
  default?: any;
}

export interface FormViewDataSourceSplitSettings {
  rightListType: 'card' | 'table';
  width: number;
  minWidth: number;
  maxWidth: number;
  collapsible: boolean;
  defaultCollapsed: boolean;
  submitMode: 'auto' | 'manual';
  showReset: boolean;
  showRightSearch: boolean;
  title: string;
}

export interface FormViewDataSourceTableSettings {
  showPagination: boolean;
  useCursorPagination?: boolean;
  pageSize: number;
  showIndex: boolean;
  showSelection: boolean;
  stripe: boolean;
  border: boolean;
  size: 'default' | 'large' | 'small';
  height?: string;
  defaultSort: Array<{ field: string; order: 'asc' | 'desc' }>;
  defaultFilterMode: 'conditions' | 'sql';
  defaultFilterSql: string;
  defaultFilterLogic: 'and' | 'or';
  defaultFilters: Array<{
    field: string;
    operator: string;
    value: string;
    valueType?: 'fixed' | 'variable';
    valueVariable?: 'currentDeptId' | 'currentUserId';
  }>;
  showSummary: boolean;
  summaryType: 'avg' | 'count' | 'max' | 'min' | 'sum';
  summaryPrecision: number;
}

export interface FormViewDataSourceCardSettings {
  columns: number;
  gap: number;
  shadow: 'always' | 'hover' | 'never';
  pageSize: number;
  showPagination: boolean;
  useCursorPagination?: boolean;
}

export interface FormViewDataSourceCardFields {
  icon: any;
  title: any;
  subtitle: any;
  description: any;
  tags: any[];
  footerLeft: any;
  footerRight: any;
}

export interface FormViewDataSourceButtons {
  showAdd: boolean;
  showEdit: boolean;
  showDelete: boolean;
  showView: boolean;
  showExport: boolean;
  showImport: boolean;
  showBatchDelete: boolean;
}

export interface FormViewDataSourceTreeSettings {
  enabled: boolean;
  parentField: string;
  lazy: boolean;
  defaultExpandAll: boolean;
  indent: number;
  checkStrictly: boolean;
}

/** 数据源视图完整配置 */
export interface FormViewDataSourceConfig extends FormContainerSettings {
  dataSourceCode: string;
  executeMethod: 'get' | 'post';
  fieldCatalog: FormViewDataSourceFieldCatalogItem[];
  selectedQueryFields: string[];
  selectedListFields: string[];
  queryFields: FormViewDataSourceQueryField[];
  sidebarFilterFields: FormViewDataSourceQueryField[];
  /** 列树（与列表 columns 同构） */
  columns: ListColumnNode[];
  filterParamMapping: Record<string, string>;
  staticParams: FormViewDataSourceStaticParam[];
  listType: 'card' | 'split' | 'table';
  split: FormViewDataSourceSplitSettings;
  table: FormViewDataSourceTableSettings;
  card: FormViewDataSourceCardSettings;
  cardFields: FormViewDataSourceCardFields;
  /** 卡片标题字段（区块模型） */
  cardTitleField?: string;
  /** 卡片区块布局（权威来源） */
  cardBlocks?: FormViewCardBlock[];
  buttons: FormViewDataSourceButtons;
  buttonHooks: any[];
  customButtons: any[];
  tree: FormViewDataSourceTreeSettings;
}

export function createDefaultDataSourceSplitSettings(): FormViewDataSourceSplitSettings {
  return {
    rightListType: 'table',
    width: 280,
    minWidth: 220,
    maxWidth: 400,
    collapsible: true,
    defaultCollapsed: false,
    submitMode: 'auto',
    showReset: true,
    showRightSearch: false,
    title: '',
  };
}

export function createDefaultDataSourceTableSettings(): FormViewDataSourceTableSettings {
  const dataQuery = createDefaultDataQuerySettings();
  return {
    showPagination: true,
    useCursorPagination: false,
    pageSize: 20,
    showIndex: true,
    showSelection: true,
    stripe: true,
    border: true,
    size: 'default',
    height: 'auto',
    defaultSort: dataQuery.defaultSort,
    defaultFilterMode: 'conditions',
    defaultFilterSql: '',
    defaultFilterLogic: 'and',
    defaultFilters: [],
    showSummary: false,
    summaryType: 'sum',
    summaryPrecision: 2,
  };
}

export function createDefaultDataSourceCardSettings(): FormViewDataSourceCardSettings {
  return {
    columns: 4,
    gap: 16,
    shadow: 'hover',
    pageSize: 12,
    showPagination: true,
    useCursorPagination: false,
  };
}

export function createDefaultDataSourceCardFields(): FormViewDataSourceCardFields {
  return createDefaultListFixedCardFields();
}

export function createDefaultDataSourceButtons(): FormViewDataSourceButtons {
  return {
    showAdd: false,
    showEdit: false,
    showDelete: false,
    showView: false,
    showExport: false,
    showImport: false,
    showBatchDelete: false,
  };
}

export function createDefaultDataSourceTreeSettings(): FormViewDataSourceTreeSettings {
  return {
    enabled: false,
    parentField: 'parent_id',
    lazy: false,
    defaultExpandAll: false,
    indent: 16,
    checkStrictly: false,
  };
}

export function createDefaultDataSourceViewConfig(): FormViewDataSourceConfig {
  const container = createDefaultContainerSettings();
  return {
    ...container,
    dataSourceCode: '',
    executeMethod: 'get',
    fieldCatalog: [],
    selectedQueryFields: [],
    selectedListFields: [],
    queryFields: [],
    sidebarFilterFields: [],
    columns: [],
    filterParamMapping: {},
    staticParams: [],
    listType: 'table',
    split: createDefaultDataSourceSplitSettings(),
    table: createDefaultDataSourceTableSettings(),
    card: createDefaultDataSourceCardSettings(),
    cardFields: createDefaultDataSourceCardFields(),
    cardTitleField: '',
    cardBlocks: createCardTemplateBlocks('classic'),
    buttons: createDefaultDataSourceButtons(),
    buttonHooks: [],
    customButtons: [],
    tree: createDefaultDataSourceTreeSettings(),
  };
}

/** 从目录项创建查询字段（默认 input） */
export function createDataSourceQueryField(
  catalogItem: FormViewDataSourceFieldCatalogItem,
  overrides?: Partial<FormViewDataSourceQueryField>,
): FormViewDataSourceQueryField {
  const component = overrides?.component || 'input';
  const original = overrides?.originalComponent || component;
  return {
    label: catalogItem.label || catalogItem.field,
    type: overrides?.type || getDefaultQueryType(original),
    component: mapQueryComponent(component),
    originalComponent: original,
    width: 6,
    hidden: false,
    showTime: false,
    multiple: false,
    caseSensitive: true,
    options: [],
    paramName: catalogItem.field,
    ...overrides,
    field: catalogItem.field,
  };
}

/** 从目录项创建列表叶子列（不含关联显示名/头像） */
export function createDataSourceListColumn(
  catalogItem: FormViewDataSourceFieldCatalogItem,
  overrides?: Partial<ListColumnLeaf>,
): ListColumnLeaf {
  const component =
    overrides?.component ||
    overrides?.originalComponent ||
    'input';
  const isUser = isUserSelectorComponent(String(component));
  return {
    label: catalogItem.label || catalogItem.field,
    sortable: false,
    sortType: 'frontend',
    filterable: false,
    filterType: 'input',
    filterQueryType: 'range',
    filterShowTime: false,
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
    originalComponent: 'input',
    options: [],
    showAsTag: false,
    tagEffect: 'light',
    tagRound: false,
    isRelation: false,
    showDisplayName: false,
    displayField: '',
    isUserSelector: isUser,
    // 未显式配置时保持 undefined，运行态对用户字段默认显示头像
    showAsAvatar: isUser ? true : undefined,
    dbType: '',
    isNumeric: false,
    summaryEnabled: false,
    isFormDataSelector: false,
    isVirtualField: false,
    showVirtualValue: false,
    cellPopover: createDefaultListCellPopoverConfig(),
    ...overrides,
    field: catalogItem.field,
  };
}

const GRID_WIDTHS = new Set([3, 4, 6, 8, 12, 24]);

function migrateQueryFieldWidth(width: unknown): number {
  const n = Number(width);
  if (!Number.isFinite(n) || n <= 0) return 6;
  // 旧配置用 px（如 160），映射到栅格 6
  if (!GRID_WIDTHS.has(n)) return 6;
  return n;
}

export function normalizeDataSourceQueryField(
  item: Record<string, any>,
  catalogLabel?: string,
): FormViewDataSourceQueryField {
  const field = String(item.field || '').trim();
  const originalComponent = String(
    item.originalComponent || item.component || 'input',
  );
  const component = mapQueryComponent(
    String(item.component || originalComponent || 'input'),
  );
  return {
    field,
    label: String(item.label || catalogLabel || field),
    type: String(item.type || getDefaultQueryType(originalComponent)),
    component,
    originalComponent,
    width: migrateQueryFieldWidth(item.width),
    hidden: Boolean(item.hidden),
    showTime: Boolean(item.showTime),
    multiple: Boolean(item.multiple),
    caseSensitive: item.caseSensitive !== false,
    options: Array.isArray(item.options) ? item.options : [],
    props: item.props && typeof item.props === 'object' ? item.props : undefined,
    formCode: item.formCode || '',
    valueField: item.valueField || 'id',
    labelField: item.labelField || 'name',
    dataSourceType: item.dataSourceType || '',
    dictCode: item.dictCode || '',
    dataSourceCode: item.dataSourceCode || '',
    columns: item.columns,
    searchFields: item.searchFields,
    dbType: item.dbType || '',
    defaultValue: item.defaultValue,
    paramName: String(item.paramName || field).trim() || field,
    filterPlacement:
      item.filterPlacement === 'sidebar' ? 'sidebar' : 'top',
    sidebarDisplayStyle:
      item.sidebarDisplayStyle === 'facet' ||
      item.sidebarDisplayStyle === 'form' ||
      item.sidebarDisplayStyle === 'tree'
        ? item.sidebarDisplayStyle
        : item.filterPlacement === 'sidebar'
          ? Array.isArray(item.options) && item.options.length > 0
            ? 'facet'
            : 'form'
          : undefined,
    facetShowSearch: item.facetShowSearch,
    facetShowCheckbox: item.facetShowCheckbox,
    facetMaxHeight: item.facetMaxHeight,
  };
}

function normalizeColumnLeaf(
  item: Record<string, any>,
  catalogLabel?: string,
): ListColumnLeaf {
  const field = String(item.field || '').trim();
  const align = item.align;
  return {
    ...item,
    field,
    label: String(item.label || catalogLabel || field),
    sortable: Boolean(item.sortable),
    sortType: item.sortType === 'backend' ? 'backend' : 'frontend',
    filterable: Boolean(item.filterable),
    filterType: item.filterType || 'input',
    fixed:
      item.fixed === true || item.fixed === 'left' || item.fixed === 'right'
        ? item.fixed
        : false,
    align:
      align === 'left' || align === 'center' || align === 'right'
        ? align
        : 'left',
    width: item.width != null ? item.width : '',
    minWidth: item.minWidth != null ? item.minWidth : '',
    resizable: item.resizable !== false,
    showOverflowTooltip: item.showOverflowTooltip !== false,
    ellipsis: item.ellipsis !== false,
    copyable: Boolean(item.copyable),
    formatter: item.formatter ? String(item.formatter) : 'none',
    formatPattern: item.formatPattern || '',
    prefix: item.prefix || '',
    suffix: item.suffix || '',
    options: Array.isArray(item.options) ? item.options : [],
    showAsTag: Boolean(item.showAsTag),
    tagEffect: item.tagEffect || 'light',
    tagRound: Boolean(item.tagRound),
    // 卡片/列表展示属性需可持久化（封面头像、Tag、格式化等）
    // showAsAvatar 保留三态：未配置时 undefined，运行态对用户字段默认开
    showDisplayName: Boolean(item.showDisplayName),
    showAsAvatar:
      item.showAsAvatar === undefined || item.showAsAvatar === null
        ? undefined
        : Boolean(item.showAsAvatar),
    displayField: item.displayField || '',
    isRelation: Boolean(item.isRelation),
    isUserSelector:
      item.isUserSelector !== undefined && item.isUserSelector !== null
        ? Boolean(item.isUserSelector)
        : isUserSelectorComponent(
            item.originalComponent || item.component || '',
          ),
    component: item.component || item.originalComponent || undefined,
    originalComponent: item.originalComponent || item.component || 'input',
    summaryEnabled: Boolean(item.summaryEnabled),
    isNumeric: Boolean(item.isNumeric),
    cellPopover:
      item.cellPopover && typeof item.cellPopover === 'object'
        ? normalizeListCellPopoverConfig(item.cellPopover)
        : undefined,
  };
}

function normalizeColumnsTree(
  columnsRaw: any[],
  selectedListFields: string[],
  catalogMap: Map<string, string>,
): ListColumnNode[] {
  if (Array.isArray(columnsRaw) && columnsRaw.length > 0) {
    const normalized = normalizeListColumns(
      columnsRaw.map((item) => {
        if (item?.type === 'group' || (item?.children && !item?.field)) {
          return item;
        }
        return normalizeColumnLeaf(item, catalogMap.get(String(item?.field || '')));
      }),
    );
    // 若有 selectedListFields，确保叶子与之对齐（补缺、不强制删分组结构中多余的）
    if (selectedListFields.length > 0) {
      const flat = flattenListColumns(normalized);
      const existing = new Set(flat.map((c) => c.field));
      const extras: ListColumnLeaf[] = [];
      for (const field of selectedListFields) {
        if (!existing.has(field)) {
          extras.push(
            createDataSourceListColumn({
              field,
              label: catalogMap.get(field) || field,
            }),
          );
        }
      }
      return extras.length > 0 ? [...normalized, ...extras] : normalized;
    }
    return normalized;
  }

  // 旧配置：扁平 columns + selectedListFields
  return selectedListFields.map((field) =>
    createDataSourceListColumn({
      field,
      label: catalogMap.get(field) || field,
    }),
  );
}

export function normalizeDataSourceViewConfig(
  config?: Partial<FormViewDataSourceConfig> | Record<string, any> | null,
): FormViewDataSourceConfig {
  const defaults = createDefaultDataSourceViewConfig();
  const raw = config && typeof config === 'object' ? config : {};
  const catalogRaw = Array.isArray(raw.fieldCatalog) ? raw.fieldCatalog : [];
  const fieldCatalog: FormViewDataSourceFieldCatalogItem[] = catalogRaw
    .map((item: any) => {
      const field = String(item?.field || '').trim();
      if (!field) return null;
      return { field, label: String(item?.label || field) };
    })
    .filter(Boolean) as FormViewDataSourceFieldCatalogItem[];

  const catalogMap = new Map(fieldCatalog.map((item) => [item.field, item.label]));

  const queryFieldsRaw = Array.isArray(raw.queryFields) ? raw.queryFields : [];
  let selectedQueryFields = (
    Array.isArray(raw.selectedQueryFields) ? raw.selectedQueryFields : []
  )
    .map((item: unknown) => String(item || '').trim())
    .filter(Boolean);

  if (selectedQueryFields.length === 0 && queryFieldsRaw.length > 0) {
    selectedQueryFields = queryFieldsRaw
      .map((item: any) => String(item?.field || '').trim())
      .filter(Boolean);
  }

  const queryFieldMap = new Map(
    queryFieldsRaw
      .filter((item: any) => item?.field)
      .map((item: any) => [String(item.field), item]),
  );

  const queryFields = selectedQueryFields.map((field) =>
    normalizeDataSourceQueryField(
      queryFieldMap.get(field) || { field },
      catalogMap.get(field),
    ),
  );

  const sidebarRaw = Array.isArray(raw.sidebarFilterFields)
    ? raw.sidebarFilterFields
    : [];
  const sidebarFilterFields = sidebarRaw
    .filter((item: any) => item?.field)
    .map((item: any) =>
      normalizeDataSourceQueryField(item, catalogMap.get(String(item.field))),
    );

  const columnsRaw = Array.isArray(raw.columns) ? raw.columns : [];
  let selectedListFields = (
    Array.isArray(raw.selectedListFields) ? raw.selectedListFields : []
  )
    .map((item: unknown) => String(item || '').trim())
    .filter(Boolean);

  if (selectedListFields.length === 0 && columnsRaw.length > 0) {
    selectedListFields = flattenListColumns(normalizeListColumns(columnsRaw))
      .map((c) => c.field)
      .filter(Boolean);
  }

  const columns = normalizeColumnsTree(
    columnsRaw,
    selectedListFields,
    catalogMap,
  );

  // 同步 selectedListFields 与扁平叶子
  selectedListFields = flattenListColumns(columns)
    .map((c) => c.field)
    .filter(Boolean);

  const mappingRaw =
    raw.filterParamMapping && typeof raw.filterParamMapping === 'object'
      ? raw.filterParamMapping
      : {};
  const filterParamMapping: Record<string, string> = {};
  for (const field of selectedQueryFields) {
    const mapped = String(
      mappingRaw[field] || queryFieldMap.get(field)?.paramName || field,
    ).trim();
    filterParamMapping[field] = mapped || field;
  }
  for (const item of sidebarFilterFields) {
    if (!item.field || filterParamMapping[item.field]) continue;
    const mapped = String(
      mappingRaw[item.field] || item.paramName || item.field,
    ).trim();
    filterParamMapping[item.field] = mapped || item.field;
  }

  const staticParams = (Array.isArray(raw.staticParams) ? raw.staticParams : [])
    .map((item: any) => ({
      name: String(item?.name || '').trim(),
      value: item?.value,
      label: item?.label ? String(item.label) : undefined,
      type: item?.type ? String(item.type) : undefined,
      required: item?.required === true,
      default: item?.default,
    }))
    .filter((item: FormViewDataSourceStaticParam) => item.name);

  const tableRaw = raw.table && typeof raw.table === 'object' ? raw.table : {};
  const tableDefaults = createDefaultDataSourceTableSettings();
  const dataQuery = normalizeDataQuerySettings(tableRaw);
  const size = tableRaw.size;
  const listType =
    raw.listType === 'card' || raw.listType === 'split' ? raw.listType : 'table';

  const splitRaw = raw.split && typeof raw.split === 'object' ? raw.split : {};
  const splitDefaults = createDefaultDataSourceSplitSettings();
  const cardRaw = raw.card && typeof raw.card === 'object' ? raw.card : {};
  const cardDefaults = createDefaultDataSourceCardSettings();
  const cardFieldsRaw =
    raw.cardFields && typeof raw.cardFields === 'object' ? raw.cardFields : {};
  const buttonsRaw =
    raw.buttons && typeof raw.buttons === 'object' ? raw.buttons : {};
  const buttonsDefaults = createDefaultDataSourceButtons();
  const treeRaw = raw.tree && typeof raw.tree === 'object' ? raw.tree : {};
  const treeDefaults = createDefaultDataSourceTreeSettings();
  const container = createDefaultContainerSettings();

  const normalizedCard = normalizeListCardBlocks({
    cardBlocks: raw.cardBlocks,
    cardTitleField: raw.cardTitleField,
    cardFields: {
      ...createDefaultDataSourceCardFields(),
      ...cardFieldsRaw,
      tags: Array.isArray(cardFieldsRaw.tags) ? cardFieldsRaw.tags : [],
    },
  });

  return {
    ...container,
    containerType: raw.containerType || container.containerType,
    dialog: { ...container.dialog, ...(raw.dialog || {}) },
    drawer: { ...container.drawer, ...(raw.drawer || {}) },
    page: { ...container.page, ...(raw.page || {}) },
    layout: { ...container.layout, ...(raw.layout || {}) },
    showConfirmButton:
      raw.showConfirmButton !== undefined
        ? Boolean(raw.showConfirmButton)
        : container.showConfirmButton,
    afterSaveAction: raw.afterSaveAction || container.afterSaveAction,
    dataSourceCode: String(raw.dataSourceCode || '').trim(),
    executeMethod: raw.executeMethod === 'post' ? 'post' : 'get',
    fieldCatalog,
    selectedQueryFields,
    selectedListFields,
    queryFields,
    sidebarFilterFields,
    columns,
    filterParamMapping,
    staticParams,
    listType,
    split: {
      ...splitDefaults,
      ...splitRaw,
      rightListType:
        splitRaw.rightListType === 'card' ? 'card' : 'table',
      submitMode: splitRaw.submitMode === 'manual' ? 'manual' : 'auto',
    },
    table: {
      ...tableDefaults,
      showPagination: tableRaw.showPagination !== false,
      useCursorPagination: Boolean(tableRaw.useCursorPagination),
      pageSize:
        Number(tableRaw.pageSize) > 0
          ? Number(tableRaw.pageSize)
          : tableDefaults.pageSize,
      showIndex: tableRaw.showIndex !== false,
      showSelection: tableRaw.showSelection !== false,
      stripe: tableRaw.stripe !== false,
      border: tableRaw.border !== false,
      size:
        size === 'small' || size === 'large' || size === 'default'
          ? size
          : tableDefaults.size,
      height: tableRaw.height != null ? String(tableRaw.height) : 'auto',
      ...dataQuery,
      defaultFilterMode:
        dataQuery.defaultFilterMode === 'sql' ? 'sql' : 'conditions',
      defaultFilterSql: String(dataQuery.defaultFilterSql || ''),
      showSummary: Boolean(tableRaw.showSummary),
      summaryType: tableRaw.summaryType || 'sum',
      summaryPrecision:
        Number(tableRaw.summaryPrecision) >= 0
          ? Number(tableRaw.summaryPrecision)
          : 2,
    },
    card: {
      ...cardDefaults,
      ...cardRaw,
      columns:
        Number(cardRaw.columns) > 0
          ? Number(cardRaw.columns)
          : cardDefaults.columns,
      gap: Number(cardRaw.gap) >= 0 ? Number(cardRaw.gap) : cardDefaults.gap,
      shadow:
        cardRaw.shadow === 'always' || cardRaw.shadow === 'never'
          ? cardRaw.shadow
          : 'hover',
      pageSize:
        Number(cardRaw.pageSize) > 0
          ? Number(cardRaw.pageSize)
          : cardDefaults.pageSize,
      showPagination: cardRaw.showPagination !== false,
    },
    cardFields: normalizedCard.cardFields,
    cardTitleField: normalizedCard.cardTitleField,
    cardBlocks: normalizedCard.cardBlocks,
    buttons: {
      ...buttonsDefaults,
      ...buttonsRaw,
    },
    buttonHooks: Array.isArray(raw.buttonHooks) ? raw.buttonHooks : [],
    customButtons: Array.isArray(raw.customButtons) ? raw.customButtons : [],
    tree: {
      ...treeDefaults,
      ...treeRaw,
      enabled: Boolean(treeRaw.enabled),
      parentField: String(treeRaw.parentField || treeDefaults.parentField),
    },
  };
}

/** 扁平列表叶子列 */
export function getDataSourceListLeafColumns(
  config: FormViewDataSourceConfig,
): ListColumnLeaf[] {
  return flattenListColumns(config.columns || []).filter(
    (c) => c.field && !isListColumnGroup(c as any),
  );
}
