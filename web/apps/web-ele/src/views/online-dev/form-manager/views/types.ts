import type { FormViewDataQuerySettings } from '../utils/list-data-query-settings';
import type {
  FormViewKanbanCardBlock,
  FormViewKanbanCardDisplay,
  FormViewKanbanCardFieldProps,
  FormViewKanbanCardFields,
} from '../utils/card-blocks';
import {
  createDefaultKanbanCardDisplay,
  createDefaultKanbanCardFields,
  createKanbanCardTemplateBlocks,
} from '../utils/card-blocks';
import {
  createDefaultDataQuerySettings,
  normalizeDataQuerySettings,
} from '../utils/list-data-query-settings';
import {
  ensureGanttLeftPanelDefaults,
  GANTT_LEFT_PANEL_BUILTIN,
} from '../utils/gantt-left-panel-columns';

export type { FormViewDataQuerySettings } from '../utils/list-data-query-settings';

/** 表单 View 类型 */
export type FormViewType =
  | 'calendar'
  | 'dataSource'
  | 'form'
  | 'gantt'
  | 'kanban'
  | 'list';

export interface FormViewPublishConfig {
  enabled?: boolean;
  menu_name?: string;
  menu_parent_id?: string;
  menu_icon?: string;
  menu_order?: number;
}

/** form 类型 View 访问模式 */
export type FormViewAccessMode = 'login' | 'public';

/** form 类型 View 提交策略 */
export type FormViewSubmitPolicy =
  | 'once_per_browser'
  | 'once_per_user'
  | 'unlimited';

/** form 类型 View 分享链接有效期模式 */
export type FormViewShareExpireMode = 'fixed' | 'never';

/** form 类型 View 配置 */
export interface FormViewFormConfig {
  submitPolicy: FormViewSubmitPolicy;
  /** 访问模式：login 需登录；public 可通过分享链接匿名填写 */
  accessMode: FormViewAccessMode;
  /** 公开分享 Token（accessMode=public 时生成） */
  shareToken?: string;
  /** 分享链接有效期：never 永久；fixed 指定截止时间 */
  shareExpireMode?: FormViewShareExpireMode;
  /** 分享链接截止时间（ISO 8601，shareExpireMode=fixed 时有效） */
  shareExpiresAt?: string;
  successTitle: string;
  successMessage: string;
  hideBackButton: boolean;
  afterSubmitAction: 'continueAdd' | 'success';
}

export interface FormViewKanbanColumn {
  key: string;
  label: string;
  color?: string;
}

export type {
  CardBlockType,
  CardTemplateMeta,
  FormViewCardBlock,
  FormViewCardFieldProps,
  FormViewKanbanCardBlock,
  FormViewKanbanCardDisplay,
  FormViewKanbanCardFieldProps,
  FormViewKanbanCardFields,
  KanbanCardBlockType,
  KanbanCardTemplateMeta,
  ListFixedCardFields,
  NormalizedListCardConfig,
} from '../utils/card-blocks';

export {
  buildLegacyFixedCardFields,
  buildLegacyKanbanCardFields,
  CARD_BLOCK_FIELD_LIMITS,
  CARD_BLOCK_TEMPLATES,
  collectCardBlockFields,
  createCardBlock,
  createCardTemplateBlocks,
  createDefaultKanbanCardDisplay,
  createDefaultKanbanCardFields,
  createDefaultListFixedCardFields,
  createKanbanCardBlock,
  createKanbanCardTemplateBlocks,
  KANBAN_CARD_BLOCK_FIELD_LIMITS,
  KANBAN_CARD_TEMPLATES,
  migrateFixedCardFieldsToBlocks,
  normalizeCardBlocks,
  normalizeKanbanCardBlocks,
  normalizeKanbanCardDisplay,
  normalizeKanbanCardFields,
  normalizeListCardBlocks,
} from '../utils/card-blocks';

/** 与列表视图 queryFields 结构一致 */
export interface FormViewKanbanSearchField {
  field: string;
  label: string;
  type?: string;
  /** @deprecated 兼容旧配置，读取时合并到 type */
  queryType?: string;
  component?: string;
  originalComponent?: string;
  options?: Array<{ label: string; value: any }>;
  width?: number;
  hidden?: boolean;
  showTime?: boolean;
  multiple?: boolean;
  caseSensitive?: boolean;
  formCode?: string;
  valueField?: string;
  labelField?: string;
  dataSourceType?: string;
  dictCode?: string;
  dataSourceCode?: string;
  columns?: any[];
  searchFields?: any[];
  props?: Record<string, any>;
  dbType?: string;
}

export type FormContainerType = 'dialog' | 'drawer' | 'layout' | 'page';

export interface FormContainerDialogConfig {
  width: string;
  fullscreen: boolean;
  draggable: boolean;
  closeOnClickModal: boolean;
  closeOnPressEscape: boolean;
}

export interface FormContainerDrawerConfig {
  size: string;
  direction: 'btt' | 'ltr' | 'rtl' | 'ttb';
  withHeader: boolean;
  closeOnClickModal: boolean;
  closeOnPressEscape: boolean;
}

export interface FormContainerPageConfig {
  showBackButton: boolean;
  openInNewTab: boolean;
}

export interface FormContainerLayoutConfig {
  showBackButton: boolean;
  renderMode: 'condition' | 'route';
}

export interface FormContainerSettings {
  containerType: FormContainerType;
  dialog: FormContainerDialogConfig;
  drawer: FormContainerDrawerConfig;
  page: FormContainerPageConfig;
  layout: FormContainerLayoutConfig;
  showConfirmButton: boolean;
  afterSaveAction: 'close' | 'continueAdd' | 'editMode';
}

/** kanban 类型 View 配置 */
export interface FormViewKanbanConfig extends FormContainerSettings {
  /** 默认排序与默认过滤（与列表 table 子配置结构一致） */
  dataQuery: FormViewDataQuerySettings;
  groupField: string;
  titleField: string;
  /** @deprecated 请使用 cardFields.descriptionField */
  descriptionField?: string;
  /** @deprecated 旧固定区域配置；作为 cardBlocks 的镜像保留，兼容旧数据 */
  cardFields: FormViewKanbanCardFields;
  /** 卡片区块布局（权威来源） */
  cardBlocks: FormViewKanbanCardBlock[];
  cardDisplay: FormViewKanbanCardDisplay;
  columns: FormViewKanbanColumn[];
  searchFields: FormViewKanbanSearchField[];
  showCount: boolean;
  pageSize: number;
}

/** 甘特视图时间粒度（对齐 frappe-gantt view_mode） */
export type GanttZoomMode = 'Day' | 'Week' | 'Month' | 'Year';

/** 与看板 searchFields 结构一致 */
export type FormViewGanttSearchField = FormViewKanbanSearchField;

/** gantt 进度区间配色 */
export interface FormViewGanttProgressLevel {
  id: string;
  label: string;
  min: number;
  max: number;
  color?: string;
}

/** gantt 状态选项配色 */
export interface FormViewGanttStatusOption {
  value: string;
  label: string;
  color?: string;
}

/** gantt 类型 View 配置 */
export interface FormViewGanttConfig extends FormContainerSettings {
  /** 默认排序与默认过滤（与列表 table 子配置结构一致） */
  dataQuery: FormViewDataQuerySettings;
  /** 任务名称字段 */
  titleField: string;
  /** 开始日期字段 */
  startField: string;
  /** 结束日期字段；可与 start 相同表示里程碑 */
  endField: string;
  /** 进度字段（0-100） */
  progressField?: string;
  /** 是否按进度区间着色进度条 */
  progressColorByLevel?: boolean;
  /** 进度区间配色（默认四档：未开始/进行中/接近完成/已完成） */
  progressLevels?: FormViewGanttProgressLevel[];
  /** 里程碑开关字段 */
  milestoneField?: string;
  /** 状态字段（映射 bar custom_class） */
  statusField?: string;
  /** 状态字段各选项颜色 */
  statusOptions?: FormViewGanttStatusOption[];
  /** V2：父任务字段 */
  parentField?: string;
  /** V2：前置任务字段 */
  predecessorField?: string;
  defaultViewMode: GanttZoomMode;
  pageSize: number;
  searchFields: FormViewGanttSearchField[];
  enableDragMove: boolean;
  enableDragProgress: boolean;
  showTodayMarker: boolean;
  showLeftPanel: boolean;
  leftPanelFields?: string[];
  /** 左侧附加字段完整排序（含未启用字段） */
  leftPanelFieldOrder?: string[];
  /** 左侧附加字段展示属性（与看板 fieldProps 结构一致） */
  leftPanelFieldProps?: Record<string, FormViewKanbanCardFieldProps>;
  barHeight: number;
  barCornerRadius: number;
}

/** list 视图顶部 Tab 切换配置（存于该 list view.config / list_config） */
export interface FormViewTabsConfig {
  enabled: boolean;
  /** 要展示的视图 id，顺序即 Tab 顺序；可含自身 */
  viewIds: string[];
  /**
   * 切换 Tab 时是否缓存已打开视图（不重新挂载/拉数）。
   * 默认 true；关闭后每次切换都会刷新。
   */
  keepAlive?: boolean;
}

export function createDefaultViewTabsConfig(): FormViewTabsConfig {
  return {
    enabled: false,
    viewIds: [],
    keepAlive: true,
  };
}

export function normalizeViewTabsConfig(
  raw?: Partial<FormViewTabsConfig> | Record<string, any> | null,
): FormViewTabsConfig {
  const defaults = createDefaultViewTabsConfig();
  if (!raw || typeof raw !== 'object') {
    return defaults;
  }
  const viewIds = Array.isArray(raw.viewIds)
    ? raw.viewIds
        .filter((id: unknown) => typeof id === 'string' && id.trim())
        .map((id: string) => id.trim())
    : [];
  const uniqueIds: string[] = [];
  const seen = new Set<string>();
  for (const id of viewIds) {
    if (seen.has(id)) continue;
    seen.add(id);
    uniqueIds.push(id);
  }
  return {
    enabled: raw.enabled === true,
    viewIds: uniqueIds,
    // 未配置时默认缓存；仅显式 false 时每次切换刷新
    keepAlive: raw.keepAlive !== false,
  };
}

export interface FormViewItem {
  id: string;
  name: string;
  type: FormViewType;
  sort: number;
  config: Record<string, any>;
  publish?: FormViewPublishConfig;
}

export interface FormViewsConfig {
  defaultViewId?: string;
  views: FormViewItem[];
  publish_config?: Record<string, any>;
}

export interface ViewMenuPublishInput {
  view_id: string;
  enabled: boolean;
  menu_name: string;
  menu_parent_id?: string;
  menu_icon?: string;
  menu_order?: number;
}

export function createDefaultFormViewConfig(): FormViewFormConfig {
  return {
    submitPolicy: 'unlimited',
    accessMode: 'login',
    shareToken: '',
    shareExpireMode: 'never',
    shareExpiresAt: '',
    successTitle: '',
    successMessage: '',
    hideBackButton: true,
    afterSubmitAction: 'success',
  };
}

/** 生成默认分享截止时间（相对当前时间 days 天后） */
export function createDefaultShareExpiresAt(days = 7): string {
  const date = new Date();
  date.setDate(date.getDate() + days);
  return date.toISOString();
}

/** 判断分享链接是否已过期 */
export function isShareLinkExpired(
  config?: Pick<FormViewFormConfig, 'shareExpireMode' | 'shareExpiresAt'> | null,
): boolean {
  if (!config || config.shareExpireMode !== 'fixed') {
    return false;
  }
  const expiresAt = config.shareExpiresAt?.trim();
  if (!expiresAt) {
    return false;
  }
  const ts = Date.parse(expiresAt);
  if (!Number.isFinite(ts)) {
    return true;
  }
  return Date.now() >= ts;
}

/** 格式化分享截止时间（本地化展示） */
export function formatShareExpiresAt(iso?: string): string {
  if (!iso?.trim()) return '';
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return date.toLocaleString();
}

/** 生成公开分享 Token */
export function createFormShareToken(): string {
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
    return crypto.randomUUID().replace(/-/g, '');
  }
  return `${Date.now().toString(36)}${Math.random().toString(36).slice(2, 18)}`;
}

/** 规范化 form 视图配置（兼容旧数据） */
export function normalizeFormViewConfig(
  config?: Partial<FormViewFormConfig> | Record<string, any> | null,
): FormViewFormConfig {
  const defaults = createDefaultFormViewConfig();
  const raw = config && typeof config === 'object' ? config : {};
  const submitPolicy = raw.submitPolicy;
  const accessMode = raw.accessMode === 'public' ? 'public' : 'login';
  let shareToken =
    typeof raw.shareToken === 'string' ? raw.shareToken : defaults.shareToken;
  if (accessMode === 'public' && !shareToken.trim()) {
    shareToken = createFormShareToken();
  }
  const shareExpireMode =
    raw.shareExpireMode === 'fixed' ? 'fixed' : 'never';
  let shareExpiresAt =
    typeof raw.shareExpiresAt === 'string' ? raw.shareExpiresAt : '';
  if (shareExpireMode === 'fixed' && !shareExpiresAt.trim()) {
    shareExpiresAt = createDefaultShareExpiresAt(7);
  }
  return {
    ...defaults,
    ...raw,
    submitPolicy:
      submitPolicy === 'once_per_user' ||
      submitPolicy === 'once_per_browser' ||
      submitPolicy === 'unlimited'
        ? submitPolicy
        : defaults.submitPolicy,
    accessMode,
    shareToken,
    shareExpireMode,
    shareExpiresAt:
      shareExpireMode === 'fixed' ? shareExpiresAt : defaults.shareExpiresAt,
  };
}

/** 公开分享链接路径 */
export function formPublicSharePath(shareToken: string): string {
  return `/form-share/${shareToken}`;
}

export function createDefaultFormContainerSettings(): FormContainerSettings {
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

export function createDefaultKanbanViewConfig(): FormViewKanbanConfig {
  return {
    ...createDefaultFormContainerSettings(),
    dataQuery: createDefaultDataQuerySettings(),
    groupField: '',
    titleField: '',
    descriptionField: '',
    cardFields: createDefaultKanbanCardFields(),
    cardBlocks: createKanbanCardTemplateBlocks('classic'),
    cardDisplay: createDefaultKanbanCardDisplay(),
    columns: [],
    searchFields: [],
    showCount: true,
    pageSize: 200,
  };
}

const GANTT_ZOOM_MODES: GanttZoomMode[] = ['Day', 'Week', 'Month', 'Year'];

export function createDefaultGanttViewConfig(): FormViewGanttConfig {
  const container = createDefaultFormContainerSettings();
  return {
    ...container,
    layout: {
      ...container.layout,
      renderMode: 'route',
    },
    dataQuery: createDefaultDataQuerySettings(),
    titleField: '',
    startField: '',
    endField: '',
    progressField: '',
    progressColorByLevel: true,
    progressLevels: [],
    milestoneField: '',
    statusField: '',
    statusOptions: [],
    parentField: '',
    predecessorField: '',
    defaultViewMode: 'Day',
    pageSize: 500,
    searchFields: [],
    enableDragMove: true,
    enableDragProgress: true,
    showTodayMarker: true,
    showLeftPanel: true,
    leftPanelFields: [
      GANTT_LEFT_PANEL_BUILTIN.TASK,
      GANTT_LEFT_PANEL_BUILTIN.START,
      GANTT_LEFT_PANEL_BUILTIN.END,
    ],
    leftPanelFieldOrder: [
      GANTT_LEFT_PANEL_BUILTIN.TASK,
      GANTT_LEFT_PANEL_BUILTIN.START,
      GANTT_LEFT_PANEL_BUILTIN.END,
    ],
    leftPanelFieldProps: {},
    barHeight: 28,
    barCornerRadius: 4,
  };
}

/** 日历视图粒度 */
export type CalendarViewMode = 'day' | 'month' | 'week';

/** 事件着色来源 */
export type CalendarColorSource = 'fixed' | 'statusField';

export interface FormViewCalendarStatusOption {
  value: string;
  label: string;
  color?: string;
}

/** calendar 类型 View 配置 */
export interface FormViewCalendarConfig extends FormContainerSettings {
  dataQuery: FormViewDataQuerySettings;
  titleField: string;
  startField: string;
  endField?: string;
  allDayField?: string;
  statusField?: string;
  statusOptions?: FormViewCalendarStatusOption[];
  descriptionField?: string;
  defaultViewMode: CalendarViewMode;
  firstDayOfWeek: 0 | 1;
  showTodayMarker: boolean;
  /** Schedule-X 拖拽改期需 Premium 插件；MVP 默认关闭 */
  enableDragReschedule: boolean;
  enableSlotCreate: boolean;
  slotCreateIncludesTime: boolean;
  colorSource: CalendarColorSource;
  fixedColor?: string;
  showEventTime: boolean;
  pageSize: number;
  searchFields: FormViewKanbanSearchField[];
  defaultEventColor?: string;
}

export function createDefaultCalendarViewConfig(): FormViewCalendarConfig {
  return {
    ...createDefaultFormContainerSettings(),
    dataQuery: createDefaultDataQuerySettings(),
    titleField: '',
    startField: '',
    endField: '',
    allDayField: '',
    statusField: '',
    statusOptions: [],
    descriptionField: '',
    defaultViewMode: 'month',
    firstDayOfWeek: 1,
    showTodayMarker: true,
    enableDragReschedule: false,
    enableSlotCreate: true,
    slotCreateIncludesTime: true,
    colorSource: 'statusField',
    fixedColor: '',
    showEventTime: true,
    pageSize: 500,
    searchFields: [],
    defaultEventColor: 'var(--el-color-primary)',
  };
}

const CALENDAR_VIEW_MODES: CalendarViewMode[] = ['month', 'week', 'day'];

export function normalizeCalendarViewConfig(
  config?: Partial<FormViewCalendarConfig> | Record<string, any> | null,
): FormViewCalendarConfig {
  const defaults = createDefaultCalendarViewConfig();
  const raw = config && typeof config === 'object' ? config : {};
  const viewMode = CALENDAR_VIEW_MODES.includes(raw.defaultViewMode as CalendarViewMode)
    ? (raw.defaultViewMode as CalendarViewMode)
    : defaults.defaultViewMode;

  return {
    ...defaults,
    ...raw,
    dialog: { ...defaults.dialog, ...(raw.dialog || {}) },
    drawer: { ...defaults.drawer, ...(raw.drawer || {}) },
    page: { ...defaults.page, ...(raw.page || {}) },
    layout: {
      ...defaults.layout,
      ...(raw.layout || {}),
      renderMode: 'route' as const,
    },
    dataQuery: normalizeDataQuerySettings(raw.dataQuery),
    titleField: typeof raw.titleField === 'string' ? raw.titleField : '',
    startField: typeof raw.startField === 'string' ? raw.startField : '',
    endField: typeof raw.endField === 'string' ? raw.endField : '',
    allDayField: typeof raw.allDayField === 'string' ? raw.allDayField : '',
    statusField: typeof raw.statusField === 'string' ? raw.statusField : '',
    statusOptions: Array.isArray(raw.statusOptions)
      ? raw.statusOptions
          .filter((item: unknown) => item && typeof item === 'object')
          .map((item: any) => ({
            value: String(item.value ?? ''),
            label: String(item.label ?? item.value ?? ''),
            color: typeof item.color === 'string' ? item.color : '',
          }))
      : [],
    descriptionField:
      typeof raw.descriptionField === 'string' ? raw.descriptionField : '',
    defaultViewMode: viewMode,
    firstDayOfWeek: raw.firstDayOfWeek === 0 ? 0 : 1,
    showTodayMarker: raw.showTodayMarker !== false,
    enableDragReschedule: raw.enableDragReschedule === true,
    enableSlotCreate: raw.enableSlotCreate !== false,
    slotCreateIncludesTime: raw.slotCreateIncludesTime !== false,
    colorSource: raw.colorSource === 'fixed' ? 'fixed' : 'statusField',
    fixedColor: typeof raw.fixedColor === 'string' ? raw.fixedColor : '',
    showEventTime: raw.showEventTime !== false,
    pageSize: Number(raw.pageSize) > 0 ? Number(raw.pageSize) : defaults.pageSize,
    searchFields: Array.isArray(raw.searchFields) ? raw.searchFields : [],
    defaultEventColor:
      typeof raw.defaultEventColor === 'string'
        ? raw.defaultEventColor
        : defaults.defaultEventColor,
  };
}

export function normalizeGanttViewConfig(
  config?: Partial<FormViewGanttConfig> | Record<string, any> | null,
): FormViewGanttConfig {
  const defaults = createDefaultGanttViewConfig();
  const raw = config && typeof config === 'object' ? config : {};
  const viewMode = GANTT_ZOOM_MODES.includes(raw.defaultViewMode as GanttZoomMode)
    ? (raw.defaultViewMode as GanttZoomMode)
    : defaults.defaultViewMode;

  return ensureGanttLeftPanelDefaults({
    ...defaults,
    ...raw,
    dialog: { ...defaults.dialog, ...(raw.dialog || {}) },
    drawer: { ...defaults.drawer, ...(raw.drawer || {}) },
    page: { ...defaults.page, ...(raw.page || {}) },
    layout: {
      ...defaults.layout,
      ...(raw.layout || {}),
      renderMode: 'route' as const,
    },
    dataQuery: normalizeDataQuerySettings(raw.dataQuery),
    titleField: typeof raw.titleField === 'string' ? raw.titleField : '',
    startField: typeof raw.startField === 'string' ? raw.startField : '',
    endField: typeof raw.endField === 'string' ? raw.endField : '',
    progressField:
      typeof raw.progressField === 'string' ? raw.progressField : '',
    progressColorByLevel: raw.progressColorByLevel !== false,
    progressLevels: Array.isArray(raw.progressLevels)
      ? raw.progressLevels
          .filter((item: unknown) => item && typeof item === 'object')
          .map((item: any) => ({
            id: String(item.id || `${item.min}-${item.max}`),
            label: String(item.label ?? ''),
            min: Number.isFinite(Number(item.min)) ? Number(item.min) : 0,
            max: Number.isFinite(Number(item.max)) ? Number(item.max) : 100,
            color: typeof item.color === 'string' ? item.color : '',
          }))
      : [],
    milestoneField:
      typeof raw.milestoneField === 'string' ? raw.milestoneField : '',
    statusField: typeof raw.statusField === 'string' ? raw.statusField : '',
    statusOptions: Array.isArray(raw.statusOptions)
      ? raw.statusOptions
          .filter((item: unknown) => item && typeof item === 'object')
          .map((item: any) => ({
            value: String(item.value ?? ''),
            label: String(item.label ?? item.value ?? ''),
            color: typeof item.color === 'string' ? item.color : '',
          }))
      : [],
    parentField: typeof raw.parentField === 'string' ? raw.parentField : '',
    predecessorField:
      typeof raw.predecessorField === 'string' ? raw.predecessorField : '',
    defaultViewMode: viewMode,
    pageSize: Number(raw.pageSize) > 0 ? Number(raw.pageSize) : defaults.pageSize,
    searchFields: Array.isArray(raw.searchFields) ? raw.searchFields : [],
    enableDragMove: raw.enableDragMove !== false,
    enableDragProgress: raw.enableDragProgress !== false,
    showTodayMarker: raw.showTodayMarker !== false,
    showLeftPanel: raw.showLeftPanel !== false,
    leftPanelFields: Array.isArray(raw.leftPanelFields)
      ? raw.leftPanelFields.filter((item: unknown) => typeof item === 'string')
      : [],
    leftPanelFieldOrder: Array.isArray(raw.leftPanelFieldOrder)
      ? raw.leftPanelFieldOrder.filter((item: unknown) => typeof item === 'string')
      : [],
    leftPanelFieldProps:
      raw.leftPanelFieldProps && typeof raw.leftPanelFieldProps === 'object'
        ? raw.leftPanelFieldProps
        : {},
    barHeight:
      Number(raw.barHeight) > 0 ? Number(raw.barHeight) : defaults.barHeight,
    barCornerRadius:
      Number(raw.barCornerRadius) >= 0
        ? Number(raw.barCornerRadius)
        : defaults.barCornerRadius,
  });
}

// ==================== 数据源视图（实现见 utils/data-source-view-config.ts） ====================

export type {
  FormViewDataSourceButtons,
  FormViewDataSourceCardFields,
  FormViewDataSourceCardSettings,
  FormViewDataSourceConfig,
  FormViewDataSourceFieldCatalogItem,
  FormViewDataSourceQueryField,
  FormViewDataSourceSplitSettings,
  FormViewDataSourceStaticParam,
  FormViewDataSourceTableSettings,
  FormViewDataSourceTreeSettings,
} from '../utils/data-source-view-config';

export {
  createDataSourceListColumn,
  createDataSourceQueryField,
  createDefaultDataSourceButtons,
  createDefaultDataSourceCardFields,
  createDefaultDataSourceCardSettings,
  createDefaultDataSourceSplitSettings,
  createDefaultDataSourceTableSettings,
  createDefaultDataSourceTreeSettings,
  createDefaultDataSourceViewConfig,
  getDataSourceListLeafColumns,
  normalizeDataSourceQueryField,
  normalizeDataSourceViewConfig,
} from '../utils/data-source-view-config';

/** @deprecated 旧扁平列类型，请使用 ListColumnNode */
export interface FormViewDataSourceColumn {
  field: string;
  label: string;
  width?: number;
  align?: 'center' | 'left' | 'right';
  formatter?: string;
  fixed?: boolean | 'left' | 'right';
}

