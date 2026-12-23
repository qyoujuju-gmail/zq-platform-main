<script lang="ts" setup>

import { ZqTabs, type ZqTabItem } from '@zq/ui';
import { ZqDialog } from '#/components/zq-dialog';
import type {
  FieldPermissions,
  FormPermissions,
} from '#/api/online-dev/form-data-api';
import {
  normalizeListButtonHooks,
} from '#/views/online-dev/form-manager/types/list-button-hook';
import { normalizeCustomButtons } from '#/views/online-dev/form-manager/utils/normalizeCustomButtons';
import { resolveTagElProps, listColumnToKanbanFieldProps } from '#/views/online-dev/form-manager/utils/list-column-field-props';
import { normalizeListCardBlocks } from '#/views/online-dev/form-manager/utils/card-blocks';
import type { FormViewCardFieldProps } from '#/views/online-dev/form-manager/utils/card-blocks';
import SharedCardBlocksRenderer from './card-blocks/SharedCardBlocksRenderer.vue';
import type { FormMeta } from '#/api/online-dev/form-manager';
import type { WorkflowListItem } from '#/api/online-dev/workflow';

import { computed, h, onActivated, onDeactivated, onUnmounted, provide, reactive, ref, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';

defineOptions({ name: 'FormDataList' });

import { Page } from '@vben/common-ui';
import {
  ArrowLeft,
  Copy,
  Download,
  Edit,
  Eye,
  IconifyIcon,
  Link,
  MoreVertical,
  Plus,
  Save,
  Trash2,
  Upload,
  Workflow,
} from '@vben/icons';
import { $t } from '@vben/locales';
import { useUserStore } from '@vben/stores';

import dayjs from 'dayjs';
import {
  ElAvatar,
  ElBadge,
  ElButton,
  ElCard,
  ElCheckbox,
  ElDatePicker,
  ElDropdown,
  ElDropdownItem,
  ElDropdownMenu,
  ElEmpty,
  ElForm,
  ElImage,
  ElImageViewer,
  ElInput,
  ElMessage,
  ElMessageBox,
  ElOption,
  ElPagination,
  ElRadio,
  ElSelect,
  ElTag,
  ElTooltip,
} from 'element-plus';

import {
  batchDeleteFormDataApi,
  createFormDataApi,
  deleteFormDataApi,
  downloadBlob,
  getFieldPermissionsApi,
  getFieldValuesApi,
  getFormDataDetailApi,
  getFormDataListApi,
  getFormDataListCursorApi,
  getFormPermissionsApi,
  getImportTemplateApi,
  getTreeChildrenApi,
  updateFormDataApi,
} from '#/api/online-dev/form-data-api';
import { executeDataSourceGetApi } from '#/api/core/data-source';
import { getFormByCodeApi } from '#/api/online-dev/form-manager';
import { getWorkflowsByFormApi } from '#/api/online-dev/workflow';
import { requestClient } from '#/api/request';
import PreviewItem from '#/components/form-design/components/PreviewItem.vue';
import FormApprovalDetailDrawer from './FormApprovalDetailDrawer.vue';
import {
  getRowPk,
  getRowPkString,
  getRowUiKey,
  resolveFormPkField,
  resolveSubTablePkField,
} from '#/views/online-dev/form-render/utils/form-pk';
import {
  buildFormCrudNavigationTarget,
  mergeListViewConfig,
  resolveFormListContainerConfig,
  usesModalFormContainer,
} from '#/views/online-dev/form-render/utils/form-list-container-navigation';
import { ensureSubmitCodeGenerators } from '#/components/form-design/utils/ensureSubmitCodeGenerators';
import { formatFormDataRecordLabel } from '#/components/form-design/utils/displayLabelFields';
import { executeCustomButtonAction } from '#/utils/custom-button-action';
import { openPrintRuntime } from '#/composables/usePrintRuntime';
import { injectFormRecordIdForTemplates } from '#/utils/print-form-dataset';
import { resolvePrintPresetParams } from '#/utils/print-param-schema';
import { copyTextToClipboard } from '#/utils/copy-to-clipboard';
import { resolveFormContainerStyle } from '#/utils/form-container-style';
import { isUserCancelError, runListButtonAction, executeListButtonHooks } from '#/utils/list-button-hooks';
import UserAvatar from '#/components/user-avatar/index.vue';
import { DeptSelector } from '#/components/zq-form/dept-selector';
import { FormSelector } from '#/components/zq-form/form-selector';
import { PostSelector } from '#/components/zq-form/post-selector';
import { TableSelector } from '#/components/zq-form/table-selector';
import { UserSelector } from '#/components/zq-form/user-selector';
import { parseListLikeRawValue, parseListLikeValue } from '#/components/zq-form/shared/parseListLikeValue';
import { IMAGE_PREVIEW_Z_INDEX } from '#/components/zq-form/shared/imagePreviewZIndex';
import { useZqTable } from '#/components/zq-table';
import {
  filterListColumnTree,
  findListColumnLeaf,
  flattenListColumns,
} from '#/utils/list-column-tree';
import { isListColumnGroup } from '#/views/online-dev/form-manager/types/list-column';
import { getFileUrl, type FormFileContext } from '#/composables/useFileUrl';

import CardFileImage from './CardFileImage.vue';
import { useFormData } from '#/views/online-dev/form-manager/composables/useFormData';

import ExportConfigDialog from './ExportConfigDialog.vue';
import ExportProgressDialog from './ExportProgressDialog.vue';
import ImportDialog from './ImportDialog.vue';
import FileListCell from './FileListCell.vue';
import ListCellDataSourcePopover from './ListCellDataSourcePopover.vue';
import FormDataDialog from './FormDataDialog.vue';
import FormDataListCardShell from './FormDataListCardShell.vue';
import FormDataListTableShell from './FormDataListTableShell.vue';
import {
  enrichFilterFieldFromFormConfig,
  isQuerySelectFilterable,
  extractFieldDataSourceMap,
  getListFilterFieldConfig,
  resolveFilterFieldSourceMeta,
} from '../utils/list-filter-fields';
import { buildDefaultFiltersQueryParam, getDefaultFilterContext } from '../utils/default-filter-helpers';
import GenerateDocumentDialog from './GenerateDocumentDialog.vue';
import PageViewDialog from './PageViewDialog.vue';
import SubTableFormContainer from './SubTableFormContainer.vue';
import type { FormViewFormConfig, FormViewItem } from '#/views/online-dev/form-manager/views/types';
import {
  findViewById,
  normalizeViewsConfig,
  resolvePrimaryListView,
  resolveRuntimeViewTabs,
  resolveViewTabItems,
} from '#/views/online-dev/form-manager/views/views-config';
import { normalizeViewTabsConfig } from '#/views/online-dev/form-manager/views/types';
import FormDataCalendar from './FormDataCalendar.vue';
import FormDataDataSourceList from './FormDataDataSourceList.vue';
import FormDataGantt from './FormDataGantt.vue';
import FormDataKanban from './FormDataKanban.vue';
import FormPage from '../form-page.vue';
import {
  subscribeAssistantClientActions,
  setPendingFormFill,
  emitAssistantClientAction,
  type ApplyListFiltersAction,
  type OpenFormAddAction,
} from '#/components/global-ai-assistant/composables/assistantClientActions';
import { useFormRuntimeContext } from '#/components/global-ai-assistant/composables/useFormRuntimeContext';

const props = withDefaults(
  defineProps<{
    // 新增时的默认数据（用于子表单自动填充外键）
    defaultFormData?: Record<string, any>;
    formCode: string;
    //
    heightOffset?: number;
    // 初始过滤条件（用于子表单过滤）
    initialFilters?: Record<string, any>;
    /** 表单数据源条件/SQL 过滤（用于选择器弹窗等） */
    sourceFilterParams?: Record<string, any>;
    /** 过滤依赖字段未就绪时不加载列表 */
    sourceFiltersBlocked?: boolean;
    // 自定义操作处理（用于 page 模式跳转）
    onAdd?: () => void;
    onEdit?: (row: any) => void;
    onView?: (row: any) => void;
    // 选择模式下已选中的值（用于高亮显示）
    selectedValues?: Set<string>;
    // 选择模式：用于表单选择器组件
    selectionMode?: boolean;
    // 选择模式下是否多选
    selectionMultiple?: boolean;
    // 选择模式下的值字段
    selectionValueField?: string;
    // 选择模式下：可勾选判定字段名（白名单语义，空=全部可选）
    selectableField?: string;
    // 选择模式下：可勾选的字段值白名单
    selectableValues?: string[];
    // 选择模式下：判定字段为空时是否可选（默认 true）
    emptySelectable?: boolean;
    // 外边距
    showMargin?: boolean;
    // 是否显示工具栏
    showToolbar?: boolean;
    // 是否使用导出配置对话框
    useExportConfig?: boolean;
    /** 指定 list View 配置（多 View 路由） */
    viewConfig?: Record<string, any> | null;
    /** 当前 list View id（多 View 路由） */
    viewId?: string;
    /** 由 form-view-host 托管 Tab 时隐藏自身 Tab，避免重复 */
    hideViewTabs?: boolean;
    /** 当前是否为助手活跃表面（v-show 隐藏的 keepAlive Tab 应为 false） */
    assistantActive?: boolean;
  }>(),
  {
    showToolbar: true,
    useExportConfig: false,
    showMargin: true,
    selectionMode: false,
    selectionMultiple: false,
    emptySelectable: true,
    hideViewTabs: false,
    assistantActive: true,
  } as const,
);

const emit = defineEmits<{
  (e: 'loaded', formMeta: FormMeta): void;
  (e: 'row-select', row: any): void;
  (e: 'select-all', rows: any[]): void;
}>();

const userStore = useUserStore();

function getTableDefaultFilterParams() {
  return buildDefaultFiltersQueryParam(
    listConfig.value.table,
    getDefaultFilterContext(userStore),
  );
}

// 表单元数据
const formMeta = ref<FormMeta | null>(null);
const loading = ref(false);

/** 主表主键字段名（默认 id） */
const pkField = computed(() => resolveFormPkField(formMeta.value));

/** 选择模式取值字段：显式配置优先，否则用表单主键 */
const effectiveSelectionValueField = computed(
  () => props.selectionValueField || pkField.value,
);

const sourceListConfig = computed(() =>
  mergeListViewConfig(formMeta.value?.list_config, props.viewConfig),
);

// 查询字段动态选项（字典 / 表单数据源）：key 为 field name
const queryFieldDynamicOptions = ref<Record<string, any[]>>({});

// 列表配置
const listConfig = computed(() => {
  const config = sourceListConfig.value || {};
  const normalizedCard = normalizeListCardBlocks(config);
  return {
    listType: config.listType || 'table',
    split: {
      rightListType: config.split?.rightListType || 'table',
      width: config.split?.width ?? 280,
      minWidth: config.split?.minWidth ?? 220,
      maxWidth: config.split?.maxWidth ?? 400,
      collapsible: config.split?.collapsible ?? true,
      defaultCollapsed: config.split?.defaultCollapsed ?? false,
      submitMode: config.split?.submitMode ?? 'auto',
      showReset: config.split?.showReset ?? true,
      showRightSearch: config.split?.showRightSearch ?? false,
      title: config.split?.title || '',
    },
    sidebarFilterFields: config.sidebarFilterFields || [],
    containerType: config.containerType || 'drawer',
    card: {
      columns: config.card?.columns ?? 4,
      gap: config.card?.gap ?? 16,
      shadow: config.card?.shadow || 'hover',
      pageSize: config.card?.pageSize ?? 12,
      showPagination: config.card?.showPagination ?? true,
      useCursorPagination: config.card?.useCursorPagination ?? false,
    },
    cardBlocks: normalizedCard.cardBlocks,
    cardTitleField: normalizedCard.cardTitleField,
    cardFields: normalizedCard.cardFields,
    table: {
      showPagination: config.table?.showPagination ?? true,
      useCursorPagination: config.table?.useCursorPagination ?? false,
      pageSize: config.table?.pageSize || 20,
      showIndex: config.table?.showIndex ?? true,
      showSelection: config.table?.showSelection ?? true,
      stripe: config.table?.stripe ?? true,
      border: config.table?.border ?? true,
      size: config.table?.size || 'default',
      height: config.table?.height || 'auto',
      defaultSort: Array.isArray(config.table?.defaultSort)
        ? config.table.defaultSort
        : (config.table?.defaultSort?.field
          ? [
              {
                field: config.table.defaultSort.field,
                order: config.table.defaultSort.order || 'desc',
              },
            ]
          : []),
      defaultFilters: Array.isArray(config.table?.defaultFilters)
        ? config.table.defaultFilters
        : [],
      defaultFilterMode:
        config.table?.defaultFilterMode === 'sql' ? 'sql' : 'conditions',
      defaultFilterSql: config.table?.defaultFilterSql || '',
      defaultFilterLogic:
        config.table?.defaultFilterLogic === 'or' ? 'or' : 'and',
      showSummary: config.table?.showSummary ?? false,
      summaryType: config.table?.summaryType || 'sum',
      summaryPrecision: config.table?.summaryPrecision ?? 2,
    },
    dialog: {
      width: config.dialog?.width || '800px',
      fullscreen: config.dialog?.fullscreen ?? false,
      draggable: config.dialog?.draggable ?? true,
      closeOnClickModal: config.dialog?.closeOnClickModal ?? true,
      closeOnPressEscape: config.dialog?.closeOnPressEscape ?? true,
    },
    drawer: {
      size: config.drawer?.size || '800px',
      direction: config.drawer?.direction || 'rtl',
      withHeader: config.drawer?.withHeader ?? true,
      closeOnClickModal: config.drawer?.closeOnClickModal ?? true,
      closeOnPressEscape: config.drawer?.closeOnPressEscape ?? true,
    },
    buttons: {
      showAdd: config.buttons?.showAdd ?? false,
      showEdit: config.buttons?.showEdit ?? false,
      showDelete: config.buttons?.showDelete ?? false,
      showView: config.buttons?.showView ?? false,
      showExport: config.buttons?.showExport ?? false,
      showImport: config.buttons?.showImport ?? false,
      showBatchDelete: config.buttons?.showBatchDelete ?? false,
      // 流程表单默认开启审批详情
      showApprovalDetail:
        config.buttons?.showApprovalDetail ??
        formMeta.value?.form_type === 'workflow',
    },
    buttonHooks: normalizeListButtonHooks(config.buttonHooks),
    // 新增/编辑时显示确认按钮
    showConfirmButton: config.showConfirmButton ?? true,
    // 保存后行为（兼容旧版 closeAfterSave）
    afterSaveAction: config.afterSaveAction
      || (config.closeAfterSave === false ? 'editMode' : 'close'),
    // 新增时可发起流程（仅流程表单有效）
    enableStartWorkflowOnAdd: config.enableStartWorkflowOnAdd ?? false,
    // 流程表单列表审批状态列（默认开启）
    showWorkflowStatusColumn:
      config.showWorkflowStatusColumn ??
      formMeta.value?.form_type === 'workflow',
    // 审批详情侧边栏宽度
    approvalDetailDrawerSize: config.approvalDetailDrawerSize || '90%',
    page: {
      showBackButton: config.page?.showBackButton ?? true,
      openInNewTab: config.page?.openInNewTab ?? true,
    },
    layout: {
      showBackButton: config.layout?.showBackButton ?? true,
      renderMode: config.layout?.renderMode || 'condition',
    },
    // 子表操作按钮
    subTableButtons: config.subTableButtons || [],
    customButtons: normalizeCustomButtons(config.customButtons),
    // 树形表格配置
    tree: {
      enabled: config.tree?.enabled ?? false,
      parentField: config.tree?.parentField || 'parent_id',
      lazy: config.tree?.lazy ?? false,
      defaultExpandAll: config.tree?.defaultExpandAll ?? false,
      indent: config.tree?.indent ?? 16,
      checkStrictly: config.tree?.checkStrictly ?? false,
    },
    viewTabs: normalizeViewTabsConfig(config.viewTabs),
  };
});

const cardGridStyle = computed(() => ({
  display: 'grid',
  gridTemplateColumns: `repeat(${listConfig.value.card.columns}, minmax(0, 1fr))`,
  gap: `${listConfig.value.card.gap}px`,
}));

// 弹窗状态
const showFormDialog = ref(false);
const dialogMode = ref<'add' | 'edit' | 'view'>('add');
const editingId = ref<null | string>(null);

const usesModalContainer = computed(() =>
  usesModalFormContainer(listConfig.value.containerType),
);

function navigateCrudByContainerType(
  action: 'add' | 'edit' | 'view',
  row?: any,
): boolean {
  const container = resolveFormListContainerConfig(sourceListConfig.value);
  if (usesModalFormContainer(container.containerType)) {
    return false;
  }
  const recordId =
    action === 'add'
      ? undefined
      : row
        ? getRowPk(row, pkField.value)
        : editingId.value;
  const target = buildFormCrudNavigationTarget({
    routePath: route.path,
    formCode: props.formCode,
    action,
    recordId: recordId == null ? undefined : String(recordId),
    viewId: props.viewId,
    defaultFormData: action === 'add' ? props.defaultFormData : undefined,
    container,
  });
  if (!target) {
    if (container.containerType === 'page' && container.page?.openInNewTab) {
      return true;
    }
    return false;
  }
  void router.push(target);
  return true;
}

// 选中的行
const selectedRows = ref<any[]>([]);

// 当前排序状态（用于后端排序）
const currentSort = ref<{
  field: string;
  order: 'ascending' | 'descending' | null;
}>({
  field: '',
  order: null,
});

// 当前过滤状态（用于后端过滤）
const currentFilters = ref<Record<string, any[]>>({});

// 导出配置对话框
const showExportDialog = ref(false);

// 导出进度对话框
const showExportProgressDialog = ref(false);
const exportProgressConfig = ref<{
  exportAsZip: boolean;
  includeImages: boolean;
  includeSubTables: boolean;
  queryParams: Record<string, any>;
  selectedFields: string[];
} | null>(null);

/**
 * 图片类列（`isFileImageComponent`）的 field 名单，给导出配置对话框用：
 * 不勾「导出图片文件」时这些列不出现在字段列表里（Excel 里也整列不出现）。（本地补丁 §072）
 */
const exportImageFields = computed(() =>
  flattenListColumns(sourceListConfig.value?.columns || [])
    .filter((col: any) =>
      isFileImageComponent(col?.originalComponent || col?.component),
    )
    .map((col: any) => col.field),
);

// 用户权限
const userPermissions = ref<FormPermissions>({
  view: false,
  add: false,
  edit: false,
  delete: false,
  export: false,
  import: false,
});

// 字段权限
const fieldPermissions = ref<FieldPermissions>({});

const isWorkflowForm = computed(
  () => formMeta.value?.form_type === 'workflow',
);

// 计算最终按钮显示状态（表单配置 AND 用户权限）
const effectiveButtons = computed(() => ({
  showAdd: listConfig.value.buttons.showAdd && userPermissions.value.add,
  showEdit: listConfig.value.buttons.showEdit && userPermissions.value.edit,
  showDelete:
    listConfig.value.buttons.showDelete && userPermissions.value.delete,
  showView: listConfig.value.buttons.showView && userPermissions.value.view,
  showExport:
    listConfig.value.buttons.showExport && userPermissions.value.export,
  showImport:
    listConfig.value.buttons.showImport && userPermissions.value.import,
  showBatchDelete:
    listConfig.value.buttons.showBatchDelete && userPermissions.value.delete,
  showApprovalDetail:
    isWorkflowForm.value &&
    !!listConfig.value.buttons.showApprovalDetail &&
    userPermissions.value.view,
}));

const showWorkflowStatusColumn = computed(
  () =>
    isWorkflowForm.value &&
    !!listConfig.value.showWorkflowStatusColumn &&
    userPermissions.value.view &&
    !props.selectionMode,
);

// 审批详情抽屉
const showApprovalDetailDrawer = ref(false);
const approvalDetailFormDataId = ref('');

function getWorkflowStatusLabel(status?: string) {
  switch (status) {
    case 'approved':
      return $t('form-manager.listDesign.workflowStatus.approved');
    case 'pending':
      return $t('form-manager.listDesign.workflowStatus.pending');
    case 'rejected':
      return $t('form-manager.listDesign.workflowStatus.rejected');
    case 'canceled':
    case 'cancelled':
      return $t('form-manager.listDesign.workflowStatus.canceled');
    case 'unknown':
      return $t('form-manager.listDesign.workflowStatus.unknown');
    default:
      return $t('form-manager.listDesign.workflowStatus.none');
  }
}

function getWorkflowStatusTagType(
  status?: string,
): 'danger' | 'info' | 'success' | 'warning' {
  switch (status) {
    case 'approved':
      return 'success';
    case 'pending':
      return 'warning';
    case 'rejected':
      return 'danger';
    case 'canceled':
    case 'cancelled':
      return 'info';
    case 'unknown':
      return 'info';
    default:
      return 'info';
  }
}

function handleApprovalDetail(row: any) {
  const id = getRowPkString(row, pkField.value);
  if (!id) return;
  approvalDetailFormDataId.value = id;
  showApprovalDetailDrawer.value = true;
}

function handleApprovalDetailSuccess() {
  showApprovalDetailDrawer.value = false;
  reloadListDataAfterMutation();
}

function handleApprovalDetailViewForm() {
  const id = approvalDetailFormDataId.value;
  if (!id) return;
  const row =
    (gridApi.tableData.value || []).find(
      (item: any) => getRowPkString(item, pkField.value) === id,
    ) ||
    cardDataList.value.find(
      (item: any) => getRowPkString(item, pkField.value) === id,
    );
  if (row) {
    handleView(row);
  } else {
    dialogMode.value = 'view';
    editingId.value = id;
    showFormDialog.value = true;
  }
}

// ============ 子表操作按钮相关 ============
const showSubTableContainer = ref(false);
const currentSubTableButton = ref<any>(null);
const currentMainRecordId = ref<string>('');

// ============ 生成单据弹窗相关 ============
const showGenerateDocumentDialog = ref(false);
const currentGenerateDocumentRow = ref<any>(null);
const currentGenerateDocumentTemplateIds = ref<string[] | undefined>(
  undefined,
);
const currentGenerateDocumentAutoRefresh = ref(true);

const router = useRouter();
const route = useRoute();

/** 视图 Tab：仅非选择模式；宿主托管时隐藏；有效项 ≤1 时隐藏 */
const viewsConfigForTabs = computed(() =>
  normalizeViewsConfig(formMeta.value?.views_config, formMeta.value?.list_config),
);

function resolveRouteViewId(): string {
  const fromQuery = route.query.viewId;
  if (typeof fromQuery === 'string' && fromQuery) return fromQuery;
  const fromParams = route.params.viewId;
  if (typeof fromParams === 'string' && fromParams) return fromParams;
  const match = route.path.match(/\/form-render\/[^/]+\/v\/([^/]+)/);
  return match?.[1] || '';
}

/** 本列表页对应的入口 list viewId（路由/props），Tab 切换不改它 */
const homeListViewId = computed(() => {
  if (props.viewId) return props.viewId;
  const fromRoute = resolveRouteViewId();
  if (fromRoute) return fromRoute;
  return resolvePrimaryListView(viewsConfigForTabs.value)?.id || '';
});

const runtimeViewTabs = computed(() =>
  resolveRuntimeViewTabs(
    viewsConfigForTabs.value,
    homeListViewId.value,
    findViewById(viewsConfigForTabs.value, homeListViewId.value),
  ),
);

const viewTabResolvedItems = computed(() =>
  runtimeViewTabs.value
    ? resolveViewTabItems(
        viewsConfigForTabs.value,
        runtimeViewTabs.value.tabs,
        { ensureViewId: homeListViewId.value },
      )
    : [],
);

const showViewTabs = computed(
  () =>
    !props.hideViewTabs &&
    !props.selectionMode &&
    viewTabResolvedItems.value.length > 1,
);

const viewTabItems = computed<ZqTabItem[]>(() =>
  viewTabResolvedItems.value.map((item) => ({
    key: item.id,
    label: item.name,
  })),
);

/** 页内 Tab 激活视图（不改路由） */
const localActiveViewId = ref('');

watch(
  [homeListViewId, showViewTabs],
  () => {
    if (!localActiveViewId.value || !showViewTabs.value) {
      localActiveViewId.value = homeListViewId.value || '';
      return;
    }
    const stillValid = viewTabResolvedItems.value.some(
      (item) => item.id === localActiveViewId.value,
    );
    if (!stillValid) {
      localActiveViewId.value = homeListViewId.value || '';
    }
  },
  { immediate: true },
);

const activeViewTabId = computed(
  () => localActiveViewId.value || homeListViewId.value || '',
);

const activeTabView = computed<FormViewItem | undefined>(() =>
  findViewById(viewsConfigForTabs.value, activeViewTabId.value),
);

/** 是否仍渲染本组件自身的列表内容（切到其他视图时改渲染其他组件） */
const showingHomeListContent = computed(() => {
  if (!showViewTabs.value) return true;
  const view = activeTabView.value;
  if (!view) return true;
  return view.type === 'list' && view.id === homeListViewId.value;
});

const tabsKeepAlive = computed(() => {
  if (!showViewTabs.value || !runtimeViewTabs.value) return false;
  return normalizeViewTabsConfig(runtimeViewTabs.value.tabs).keepAlive !== false;
});

/** keepAlive 下已访问过的非首页视图 */
const visitedAltViewIds = ref<string[]>([]);

const renderedAltViewIds = computed(() => {
  if (!showViewTabs.value) return [] as string[];
  if (tabsKeepAlive.value) return visitedAltViewIds.value;
  const id = activeViewTabId.value;
  if (!id || id === homeListViewId.value) return [];
  return [id];
});

function getTabViewById(viewId: string): FormViewItem | undefined {
  return findViewById(viewsConfigForTabs.value, viewId);
}

/** 列表顶部视图 Tab 预估高度（含外边距），用于 Page auto-content-height 扣减 */
const VIEW_TABS_HEIGHT_OFFSET = 47;

const listShellHeightOffset = computed(() => {
  const base =
    typeof props.heightOffset === 'number' ? props.heightOffset : undefined;
  const tabsExtra = showViewTabs.value ? VIEW_TABS_HEIGHT_OFFSET : 0;
  if (base !== undefined) {
    return base + tabsExtra;
  }
  return (props.selectionMode ? 0 : 26) + tabsExtra;
});

function handleViewTabChange(targetViewId: string) {
  if (!targetViewId || targetViewId === activeViewTabId.value) return;
  localActiveViewId.value = targetViewId;
  if (
    tabsKeepAlive.value &&
    targetViewId !== homeListViewId.value &&
    !visitedAltViewIds.value.includes(targetViewId)
  ) {
    visitedAltViewIds.value = [...visitedAltViewIds.value, targetViewId];
  }
}

watch(homeListViewId, () => {
  visitedAltViewIds.value = [];
});

// ============ 子表 Layout 条件渲染模式相关 ============
const subTableLayoutMode = ref<'add' | 'edit' | 'list' | 'none' | 'view'>(
  'none',
);
const subTableLayoutEditId = ref<null | string>(null);
const subTableLayoutLoading = ref(false);
const subTableLayoutSaving = ref(false);
const subTableLayoutFormRef = ref();
const subTableLayoutFormData = reactive<Record<string, any>>({});
const subTableLayoutFieldPermissions = ref<Record<string, any>>({});
const subTableFormMeta = ref<FormMeta | null>(null);
const subTableFormDataListRef = ref();

const {
  initFormData: initSubTableFormData,
  extractMainData: extractSubTableMainData,
  extractSubTables: extractSubTableSubTables,
  resetFormData: resetSubTableFormData,
} = useFormData(subTableLayoutFormData);

// 子表 Layout 模式页面标题
const subTableLayoutPageTitle = computed(() => {
  const baseName =
    currentSubTableButton.value?.buttonText ||
    $t('form-manager.formRender.subTableData');
  const titles = {
    none: '',
    list: baseName,
    add: `${$t('common.add')}${baseName}`,
    edit: `${$t('common.edit')}${baseName}`,
    view: `${$t('common.view')}${baseName}`,
  };
  return titles[subTableLayoutMode.value];
});

// 子表 Layout 模式是否只读
const subTableLayoutIsReadonly = computed(
  () => subTableLayoutMode.value === 'view',
);

// 子表表单配置
const subTableFormConf = computed(() => {
  return (
    subTableFormMeta.value?.form_config || {
      items: [],
      labelWidth: 100,
      labelPosition: 'right',
      size: 'default',
    }
  );
});

// 嵌套孙表 Dialog 依赖：schema 查找 + 主键/孤儿行过滤
provide(
  'codeGeneratorFormItems',
  computed(() => subTableFormConf.value?.items || []),
);
provide(
  'formDesignTableConfigs',
  computed(() => subTableFormConf.value?.tableConfigs || []),
);

const subTableFormContainerStyle = computed(() =>
  resolveFormContainerStyle(subTableFormConf.value, {
    defaultPadding: 24,
    defaultMaxWidth: '100%',
    borderRadius: 8,
    noBorderRadius: 8,
  }),
);

// ============ 关联表单详情弹窗相关 ============
const showRelatedFormDialog = ref(false);
const relatedFormLoading = ref(false);
const relatedFormMeta = ref<FormMeta | null>(null);
const relatedFormData = reactive<Record<string, any>>({});
const relatedFormFieldPermissions = ref<Record<string, any>>({});
const relatedFormCode = ref('');
const relatedRecordId = ref('');

// 关联表单配置
const relatedFormConf = computed(() => {
  return (
    relatedFormMeta.value?.form_config || {
      items: [],
      labelWidth: 100,
      labelPosition: 'right',
      size: 'default',
    }
  );
});

// 关联表单弹窗标题
const relatedFormDialogTitle = computed(() => {
  return relatedFormMeta.value?.name || $t('common.view');
});

// 子表初始过滤条件
const subTableInitialFilters = computed(() => {
  if (
    !currentSubTableButton.value?.foreignKeyField ||
    !currentMainRecordId.value
  ) {
    return {};
  }
  return {
    [currentSubTableButton.value.foreignKeyField]: {
      type: 'eq',
      value: currentMainRecordId.value,
    },
  };
});

// 子表新增时的默认数据
const subTableDefaultFormData = computed(() => {
  if (
    !currentSubTableButton.value?.foreignKeyField ||
    !currentMainRecordId.value
  ) {
    return {};
  }
  return {
    [currentSubTableButton.value.foreignKeyField]: currentMainRecordId.value,
  };
});

// 构建子表路由路径
function buildSubTablePath(action: string, id?: string) {
  const subFormCode = currentSubTableButton.value?.subFormCode;
  if (!subFormCode) return '';

  const match = route.path.match(/^\/app\/([^/]+)/);
  const devMatch = route.path.match(/^\/app-dev\/([^/]+)/);

  let basePath: string;
  if (match && match[1]) {
    basePath = `/app/${match[1]}/form-layout/${subFormCode}`;
  } else if (devMatch && devMatch[1]) {
    basePath = `/app-dev/${devMatch[1]}/form-layout/${subFormCode}`;
  } else {
    basePath = `/form-layout/${subFormCode}`;
  }
  return id ? `${basePath}/${action}/${id}` : `${basePath}/${action}`;
}

// 加载子表单元数据
async function loadSubTableFormMeta() {
  if (!currentSubTableButton.value?.subFormCode) return;

  subTableLayoutLoading.value = true;
  try {
    subTableFormMeta.value = await getFormByCodeApi(
      currentSubTableButton.value.subFormCode,
    );
  } catch (error) {
    console.error('加载子表单失败:', error);
    ElMessage.error($t('form-manager.formRender.loadSubFormFailed'));
  } finally {
    subTableLayoutLoading.value = false;
  }
}

// 加载子表 Layout 模式字段权限
async function loadSubTableLayoutFieldPermissions() {
  if (!currentSubTableButton.value?.subFormCode) return;
  try {
    subTableLayoutFieldPermissions.value = await getFieldPermissionsApi(
      currentSubTableButton.value.subFormCode,
    );
  } catch (error) {
    console.error('加载字段权限失败:', error);
    subTableLayoutFieldPermissions.value = {};
  }
}

// 加载子表 Layout 模式编辑数据
async function loadSubTableLayoutEditData() {
  if (!subTableLayoutEditId.value) return;

  subTableLayoutLoading.value = true;
  try {
    await loadSubTableLayoutFieldPermissions();

    if (subTableFormMeta.value?.form_config?.items) {
      initSubTableFormData(subTableFormMeta.value.form_config.items, subTableFormMeta.value.form_config.tableConfigs);
    }

    const detail = await getFormDataDetailApi(
      currentSubTableButton.value.subFormCode,
      subTableLayoutEditId.value,
    );

    let mainData = detail.main;
    if (!mainData && !detail.main && typeof detail === 'object') {
      const { sub_tables, ...rest } = detail;
      mainData = rest;
    }

    if (mainData) {
      const trimmedData: Record<string, any> = {};
      Object.keys(mainData).forEach((key) => {
        const value = mainData[key];
        trimmedData[key] = typeof value === 'string' ? value.trim() : value;
      });
      Object.assign(subTableLayoutFormData, trimmedData);
    }

    const subTables = detail.sub_tables;
    if (subTables) {
      Object.keys(subTables).forEach((key) => {
        if (Array.isArray(subTables[key])) {
          subTableLayoutFormData[key] = subTables[key].map((row: any) => ({
            ...row,
            _id: getRowUiKey(
              row,
              resolveSubTablePkField(subTableFormMeta.value, key),
            ),
            _isEditing: false,
          }));
        }
      });
    }
  } catch (error: any) {
    console.error('Failed to load form data:', error);
    ElMessage.error(
      error?.message || $t('form-manager.formRender.loadDataFailed'),
    );
  } finally {
    subTableLayoutLoading.value = false;
  }
}

// 子表 Layout 模式保存表单
async function handleSubTableLayoutSave() {
  if (!subTableLayoutFormRef.value) return;

  try {
    await subTableLayoutFormRef.value.validate();
  } catch {
    ElMessage.warning($t('form-manager.formRender.validateFailed'));
    return;
  }

  subTableLayoutSaving.value = true;
  try {
    if (
      subTableFormMeta.value?.form_config?.items &&
      currentSubTableButton.value?.subFormCode
    ) {
      await ensureSubmitCodeGenerators(
        subTableFormMeta.value.form_config.items,
        subTableLayoutFormData,
        currentSubTableButton.value.subFormCode,
      );
    }

    const mainData = extractSubTableMainData(
      subTableFormMeta.value!.form_config.items,
    );
    const subTables = extractSubTableSubTables(
      subTableFormMeta.value!.form_config.items,
      subTableFormMeta.value!.form_config.tableConfigs,
    );

    // 确保外键字段被填充
    if (
      currentSubTableButton.value?.foreignKeyField &&
      currentMainRecordId.value
    ) {
      mainData[currentSubTableButton.value.foreignKeyField] =
        currentMainRecordId.value;
    }

    const payload = {
      main: mainData,
      sub_tables: subTables,
    };

    const action = listConfig.value.afterSaveAction || 'close';

    if (subTableLayoutMode.value === 'add') {
      const result = await createFormDataApi(
        currentSubTableButton.value.subFormCode,
        payload,
      );
      ElMessage.success($t('common.createSuccess'));

      if (action === 'editMode' && result) {
        const subPk = resolveFormPkField(subTableFormMeta.value);
        const pkVal = getRowPk(result, subPk);
        if (pkVal != null) {
          subTableLayoutEditId.value = pkVal;
          subTableLayoutMode.value = 'edit';
          return;
        }
      } else if (action === 'continueAdd') {
        resetSubTableFormData();
        if (subTableFormMeta.value?.form_config?.items) {
          initSubTableFormData(subTableFormMeta.value.form_config.items, subTableFormMeta.value.form_config.tableConfigs);
        }
        if (
          currentSubTableButton.value?.foreignKeyField &&
          currentMainRecordId.value
        ) {
          subTableLayoutFormData[
            currentSubTableButton.value.foreignKeyField
          ] = currentMainRecordId.value;
        }
        return;
      }
    } else if (subTableLayoutMode.value === 'edit') {
      await updateFormDataApi(
        currentSubTableButton.value.subFormCode,
        subTableLayoutEditId.value!,
        payload,
      );
      ElMessage.success($t('common.updateSuccess'));
      if (action !== 'close') {
        return;
      }
    }

    handleSubTableLayoutBack();
  } catch (error: any) {
    console.error('Failed to save form data:', error);
    ElMessage.error(error?.message || $t('common.saveFailed'));
  } finally {
    subTableLayoutSaving.value = false;
  }
}

// 子表 Layout 模式返回列表
function handleSubTableLayoutBack() {
  subTableLayoutMode.value = 'list';
  subTableLayoutEditId.value = null;
  resetSubTableFormData();
  // 刷新子表列表数据
  subTableFormDataListRef.value?.reload();
}

// 子表 Layout 模式返回主表
function handleSubTableLayoutClose() {
  subTableLayoutMode.value = 'none';
  subTableLayoutEditId.value = null;
  resetSubTableFormData();
  currentSubTableButton.value = null;
  currentMainRecordId.value = '';
  subTableFormMeta.value = null;
}

// 子表 Layout 条件渲染模式 - 新增
function handleSubTableLayoutAdd() {
  resetSubTableFormData();
  loadSubTableLayoutFieldPermissions().then(() => {
    if (subTableFormMeta.value?.form_config?.items) {
      initSubTableFormData(subTableFormMeta.value.form_config.items, subTableFormMeta.value.form_config.tableConfigs);
    }
    // 填充外键默认值
    if (
      currentSubTableButton.value?.foreignKeyField &&
      currentMainRecordId.value
    ) {
      subTableLayoutFormData[currentSubTableButton.value.foreignKeyField] =
        currentMainRecordId.value;
    }
  });
  subTableLayoutMode.value = 'add';
}

// 子表 Layout 条件渲染模式 - 编辑
function handleSubTableLayoutEdit(row: any) {
  const subPk = resolveFormPkField(subTableFormMeta.value);
  subTableLayoutEditId.value = getRowPk(row, subPk);
  subTableLayoutMode.value = 'edit';
  loadSubTableLayoutEditData();
}

// 子表 Layout 条件渲染模式 - 查看
function handleSubTableLayoutView(row: any) {
  const subPk = resolveFormPkField(subTableFormMeta.value);
  subTableLayoutEditId.value = getRowPk(row, subPk);
  subTableLayoutMode.value = 'view';
  loadSubTableLayoutEditData();
}

// 打开子表单
function handleOpenSubTable(row: any, buttonConfig: any) {
  currentMainRecordId.value = getRowPk(row, pkField.value);
  currentSubTableButton.value = buttonConfig;

  const containerType = buttonConfig?.containerType;
  const renderMode = buttonConfig?.containerConfig?.renderMode || 'condition';

  if (containerType === 'layout') {
    if (renderMode === 'route') {
      // Layout 路由渲染模式：跳转到子表单的 form-render 路由
      const subFormCode = buttonConfig.subFormCode;
      const foreignKeyField = buttonConfig.foreignKeyField;
      const match = route.path.match(/^\/app\/([^/]+)/);
      const devMatch = route.path.match(/^\/app-dev\/([^/]+)/);

      let basePath: string;
      if (match && match[1]) {
        basePath = `/app/${match[1]}/form-render/${subFormCode}`;
      } else if (devMatch && devMatch[1]) {
        basePath = `/app-dev/${devMatch[1]}/form-render/${subFormCode}`;
      } else {
        basePath = `/form-render/${subFormCode}`;
      }
      // 带上外键过滤参数
      router.push({
        path: basePath,
        query: {
          [`filter_${foreignKeyField}`]: getRowPk(row, pkField.value),
          [`default_${foreignKeyField}`]: getRowPk(row, pkField.value),
        },
      });
    } else {
      // Layout 条件渲染模式：在当前页面内切换视图
      subTableLayoutMode.value = 'list';
      loadSubTableFormMeta();
    }
  } else {
    // Dialog/Drawer/Page 模式：使用 SubTableFormContainer
    showSubTableContainer.value = true;
  }
}

// 关闭子表单
function handleSubTableClosed() {
  showSubTableContainer.value = false;
  currentSubTableButton.value = null;
  currentMainRecordId.value = '';
}

// ============ 卡片模式相关 ============
const cardSearchKeyword = ref('');
const cardDataList = ref<any[]>([]);
const cardPagination = ref({
  current: 1,
  pageSize: 12,
  total: 0,
});
const cardQueryForm = ref<Record<string, any>>({});
const sidebarFilterForm = ref<Record<string, any>>({});

const isSplitMode = computed(() => listConfig.value.listType === 'split');
const showRightSearch = computed(
  () =>
    isSplitMode.value && listConfig.value.split?.showRightSearch === true,
);
const splitRightIsTable = computed(
  () =>
    isSplitMode.value && listConfig.value.split.rightListType === 'table',
);
const splitRightIsCard = computed(
  () => isSplitMode.value && listConfig.value.split.rightListType === 'card',
);
const useTableGrid = computed(
  () => listConfig.value.listType === 'table' || splitRightIsTable.value,
);
const useCardView = computed(
  () => listConfig.value.listType === 'card' || splitRightIsCard.value,
);

const sidebarFilterFieldsList = computed(() => {
  const fields = sourceListConfig.value?.sidebarFilterFields || [];
  const items = formMeta.value?.form_config?.items || [];
  return fields.map((f) => enrichFilterFieldFromFormConfig(f, items));
});

// ============ 游标分页状态（Table 和 Card 共用） ============
const cursorState = ref({
  nextCursor: null as null | string,
  prevCursor: null as null | string,
  hasMore: false,
  hasPrev: false,
  pageSize: 20,
});

// Card 模式游标分页虚拟页码（ElPagination 需要 currentPage + total 来控制 prev/next 按钮禁用状态）
const cursorVirtualPage = ref(1);
const cardCursorVirtualTotal = computed(() => {
  const page = cursorVirtualPage.value;
  const size = cardPagination.value.pageSize;
  if (cursorState.value.hasMore) {
    return (page + 1) * size;
  }
  return page * size;
});

/** 运行时归一化顶部查询字段（补全数据源、合并动态选项） */
function normalizeQueryFieldForRuntime(rawField: any, formItems: any[]) {
  let field = enrichFilterFieldFromFormConfig(rawField, formItems);
  if (field.originalComponent === 'switch' && field.component !== 'select') {
    field = {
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
  const dynamicOpts = queryFieldDynamicOptions.value[field.field];
  if (dynamicOpts && dynamicOpts.length > 0) {
    field = { ...field, options: dynamicOpts };
  }
  return field;
}

/** Table 模式与分栏+右侧顶部搜索共用同一套 Grid 查询表单配置 */
function shouldShowTableTopSearch() {
  return !isSplitMode.value || showRightSearch.value;
}

function getTableSearchFormOptions() {
  const schema = formSchema.value;
  return {
    schema,
    submitOnChange: true,
    wrapperClass: 'grid-cols-12',
    // 默认展开，避免折叠状态下只显示第一个查询项（如分栏顶部配置了多个字段）
    collapsed: false,
    showCollapseButton: schema.length > 2,
    actionLayout: 'rowEnd' as const,
  };
}

// 卡片模式顶部查询：纯 Card 最多 3 个；分栏+右侧顶部搜索不限制数量
const cardQueryFields = computed(() => {
  const queryFields = sourceListConfig.value?.queryFields || [];
  const items = formMeta.value?.form_config?.items || [];
  const useAllTopFields = isSplitMode.value && showRightSearch.value;
  const fields = useAllTopFields ? queryFields : queryFields.slice(0, 3);
  return fields.map((field: any) =>
    normalizeQueryFieldForRuntime(field, items),
  );
});

// 加载卡片数据
async function loadCardData() {
  if (!props.formCode || !useCardView.value) return;

  if (props.sourceFiltersBlocked) {
    cardDataList.value = [];
    cardPagination.value.total = 0;
    return;
  }

  try {
    loading.value = true;
    const filterFormValues = isSplitMode.value
      ? await getMergedSplitFilterValues()
      : cardQueryForm.value;
    const params: any = {
      page: cardPagination.value.current,
      pageSize: cardPagination.value.pageSize,
      ...buildFilterQueryParams(filterFormValues),
    };

    // 处理默认排序（卡片模式也支持排序）
    const defaultSort = listConfig.value.table.defaultSort;
    if (Array.isArray(defaultSort) && defaultSort.length > 0) {
      const validSorts = defaultSort.filter((s: any) => s.field);
      if (validSorts.length > 0) {
        params.sortFields = validSorts.map((s: any) => s.field).join(',');
        params.sortOrders = validSorts.map((s: any) => s.order).join(',');
      }
    }

    if (listConfig.value.card.useCursorPagination) {
      const cursorParams = { ...params };
      delete cursorParams.page;
      if (cursorState.value.nextCursor && cardCursorDirection.value === 'next') {
        cursorParams.cursor = cursorState.value.nextCursor;
        cursorParams.cursorDirection = 'next';
      } else if (cursorState.value.prevCursor && cardCursorDirection.value === 'prev') {
        cursorParams.cursor = cursorState.value.prevCursor;
        cursorParams.cursorDirection = 'prev';
      }
      const res = await getFormDataListCursorApi(props.formCode, cursorParams);
      cardDataList.value = res.items || [];
      cursorState.value.hasMore = res.has_more;
      cursorState.value.nextCursor = res.next_cursor;
      cursorState.value.prevCursor = res.prev_cursor;
      cursorState.value.hasPrev = !!res.prev_cursor;
    } else {
      const res = await getFormDataListApi(props.formCode, params);
      cardDataList.value = res.items || [];
      cardPagination.value.total = res.total || 0;
    }
  } catch (error) {
    console.error('加载卡片数据失败:', error);
    cardDataList.value = [];
  } finally {
    loading.value = false;
  }
}

// 卡片游标翻页方向（仅游标分页时使用）
const cardCursorDirection = ref<'next' | 'prev'>('next');

// 卡片搜索
function handleCardSearch() {
  cardPagination.value.current = 1;
  cursorVirtualPage.value = 1;
  cardCursorDirection.value = 'next';
  cursorState.value.nextCursor = null;
  cursorState.value.prevCursor = null;
  loadCardData();
}

// 重置卡片查询
function handleCardReset() {
  cardQueryForm.value = {};
  cardPagination.value.current = 1;
  cursorVirtualPage.value = 1;
  cardCursorDirection.value = 'next';
  cursorState.value.nextCursor = null;
  cursorState.value.prevCursor = null;
  loadCardData();
}

// 卡片分页变化
function handleCardPageChange(page: number) {
  cardPagination.value.current = page;
  loadCardData();
}

function handleCardSizeChange(size: number) {
  cardPagination.value.pageSize = size;
  cardPagination.value.current = 1;
  cursorVirtualPage.value = 1;
  cardCursorDirection.value = 'next';
  cursorState.value.nextCursor = null;
  cursorState.value.prevCursor = null;
  loadCardData();
}

// 卡片游标分页 - 上一页
function handleCardCursorPrev() {
  cardCursorDirection.value = 'prev';
  cursorVirtualPage.value = Math.max(1, cursorVirtualPage.value - 1);
  loadCardData();
}

// 卡片游标分页 - 下一页
function handleCardCursorNext() {
  cardCursorDirection.value = 'next';
  cursorVirtualPage.value++;
  loadCardData();
}

// 卡片游标分页 - ElPagination 的 current-change 回调
function handleCardCursorPageChange(newPage: number) {
  if (newPage > cursorVirtualPage.value) {
    handleCardCursorNext();
  } else if (newPage < cursorVirtualPage.value) {
    handleCardCursorPrev();
  }
}

// 卡片游标分页 - 切换每页条数
function handleCardCursorSizeChange(size: number) {
  cardPagination.value.pageSize = size;
  cursorVirtualPage.value = 1;
  cardCursorDirection.value = 'next';
  cursorState.value.nextCursor = null;
  cursorState.value.prevCursor = null;
  loadCardData();
}

// 卡片点击（查看详情或选择）
function handleCardClick(item: any) {
  // 选择模式下，点击卡片触发选择
  if (props.selectionMode) {
    if (!isSelectionRowSelectable(item)) return;
    emit('row-select', item);
    return;
  }
  if (effectiveButtons.value.showView) {
    handleView(item);
  }
}

// 从 columns 中获取字段的完整配置
function getFieldConfigFromColumns(fieldName: string): any {
  return findListColumnLeaf(
    sourceListConfig.value?.columns || [],
    fieldName,
  );
}

// 合并卡片字段配置和 columns 配置
function getMergedCardFieldConfig(cardFieldConfig: any): any {
  if (!cardFieldConfig || !cardFieldConfig.field) return cardFieldConfig;

  // 从 columns 中获取完整配置
  const columnConfig = getFieldConfigFromColumns(cardFieldConfig.field);
  if (columnConfig) {
    // 合并配置，columns 中的配置优先
    return { ...cardFieldConfig, ...columnConfig };
  }

  return cardFieldConfig;
}

function resolveListCardFieldProps(field: string): FormViewCardFieldProps {
  const col = getFieldConfigFromColumns(field);
  if (col) return listColumnToKanbanFieldProps(col);

  // 旧配置：cardBlocks 引用了未入选 columns 的字段时，从 cardFields 镜像兜底
  const legacy = findLegacyCardFieldRef(field);
  if (legacy) {
    return listColumnToKanbanFieldProps(legacy as any);
  }
  return {};
}

function findLegacyCardFieldRef(field: string): any | null {
  const cf = listConfig.value.cardFields || {};
  const slots = [
    cf.icon,
    cf.title,
    cf.subtitle,
    cf.description,
    cf.footerLeft,
    cf.footerRight,
    ...(Array.isArray(cf.tags) ? cf.tags : []),
  ];
  return slots.find((item) => item?.field === field) || null;
}

function findFormItemFieldMeta(field: string): {
  label?: string;
  component?: string;
} | null {
  const items = formMeta.value?.form_config?.items || [];
  const stack = [...items];
  while (stack.length) {
    const item = stack.shift();
    if (!item) continue;
    if (item.field === field) {
      return {
        label: item.label || field,
        component: item.type || item.component || 'input',
      };
    }
    if (Array.isArray(item.children)) stack.push(...item.children);
    if (Array.isArray(item.columns)) {
      for (const col of item.columns) {
        if (Array.isArray(col?.list)) stack.push(...col.list);
        if (Array.isArray(col?.children)) stack.push(...col.children);
      }
    }
    if (Array.isArray(item.list)) stack.push(...item.list);
    if (Array.isArray(item.items)) stack.push(...item.items);
  }
  return null;
}

function resolveListCardFieldMeta(field: string) {
  const col = getFieldConfigFromColumns(field);
  if (col) {
    return {
      label: col.label || field,
      component: col.component || col.originalComponent || 'input',
      options: Array.isArray(col.options) ? col.options : undefined,
    };
  }
  const legacy = findLegacyCardFieldRef(field);
  if (legacy) {
    return {
      label: legacy.label || field,
      component: legacy.component || 'input',
      options: Array.isArray(legacy.options) ? legacy.options : undefined,
    };
  }
  const formMetaItem = findFormItemFieldMeta(field);
  if (formMetaItem) {
    return {
      label: formMetaItem.label || field,
      component: formMetaItem.component || 'input',
    };
  }
  return { label: field, component: 'input' };
}

function isListCardUserSelectorField(field: string): boolean {
  const meta = resolveListCardFieldMeta(field);
  return isUserSelectorComponent(meta.component || '');
}

// 判断是否是用户选择器组件
function isUserSelectorComponent(componentType: string): boolean {
  return ['user-select', 'user-selector', 'UserSelector'].includes(componentType);
}

// 获取卡片图标区域的合并配置（用于模板中判断 showAsAvatar 等属性）
const mergedIconConfig = computed(() => {
  const iconField = listConfig.value.cardFields?.icon;
  if (!iconField) return null;

  const merged = { ...getMergedCardFieldConfig(iconField) };

  // 如果没有 isUserSelector 属性，通过组件类型判断
  if (merged.isUserSelector === undefined) {
    const component =
      merged.component || merged.originalComponent || iconField.component;
    merged.isUserSelector = isUserSelectorComponent(component);
  }

  // 如果是用户选择器且在图标区域，默认启用头像显示
  if (merged.isUserSelector && merged.showAsAvatar === undefined) {
    merged.showAsAvatar = true;
  }

  return merged;
});

// 获取卡片字段值
function getCardFieldValue(item: any, fieldConfig: any): any {
  if (!fieldConfig || !fieldConfig.field) return null;

  // 获取合并后的配置
  const mergedConfig = getMergedCardFieldConfig(fieldConfig);

  let value = item[mergedConfig.field];

  // 优先使用 displayField 配置的字段（与 zq-table 保持一致）
  if (
    mergedConfig.displayField &&
    item[mergedConfig.displayField] !== undefined
  ) {
    value = item[mergedConfig.displayField];
  }
  // 检查是否有 _label 后缀的显示字段（字典、静态选项等）
  else {
    const labelField = `${mergedConfig.field}_label`;
    if (item[labelField] !== undefined) {
      value = item[labelField];
    }
    // 检查是否有 _name 后缀的显示字段（省市区、关联字段等）
    else {
      const nameField = `${mergedConfig.field}_name`;
      if (item[nameField] !== undefined) {
        value = item[nameField];
      }
    }
  }

  // 如果值是数组，尝试转换为字符串
  if (Array.isArray(value)) {
    value = value.join(', ');
  }

  // 格式化处理
  if (
    mergedConfig.formatter &&
    mergedConfig.formatter !== 'none' &&
    value != null
  ) {
    value = formatCardValue(value, mergedConfig.formatter);
  }

  // 前缀后缀
  if (value != null && value !== '') {
    if (mergedConfig.prefix) value = `${mergedConfig.prefix}${value}`;
    if (mergedConfig.suffix) value = `${value}${mergedConfig.suffix}`;
  }

  return value;
}

// 格式化卡片字段值
function formatCardValue(value: any, formatter: string): string {
  if (value == null) return '';

  switch (formatter) {
    case 'date': {
      if (value) {
        const date = new Date(value);
        if (!isNaN(date.getTime())) {
          return date.toLocaleDateString('zh-CN');
        }
      }
      return String(value);
    }
    case 'datetime': {
      if (value) {
        const date = new Date(value);
        if (!isNaN(date.getTime())) {
          return date.toLocaleString('zh-CN');
        }
      }
      return String(value);
    }
    case 'money': {
      const num = Number(value);
      if (!isNaN(num)) {
        return `¥${num.toLocaleString('zh-CN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
      }
      return String(value);
    }
    case 'number': {
      const n = Number(value);
      if (!isNaN(n)) {
        return n.toLocaleString('zh-CN');
      }
      return String(value);
    }
    case 'percent': {
      const pct = Number(value);
      if (!isNaN(pct)) {
        return `${(pct * 100).toFixed(2)}%`;
      }
      return String(value);
    }
    default: {
      return String(value);
    }
  }
}

// 获取卡片字段显示值（用于带选项的字段）
function getCardFieldDisplayValue(item: any, fieldConfig: any): string {
  if (!fieldConfig || !fieldConfig.field) return '';

  // 获取合并后的配置
  const mergedConfig = getMergedCardFieldConfig(fieldConfig);

  const value = item[mergedConfig.field];

  // 优先使用 displayField 配置的字段（与 zq-table 保持一致）
  if (
    mergedConfig.displayField &&
    item[mergedConfig.displayField] !== undefined
  ) {
    return String(item[mergedConfig.displayField] ?? '');
  }

  // 检查是否有 _label 后缀的显示字段（字典、静态选项等）
  const labelField = `${mergedConfig.field}_label`;
  if (item[labelField] !== undefined) {
    return String(item[labelField] ?? '');
  }

  // 检查是否有 _name 后缀的显示字段（省市区、关联字段等）
  const nameField = `${mergedConfig.field}_name`;
  if (item[nameField] !== undefined) {
    return String(item[nameField] ?? '');
  }

  // 关联字段显示名称（后端返回 {field}_name）
  if (mergedConfig.showDisplayName && item[nameField] !== undefined) {
    return String(item[nameField] ?? '');
  }

  // 如果有选项配置，查找对应的 label
  const cardOptions = buildEffectiveTagOptions(
    mergedConfig.field,
    mergedConfig.options,
  );
  if (cardOptions.length > 0) {
    const option = cardOptions.find(
      (opt: any) => String(opt.value) === String(value),
    );
    if (option) return option.label;
  }

  // 如果值是数组，转换为字符串
  if (Array.isArray(value)) {
    return value.join(', ');
  }

  // 格式化处理
  if (
    mergedConfig.formatter &&
    mergedConfig.formatter !== 'none' &&
    value != null
  ) {
    return formatCardValue(value, mergedConfig.formatter);
  }

  return String(value ?? '');
}

// 获取卡片标签类型
function getCardTagType(
  item: any,
  fieldConfig: any,
): 'danger' | 'info' | 'primary' | 'success' | 'warning' | undefined {
  if (!fieldConfig || !fieldConfig.field) return undefined;

  // 获取合并后的配置
  const mergedConfig = getMergedCardFieldConfig(fieldConfig);
  const dsMeta = resolveColumnDataSourceMeta(mergedConfig);

  if (
    !supportsPerOptionTagConfig({
      originalComponent: mergedConfig.originalComponent,
      ...dsMeta,
    })
  ) {
    return undefined;
  }

  const effectiveOptions = buildEffectiveTagOptions(
    mergedConfig.field,
    mergedConfig.options,
  );
  if (!effectiveOptions?.length) return undefined;
  const value = item[mergedConfig.field];
  const option = effectiveOptions.find(
    (opt: any) => String(opt.value) === String(value),
  );
  const tagType = option?.tagType;
  // 确保返回有效的 tag 类型或 undefined
  if (
    tagType &&
    ['danger', 'info', 'primary', 'success', 'warning'].includes(tagType)
  ) {
    return tagType as 'danger' | 'info' | 'primary' | 'success' | 'warning';
  }
  return undefined;
}

// 获取卡片头像 URL
function getCardAvatarUrl(item: any, fieldConfig: any): string {
  if (!fieldConfig || !fieldConfig.field) return '';

  // 获取合并后的配置
  const mergedConfig = getMergedCardFieldConfig(fieldConfig);

  // 尝试获取头像字段
  const avatarField = `${mergedConfig.field}_avatar`;
  if (item[avatarField]) {
    return item[avatarField];
  }

  // 如果字段值本身是 URL
  const value = item[mergedConfig.field];
  if (
    typeof value === 'string' &&
    (value.startsWith('http') || value.startsWith('/'))
  ) {
    return value;
  }

  return '';
}

// 判断卡片字段是否是 form-selector 类型
function isCardFieldFormSelector(fieldConfig: any): boolean {
  if (!fieldConfig || !fieldConfig.field) return false;
  const mergedConfig = getMergedCardFieldConfig(fieldConfig);
  return (
    mergedConfig.originalComponent === 'form-selector' &&
    !!mergedConfig.formCode
  );
}

// 获取卡片字段的 formCode
function getCardFieldFormCode(fieldConfig: any): string {
  if (!fieldConfig || !fieldConfig.field) return '';
  const mergedConfig = getMergedCardFieldConfig(fieldConfig);
  return mergedConfig.formCode || '';
}

// 处理卡片中 form-selector 字段的点击
function handleCardFormSelectorClick(e: Event, item: any, fieldConfig: any) {
  e.stopPropagation();
  const formCode = getCardFieldFormCode(fieldConfig);
  const recordId = item[fieldConfig.field];
  if (formCode && recordId) {
    handleFormSelectorClick(formCode, recordId);
  }
}

// 加载用户权限
async function loadUserPermissions() {
  if (!props.formCode) return;
  try {
    userPermissions.value = await getFormPermissionsApi(props.formCode);
    patchAssistantRuntimeContext();
  } catch (error) {
    console.error('加载权限失败:', error);
    // 权限加载失败时，默认无权限
    userPermissions.value = {
      view: false,
      add: false,
      edit: false,
      delete: false,
      export: false,
      import: false,
    };
    patchAssistantRuntimeContext();
  }
}

const { patchContext: patchFormRuntimeContext, getContext: getFormRuntimeContext } =
  useFormRuntimeContext();

function patchAssistantRuntimeContext() {
  if (!props.formCode || props.selectionMode) return;
  if (props.assistantActive === false) return;
  const runtime = getFormRuntimeContext();
  // 弹窗增改中时不要把 mode 打回 list
  if (
    runtime?.form_code === props.formCode &&
    (runtime.mode === 'add' || runtime.mode === 'edit')
  ) {
    patchFormRuntimeContext({
      form_code: props.formCode,
      permissions: { ...userPermissions.value },
    });
    return;
  }
  // 非激活 Tab 晚到的权限回调不要抢写 view_id
  if (
    runtime?.form_code === props.formCode &&
    runtime.view_id &&
    props.viewId &&
    runtime.view_id !== props.viewId
  ) {
    return;
  }
  patchFormRuntimeContext({
    form_code: props.formCode,
    view_id: props.viewId,
    view_type: 'list',
    mode: 'list',
    permissions: { ...userPermissions.value },
  });
}

function filtersToFormValues(
  filters: ApplyListFiltersAction['filters'],
): Record<string, any> {
  const values: Record<string, any> = {};
  for (const item of filters || []) {
    if (!item?.field) continue;
    const op = (item.op || 'like').toLowerCase();
    if (op === 'range' && Array.isArray(item.value)) {
      values[item.field] = item.value;
    } else if (op === 'in' && Array.isArray(item.value)) {
      values[item.field] = item.value;
    } else if (op === 'gte' || op === 'lte') {
      const current = Array.isArray(values[item.field])
        ? [...values[item.field]]
        : [undefined, undefined];
      if (op === 'gte') current[0] = item.value;
      if (op === 'lte') current[1] = item.value;
      values[item.field] = current;
    } else {
      values[item.field] = item.value;
    }
  }
  return values;
}

function shouldHandleAssistantListFilters(action: ApplyListFiltersAction) {
  if (!listSurfaceActive.value) return false;
  if (props.selectionMode) return false;
  if (props.assistantActive === false) return false;
  if (action.form_code !== props.formCode) return false;

  const runtime = getFormRuntimeContext();
  const targetViewId = action.view_id || runtime?.view_id || undefined;

  // 有目标 view 时：仅 viewId 精确匹配的实例处理
  if (targetViewId) {
    return props.viewId === targetViewId;
  }
  // 无 view 信息：仅无 viewId 的嵌入列表处理，避免 keep-alive 多实例群刷
  return !props.viewId;
}

async function applyAssistantListFilters(action: ApplyListFiltersAction) {
  if (!shouldHandleAssistantListFilters(action)) return;

  const values = filtersToFormValues(action.filters || []);
  let applied = false;
  try {
    if (isSplitMode.value) {
      Object.assign(sidebarFilterForm.value, values);
      if (splitRightIsCard.value) {
        Object.assign(cardQueryForm.value, values);
      } else if (
        gridApi.formApi &&
        typeof gridApi.formApi.setValues === 'function'
      ) {
        await gridApi.formApi.setValues(values);
      }
      handleSplitSearch();
      applied = true;
    } else if (useCardView.value) {
      Object.assign(cardQueryForm.value, values);
      cardPagination.value.current = 1;
      loadCardData();
      applied = true;
    } else if (
      useTableGrid.value &&
      gridApi.formApi &&
      typeof gridApi.formApi.setValues === 'function'
    ) {
      await gridApi.formApi.setValues(values);
      resetCursorState();
      await gridApi.reload();
      applied = true;
    } else if (useTableGrid.value && Object.keys(values).length === 0) {
      resetCursorState();
      await gridApi.reload();
      applied = true;
    }

    if (!applied) {
      ElMessage.warning($t('global-ai-assistant.filterApplyFailed'));
      return;
    }
    if (action.summary) {
      ElMessage.success(
        $t('global-ai-assistant.filterApplied', { summary: action.summary }),
      );
    } else {
      ElMessage.success($t('global-ai-assistant.filterAppliedDefault'));
    }
  } catch (error) {
    console.warn('[FormDataList] apply assistant filters failed', error);
    ElMessage.error($t('global-ai-assistant.filterApplyFailed'));
  }
}

const listSurfaceActive = ref(true);

function shouldHandleAssistantOpenAdd(action: OpenFormAddAction) {
  if (props.assistantActive === false) return false;
  if (!listSurfaceActive.value) return false;
  if (action.form_code !== props.formCode) return false;
  if (props.selectionMode) return false;
  return true;
}

async function handleAssistantOpenAdd(action: OpenFormAddAction) {
  if (!shouldHandleAssistantOpenAdd(action)) return;
  if (!effectiveButtons.value?.showAdd && !props.onAdd) {
    ElMessage.warning($t('global-ai-assistant.openAddUnavailable'));
    return;
  }

  const hasValues = !!(action.values && Object.keys(action.values).length);
  const successMsg = hasValues
    ? $t('global-ai-assistant.openAddDonePendingFill')
    : $t('global-ai-assistant.openAddDone');

  // 新增弹窗已打开：不再重复打开，有预填则直接弹出确认
  if (showFormDialog.value && dialogMode.value === 'add' && !props.onAdd) {
    if (hasValues) {
      emitAssistantClientAction({
        client_action: 'propose_form_fill',
        form_code: action.form_code,
        values: action.values || {},
        summary: action.summary,
      });
    }
    ElMessage.success(successMsg);
    return;
  }

  if (hasValues) {
    setPendingFormFill({
      form_code: action.form_code,
      values: action.values || {},
      summary: action.summary,
    });
  } else {
    setPendingFormFill(null);
  }

  try {
    const opened = await handleAdd();
    if (!opened) {
      setPendingFormFill(null);
      ElMessage.warning($t('global-ai-assistant.openAddFailed'));
      return;
    }
    ElMessage.success(successMsg);
  } catch (error) {
    setPendingFormFill(null);
    console.warn('[FormDataList] assistant open add failed', error);
    ElMessage.error($t('global-ai-assistant.openAddFailed'));
  }
}

const unsubscribeAssistantActions = subscribeAssistantClientActions((action) => {
  if (action.client_action === 'apply_list_filters') {
    if (!shouldHandleAssistantListFilters(action)) return false;
    void applyAssistantListFilters(action);
    return true;
  }
  if (action.client_action === 'open_form_add') {
    if (!shouldHandleAssistantOpenAdd(action)) return false;
    void handleAssistantOpenAdd(action);
    return true;
  }
  return false;
});

onActivated(() => {
  listSurfaceActive.value = true;
});

onDeactivated(() => {
  listSurfaceActive.value = false;
});

onUnmounted(() => {
  listSurfaceActive.value = false;
  unsubscribeAssistantActions();
});

// 加载字段权限
async function loadFieldPermissions() {
  if (!props.formCode) return;
  try {
    fieldPermissions.value = await getFieldPermissionsApi(props.formCode);
  } catch (error) {
    console.error('加载字段权限失败:', error);
    fieldPermissions.value = {};
  }
}

// 加载表单配置（不在这里关闭 loading，由数据加载完成后关闭）
async function loadFormMeta() {
  if (!props.formCode) return;

  loading.value = true;
  try {
    formMeta.value = await getFormByCodeApi(props.formCode);
    emit('loaded', formMeta.value);
  } catch (error: any) {
    ElMessage.error(error?.message || '加载表单配置失败');
    loading.value = false; // 只在出错时关闭 loading
  }
  // 成功时不关闭 loading，等待数据加载完成
}

// 根据 dictCode 加载字典选项到 queryFieldDynamicOptions
function pushDictTask(tasks: Promise<void>[], fieldName: string, dictCode: string) {
  if (queryFieldDynamicOptions.value[fieldName]) return;
  tasks.push(
    requestClient
      .get(`/api/core/dict_item/by/dict_code/${dictCode}`)
      .then((res: any) => {
        const data = res || [];
        queryFieldDynamicOptions.value[fieldName] = data.map(
          (item: any) => ({ label: item.label, value: item.value }),
        );
      })
      .catch(() => {}),
  );
}

// 根据 formCode 加载表单数据选项到 queryFieldDynamicOptions（扁平列表）
function pushFormDataTask(
  tasks: Promise<void>[],
  fieldName: string,
  formCode: string,
  valueField: string,
  labelSource: string | Record<string, any>,
) {
  if (queryFieldDynamicOptions.value[fieldName]) return;
  tasks.push(
    requestClient
      .get(`/api/online_dev/form-data/${formCode}/list`, {
        params: { page: 1, pageSize: 9999 },
      })
      .then((res: any) => {
        const items = res?.items || [];
        queryFieldDynamicOptions.value[fieldName] = items.map(
          (item: any) => ({
            label:
              typeof labelSource === 'string'
                ? (item[labelSource] ?? item.name ?? '')
                : formatFormDataRecordLabel(
                    item,
                    labelSource,
                    item.name ?? '',
                  ),
            value: item[valueField] ?? item.id ?? '',
          }),
        );
      })
      .catch(() => {}),
  );
}

// 根据外部数据源 code 加载选项
function pushDataSourceTask(
  tasks: Promise<void>[],
  fieldName: string,
  dataSourceCode: string,
  labelField: string,
  valueField: string,
) {
  if (queryFieldDynamicOptions.value[fieldName]) return;
  tasks.push(
    executeDataSourceGetApi(dataSourceCode)
      .then((response: any) => {
        const data = Array.isArray(response)
          ? response
          : response?.list || response?.data || [];
        queryFieldDynamicOptions.value[fieldName] = (
          Array.isArray(data) ? data : []
        ).map((item: any) => {
          if (item?.label !== undefined && item?.value !== undefined) {
            return { label: item.label, value: item.value };
          }
          return {
            label: item[labelField] ?? '',
            value: item[valueField] ?? '',
          };
        });
      })
      .catch(() => {}),
  );
}

// 将扁平数据构建为树形结构（用于级联组件）
function buildTreeOptions(
  flatItems: any[],
  valueField: string,
  labelSource: string | Record<string, any>,
  parentField: string,
): any[] {
  function build(parentId: any): any[] {
    return flatItems
      .filter((item: any) => {
        const pv = item[parentField];
        if (parentId === null) {
          return pv === null || pv === undefined || pv === '' || pv === 0;
        }
        return String(pv) === String(parentId);
      })
      .map((item: any) => {
        const children = build(item[valueField]);
        const node: any = {
          label:
            typeof labelSource === 'string'
              ? (item[labelSource] ?? '')
              : formatFormDataRecordLabel(item, labelSource, ''),
          value: item[valueField] ?? '',
        };
        if (children.length > 0) {
          node.children = children;
        }
        return node;
      })
      .filter((node: any) => node.value !== '' && node.value !== null && node.value !== undefined);
  }
  return build(null);
}

// 根据 formCode 加载级联树形选项到 queryFieldDynamicOptions
function pushCascaderFormDataTask(
  tasks: Promise<void>[],
  fieldName: string,
  formCode: string,
  valueField: string,
  labelSource: string | Record<string, any>,
  parentField: string,
) {
  if (queryFieldDynamicOptions.value[fieldName]) return;
  tasks.push(
    requestClient
      .get(`/api/online_dev/form-data/${formCode}/list`, {
        params: { page: 1, pageSize: 9999 },
      })
      .then((res: any) => {
        const items = res?.items || [];
        queryFieldDynamicOptions.value[fieldName] = buildTreeOptions(
          items, valueField, labelSource, parentField,
        );
      })
      .catch(() => {}),
  );
}

/** 是否按选项逐项配置 Tag 样式（静态 / 字典 / 开关） */
function supportsPerOptionTagConfig(col: {
  originalComponent?: string;
  dataSourceType?: string;
  dictCode?: string;
}): boolean {
  if (col.originalComponent === 'switch') return true;
  const ds = col.dataSourceType || 'static';
  if (ds === 'formData' || ds === 'dataSource') return false;
  if (ds === 'dict') return !!col.dictCode;
  return ds === 'static' || !ds;
}

function resolveColumnDataSourceMeta(col: any): {
  dataSourceType?: string;
  dictCode?: string;
} {
  const ds = col.dataSourceType
    ? { dataSourceType: col.dataSourceType, dictCode: col.dictCode }
    : null;
  if (ds?.dataSourceType) return ds;
  const fromForm = getFieldDataSource(col.field);
  if (fromForm?.type) {
    return {
      dataSourceType: fromForm.type,
      dictCode: fromForm.dictCode,
    };
  }
  return { dataSourceType: col.dataSourceType, dictCode: col.dictCode };
}

/** 合并动态选项与列表配置中的 tagType（字典列筛选时会加载动态 options） */
function buildEffectiveTagOptions(
  field: string,
  colOptions?: Array<{ label: string; value: any; tagType?: string }>,
): any[] {
  const dynamic = queryFieldDynamicOptions.value[field];
  if (!colOptions?.length) return dynamic || [];
  if (!dynamic?.length) return colOptions;
  const tagByValue = new Map(
    colOptions.map((o) => [String(o.value), o.tagType || '']),
  );
  return dynamic.map((o) => ({
    label: o.label,
    value: o.value,
    tagType: tagByValue.get(String(o.value)) ?? o.tagType ?? '',
  }));
}

/** 动态数据源：仅用 displayValue 渲染默认样式 Tag */
function renderPlainTags(displayValue: any, col?: any) {
  const { effect, round } = resolveTagElProps(col);
  if (displayValue === null || displayValue === undefined || displayValue === '') {
    return '-';
  }
  const labels = (Array.isArray(displayValue) ? displayValue : [displayValue])
    .map((v) => String(v ?? ''))
    .filter((s) => s !== '');
  if (labels.length === 0) return '-';
  if (labels.length === 1) {
    return h(ElTag, { size: 'small', effect, round }, () => labels[0]);
  }
  return h(
    'div',
    { class: 'flex flex-wrap gap-1' },
    labels.map((label, idx) =>
      h(ElTag, { key: idx, size: 'small', effect, round }, () => label),
    ),
  );
}

function getCardFieldTagElProps(fieldConfig: any) {
  return resolveTagElProps(getMergedCardFieldConfig(fieldConfig));
}

// 从 form_config.items 中获取指定字段的 dataSource 配置
function getFieldDataSource(fieldName: string): any {
  const formItems = formMeta.value?.form_config?.items || [];
  if (formItems.length === 0) return null;
  const fieldDsMap = extractFieldDataSourceMap(formItems);
  return fieldDsMap[fieldName]?.dataSource || null;
}

// 加载查询字段和列过滤中配置了字典 / 表单数据源的动态选项
async function loadQueryFieldOptions() {
  const queryFields = sourceListConfig.value?.queryFields || [];
  const tasks: Promise<void>[] = [];
  const selectLikeTypes = new Set(['select', 'radio', 'checkbox', 'transfer', 'cascader', 'tree-select']);
  const scheduled = new Set<string>();
  const formItems = formMeta.value?.form_config?.items || [];
  const fieldDsMap =
    formItems.length > 0 ? extractFieldDataSourceMap(formItems) : {};

  const allFilterFields = [
    ...queryFields,
    ...(sourceListConfig.value?.sidebarFilterFields || []),
  ].map((f) => enrichFilterFieldFromFormConfig(f, formItems));

  // 1. 查询字段 + 侧栏筛选字段
  for (const field of allFilterFields) {
    const comp = field.originalComponent || field.component;
    if (!selectLikeTypes.has(comp)) continue;

    const meta = resolveFilterFieldSourceMeta(field, fieldDsMap);

    if (meta.dataSourceType === 'dict' && meta.dictCode) {
      pushDictTask(tasks, field.field, meta.dictCode);
      scheduled.add(field.field);
    } else if (meta.dataSourceType === 'formData' && meta.formCode) {
      if (['cascader', 'tree-select'].includes(comp)) {
        const ds = getFieldDataSource(field.field);
        const parentField = ds?.formParentField || 'parent_id';
        pushCascaderFormDataTask(
          tasks,
          field.field,
          meta.formCode,
          meta.valueField,
          meta.labelSource || meta.labelField,
          parentField,
        );
      } else {
        pushFormDataTask(
          tasks,
          field.field,
          meta.formCode,
          meta.valueField,
          meta.labelSource || meta.labelField,
        );
      }
      scheduled.add(field.field);
    } else if (meta.dataSourceType === 'dataSource' && meta.dataSourceCode) {
      pushDataSourceTask(
        tasks,
        field.field,
        meta.dataSourceCode,
        meta.labelField,
        meta.valueField,
      );
      scheduled.add(field.field);
    }
  }

  // 2. 列过滤：从 form_config 中获取组件的 dataSource 配置
  const columns = sourceListConfig.value?.columns || [];

  for (const col of columns) {
    if (scheduled.has(col.field)) continue;

    const entry = fieldDsMap[col.field];
    const ds =
      entry?.dataSource ||
      (col.dataSourceType === 'dict' && col.dictCode
        ? { type: 'dict', dictCode: col.dictCode }
        : col.dataSourceType === 'formData' && col.formCode
          ? {
              type: 'formData',
              formCode: col.formCode,
              formValueField: col.valueField,
              formLabelField: col.labelField,
              formLabelFields: col.labelFields,
              formLabelSeparator: col.labelSeparator,
            }
          : null);
    const compType = entry?.componentType || col.originalComponent;

    // 字典列开启 Tag 时也预加载选项（合并列表配置中的 tagType）
    if (
      col.showAsTag &&
      (col.dataSourceType === 'dict' || ds?.type === 'dict') &&
      (col.dictCode || ds?.dictCode)
    ) {
      pushDictTask(tasks, col.field, col.dictCode || ds.dictCode);
      scheduled.add(col.field);
      continue;
    }

    if (!col.filterable) continue;
    if (!ds) continue;

    if (ds.type === 'dict' && ds.dictCode) {
      pushDictTask(tasks, col.field, ds.dictCode);
      scheduled.add(col.field);
    } else if (ds.type === 'formData' && ds.formCode) {
      if (['cascader', 'tree-select'].includes(compType)) {
        const parentField = ds.formParentField || 'parent_id';
        pushCascaderFormDataTask(
          tasks,
          col.field,
          ds.formCode,
          ds.formValueField || 'id',
          ds,
          parentField,
        );
      } else {
        const valueField = ds.formValueField || ds.valueField || 'id';
        pushFormDataTask(tasks, col.field, ds.formCode, valueField, ds);
      }
      scheduled.add(col.field);
    } else if (ds.type === 'dataSource' && ds.dataSourceCode) {
      pushDataSourceTask(
        tasks,
        col.field,
        ds.dataSourceCode,
        ds.labelField || ds.formLabelField || 'label',
        ds.valueField || ds.formValueField || 'value',
      );
      scheduled.add(col.field);
    }
  }

  if (tasks.length > 0) {
    await Promise.all(tasks);
  }
}

// 格式化值
function formatValue(value: any, col: any) {
  if (value === null || value === undefined || value === '') return '-';

  let formatted = value;

  switch (col.formatter) {
    case 'date': {
      formatted = dayjs(value).format(col.formatPattern || 'YYYY-MM-DD');
      break;
    }
    case 'datetime': {
      formatted = dayjs(value).format(
        col.formatPattern || 'YYYY-MM-DD HH:mm:ss',
      );
      break;
    }
    case 'money': {
      formatted = Number(value).toLocaleString('zh-CN', {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2,
      });
      break;
    }
    case 'number': {
      formatted = Number(value).toLocaleString();
      break;
    }
    case 'percent': {
      formatted = `${Number(value).toFixed(2)}%`;
      break;
    }
  }

  if (col.prefix) formatted = `${col.prefix}${formatted}`;
  if (col.suffix) formatted = `${formatted}${col.suffix}`;

  return formatted;
}

function parseWidth(width: any) {
  if (!width || width === 'auto') return undefined;
  const num = Number(width);
  return isNaN(num) ? undefined : num;
}

function isOptionValueMatched(val: any, options: any[]): boolean {
  if (!options?.length) return false;
  const trimmedVal = typeof val === 'string' ? val.trim() : val;
  return options.some((opt: any) => {
    const optValue =
      typeof opt.value === 'string' ? opt.value.trim() : opt.value;
    return (
      optValue === trimmedVal || String(optValue) === String(trimmedVal)
    );
  });
}

function getOptionDisplay(
  value: any,
  options: any[],
  isMultiple = false,
): { label: string; type: string | undefined }[] {
  if (!options || options.length === 0) return [];

  const values = isMultiple
    ? parseListLikeRawValue(value)
    : Array.isArray(value)
      ? value
      : [value];

  return values.map((val) => {
    const trimmedVal = typeof val === 'string' ? val.trim() : val;
    const option = options.find((opt: any) => {
      const optValue =
        typeof opt.value === 'string' ? opt.value.trim() : opt.value;
      return (
        optValue === trimmedVal ||
        String(optValue) === String(trimmedVal)
      );
    });

    if (!option) {
      return { label: String(trimmedVal), type: undefined };
    }
    return {
      label: option.label as string,
      type: option.tagType || undefined,
    };
  });
}

// 图片预览状态
const previewImages = ref<string[]>([]);
const showImageViewer = ref(false);
const imageUrlCache = ref<Map<string, string>>(new Map());

// 获取文件ID数组
function getFileIds(value: any): string[] {
  return parseListLikeValue(value);
}

/** 图片选择器、手写签名、OCR 等以文件 ID 存储的图片类组件 */
function isFileImageComponent(componentType?: string): boolean {
  return ['image-selector', 'signature-pad', 'ai-image-ocr', 'image-compress-upload'].includes(
    componentType || '',
  );
}

/** 卡片字段是否为图片类组件 */
function isCardFileImageField(fieldConfig: any): boolean {
  if (!fieldConfig?.field) return false;
  const mergedConfig = getMergedCardFieldConfig(fieldConfig);
  const metaComponent = resolveListCardFieldMeta(fieldConfig.field)?.component;
  return isFileImageComponent(
    mergedConfig.originalComponent ||
      mergedConfig.component ||
      fieldConfig.component ||
      metaComponent,
  );
}

/** 获取卡片图片类字段的原始值（文件 ID） */
function getCardFileImageRawValue(item: any, fieldConfig: any): any {
  if (!fieldConfig?.field) return null;
  const mergedConfig = getMergedCardFieldConfig(fieldConfig);
  return item[mergedConfig.field];
}

function getListFormFileContext(rowData?: Record<string, any>): FormFileContext | undefined {
  if (!props.formCode || !rowData) return undefined;
  const pk = getRowPk(rowData, pkField.value);
  if (pk == null || pk === '') return undefined;
  return { formCode: props.formCode, pk: String(pk) };
}

async function resolveListFileUrl(
  fileId: string,
  rowData?: Record<string, any>,
) {
  const ctx = getListFormFileContext(rowData);
  if (!ctx) return getFileUrl(fileId);
  // 列表只读：有表单上下文时不回退 ACL，避免 403 时双倍打接口并掩盖鉴权问题
  return getFileUrl(fileId, 3600, ctx);
}

// 渲染图片单元格
function renderImageCell(value: any, col: any, rowData?: Record<string, any>) {
  const fileIds = getFileIds(value);
  if (fileIds.length === 0) return '-';

  const align = col?.align || 'left';
  const justifyMap: Record<string, string> = {
    left: 'flex-start',
    center: 'center',
    right: 'flex-end',
  };
  const justify = justifyMap[align] || 'flex-start';
  const ctx = getListFormFileContext(rowData);
  const cachePrefix = ctx ? `${ctx.formCode}:${ctx.pk}:` : '';

  const firstId = fileIds[0];
  const firstCacheKey = firstId ? `${cachePrefix}${firstId}` : '';
  // 必须用 has：失败时缓存 ''，truthy 判断会当成未命中而无限重试
  const hasCached =
    !!firstCacheKey && imageUrlCache.value.has(firstCacheKey);
  const cachedUrl = hasCached
    ? imageUrlCache.value.get(firstCacheKey)
    : undefined;

  // 如果没有缓存，异步加载
  if (!hasCached && firstId && firstCacheKey) {
    resolveListFileUrl(firstId, rowData).then((url) => {
      const next = new Map(imageUrlCache.value);
      next.set(firstCacheKey, url || '');
      imageUrlCache.value = next;
    });
  }

  const handlePreview = async () => {
    // 加载所有图片URL
    const urls = await Promise.all(
      fileIds.map(async (id) => {
        const cacheKey = `${cachePrefix}${id}`;
        if (imageUrlCache.value.has(cacheKey)) {
          return imageUrlCache.value.get(cacheKey) || '';
        }
        const url = await resolveListFileUrl(id, rowData);
        const next = new Map(imageUrlCache.value);
        next.set(cacheKey, url || '');
        imageUrlCache.value = next;
        return url || '';
      }),
    );
    previewImages.value = urls.filter(Boolean);
    showImageViewer.value = true;
  };

  // 已缓存且有 URL → 图片；已缓存但空 → 静态占位；未缓存 → loading
  const imageNode = cachedUrl
    ? h(ElImage, {
        src: cachedUrl,
        fit: 'cover',
        style: {
          width: '32px',
          height: '32px',
          cursor: 'pointer',
          borderRadius: '4px',
        },
        previewSrcList: [],
        onClick: handlePreview,
      })
    : h('div', {
        class: 'flex items-center justify-center',
        style: {
          width: '32px',
          height: '32px',
          borderRadius: '4px',
          backgroundColor: 'var(--el-fill-color-light)',
          ...(hasCached
            ? {}
            : { animation: 'el-skeleton-loading 1.4s ease infinite' }),
        },
      });

  return h(
    'div',
    {
      class: 'flex items-center gap-1',
      style: { justifyContent: justify },
    },
    [
      imageNode,
      fileIds.length > 1
        ? h(
            ElTooltip,
            { content: `共 ${fileIds.length} 张图片`, placement: 'top' },
            () =>
              h(
                'span',
                { class: 'text-xs text-gray-400' },
                `+${fileIds.length - 1}`,
              ),
          )
        : null,
    ].filter(Boolean),
  );
}

// 渲染文件单元格
function renderFileCell(value: any, _col: any, rowData?: Record<string, any>) {
  const fileIds = getFileIds(value);
  if (fileIds.length === 0) return '-';

  const ctx = getListFormFileContext(rowData);
  return h(FileListCell, {
    fileIds,
    formCode: ctx?.formCode,
    recordPk: ctx?.pk,
  });
}

function resolveListCellDisplayValue(
  rowData: Record<string, any>,
  cellData: any,
  col: any,
) {
  let displayValue = cellData;
  if (col.displayField && rowData[col.displayField] !== undefined) {
    displayValue = rowData[col.displayField];
  } else if (rowData[`${col.field}_label`] !== undefined) {
    displayValue = rowData[`${col.field}_label`];
  } else if (rowData[`${col.field}_name`] !== undefined) {
    displayValue = rowData[`${col.field}_name`];
  }
  return displayValue;
}

function resolveListCellCopyText(
  rowData: Record<string, any>,
  cellData: any,
  col: any,
): string {
  const displayValue = resolveListCellDisplayValue(rowData, cellData, col);
  if (displayValue == null || displayValue === '') return '';
  if (Array.isArray(displayValue)) {
    return displayValue
      .map((item) => String(item ?? ''))
      .filter(Boolean)
      .join(', ');
  }
  const formatted = formatValue(displayValue, col);
  if (formatted && formatted !== '-') return formatted;
  return String(displayValue);
}

async function handleCopyListCellText(text: string) {
  const value = String(text ?? '').trim();
  if (!value) {
    ElMessage.warning($t('common.jsonEditor.noContent'));
    return;
  }
  const copied = await copyTextToClipboard(value);
  if (copied) {
    ElMessage.success($t('form-manager.copySuccess'));
    return;
  }
  ElMessage.error($t('form-manager.views.formDesigner.shareLinkCopyFailed'));
}

function wrapCopyableListCell(content: any, copyText: string) {
  return h(
    'div',
    { class: 'group/copy-cell flex min-w-0 items-center gap-1' },
    [
      h('div', { class: 'min-w-0 flex-1' }, [content]),
      h(
        ElTooltip,
        { content: $t('common.copy'), placement: 'top' },
        {
          default: () =>
            h(
              ElButton,
              {
                link: true,
                size: 'small',
                class:
                  'copy-cell-action shrink-0 opacity-70 transition-opacity hover:opacity-100 md:opacity-0 md:group-hover/copy-cell:opacity-100',
                onClick: (event: MouseEvent) => {
                  event.stopPropagation();
                  void handleCopyListCellText(copyText);
                },
              },
              {
                default: () => h(Copy, { class: 'size-3.5' }),
              },
            ),
        },
      ),
    ],
  );
}

function withCopyableCellRenderer(
  col: any,
  inner: (params: { cellData: any; rowData: any }) => any,
) {
  return (params: { cellData: any; rowData: any }) => {
    const content = inner(params);
    if (!col.copyable) return content;
    const copyText = resolveListCellCopyText(
      params.rowData,
      params.cellData,
      col,
    );
    if (!copyText) return content;
    return wrapCopyableListCell(content, copyText);
  };
}

// 构建单个叶子列（zq-table 列配置）
function wrapCellDataSourcePopover(
  col: any,
  rowData: Record<string, any>,
  content: any,
) {
  const popover = col.cellPopover;
  if (!popover?.enabled || !popover?.dataSourceCode) {
    return content;
  }
  return h(
    ListCellDataSourcePopover,
    {
      rowData: rowData || {},
      config: popover,
    },
    {
      default: () => content,
    },
  );
}

function buildLeafColumn(col: any) {
  const width = parseWidth(col.width);
  const minWidth = parseWidth(col.minWidth);

  const sortableValue = col.sortable
    ? col.sortType === 'backend'
      ? 'custom'
      : true
    : false;

  return {
    key: col.field,
    dataKey: col.field,
    title: col.label,
    prop: col.field,
    width,
    minWidth: minWidth || (width ? undefined : 120),
    sortable: sortableValue,
    filterable: col.filterable ?? false,
    filterMultiple: col.filterMultiple ?? true,
    filterQueryType: col.filterQueryType || 'range',
    filterShowTime: col.filterShowTime ?? false,
    options: buildEffectiveTagOptions(col.field, col.options),
    dataSourceType: col.dataSourceType,
    dictCode: col.dictCode,
    dataSourceCode: col.dataSourceCode,
    showAsTag: col.showAsTag,
    tagEffect: col.tagEffect,
    tagRound: col.tagRound,
    copyable: !!col.copyable,
    originalComponent: col.originalComponent,
    cascaderProps: ['cascader', 'tree-select'].includes(col.originalComponent)
      ? {
          emitPath: col.props?.emitPath ?? false,
          checkStrictly: col.props?.checkStrictly ?? true,
          multiple: col.props?.multiple ?? false,
        }
      : undefined,
    formCode: col.formCode,
    formSelectorValueField: col.valueField || 'id',
    formSelectorLabelField: col.labelField || 'name',
    formSelectorLabelFields: col.labelFields,
    formSelectorLabelSeparator: col.labelSeparator || '-',
    tableSelectorDataSourceType: col.dataSourceType,
    tableSelectorDictCode: col.dictCode,
    tableSelectorDataSourceCode: col.dataSourceCode,
    tableSelectorColumns: col.columns,
    tableSelectorSearchFields: col.searchFields,
    cellPopover: col.cellPopover,
    fixed: col.fixed,
    align: col.align || 'left',
    headerAlign: col.align || 'left',
    resizable: col.resizable ?? true,
    cellRenderer: withCopyableCellRenderer(col, ({ cellData: rawCellData, rowData }: any) => {
      // 本地补丁 §074：多值字段库里是 JSON 数组字符串，先归一再进入渲染
      const cellData =
        typeof rawCellData === 'string' && rawCellData.trim().startsWith('[')
          ? parseListLikeValue(rawCellData)
          : rawCellData;
      const rendered = (() => {
      let displayValue = cellData;
      if (col.displayField && rowData[col.displayField] !== undefined) {
        displayValue = rowData[col.displayField];
      } else if (rowData[`${col.field}_label`] !== undefined) {
        displayValue = rowData[`${col.field}_label`];
      } else if (rowData[`${col.field}_name`] !== undefined) {
        displayValue = rowData[`${col.field}_name`];
      }

      if (
        col.showAsAvatar &&
        (col.originalComponent === 'user-select' ||
          col.originalComponent === 'user-selector') &&
        cellData
      ) {
        const userIds = Array.isArray(cellData) ? cellData : [cellData];
        const userNames = displayValue
          ? Array.isArray(displayValue)
            ? displayValue
            : [displayValue]
          : [];

        if (userIds.length === 0) {
          return '-';
        }

        return h(
          'div',
          { class: 'flex flex-wrap items-center gap-2' },
          userIds.map((userId: string, idx: number) =>
            h('div', { key: userId, class: 'flex items-center gap-1' }, [
              h(UserAvatar, {
                userId,
                name: userNames[idx] || undefined,
                size: 24,
                fontSize: 10,
                shadow: false,
                showPopover: true,
                autoLoad: true,
              }),
              userNames[idx]
                ? h('span', { class: 'text-sm' }, userNames[idx])
                : null,
            ]),
          ),
        );
      }

      if (isFileImageComponent(col.originalComponent) && cellData) {
        return renderImageCell(cellData, col, rowData);
      }

      if (col.originalComponent === 'code-editor' && displayValue != null && displayValue !== '') {
        const text = String(displayValue);
        return h(
          'div',
          {
            class: 'truncate font-mono text-xs w-full',
            title: text,
          },
          text,
        );
      }

      if (
        col.originalComponent === 'json-visual-editor' &&
        displayValue != null &&
        displayValue !== ''
      ) {
        let text = '';
        try {
          text =
            typeof displayValue === 'string'
              ? displayValue
              : JSON.stringify(displayValue);
        } catch {
          text = String(displayValue);
        }
        return h(
          'div',
          {
            class: 'truncate font-mono text-xs w-full',
            title: text,
          },
          text,
        );
      }

      if (col.originalComponent === 'file-selector' && displayValue) {
        return renderFileCell(displayValue, col, rowData);
      }

      if (
        col.originalComponent === 'form-selector' &&
        col.formCode &&
        cellData
      ) {
        return h(
          'span',
          {
            class:
              'inline-flex items-center gap-1 px-2 py-1 text-xs rounded-md bg-primary/10 text-primary hover:bg-primary/20 cursor-pointer transition-colors',
            onClick: (e: Event) => {
              e.stopPropagation();
              handleFormSelectorClick(col.formCode, cellData);
            },
          },
          [
            h(Link, { class: 'w-3 h-3 flex-shrink-0' }),
            displayValue || cellData,
          ],
        );
      }

      if (
        col.showAsTag &&
        cellData !== null &&
        cellData !== undefined &&
        cellData !== ''
      ) {
        const tagElProps = resolveTagElProps(col);
        const dsMeta = resolveColumnDataSourceMeta(col);
        const perOptionTag = supportsPerOptionTagConfig({
          originalComponent: col.originalComponent,
          ...dsMeta,
        });
        const effectiveOptions = buildEffectiveTagOptions(
          col.field,
          col.options,
        );

        if (perOptionTag && effectiveOptions?.length) {
          const rawValues = parseListLikeRawValue(cellData);
          const isMultiple =
            Array.isArray(cellData) ||
            (typeof cellData === 'string' &&
              cellData.trim().startsWith('[')) ||
            col.multiple === true ||
            col.props?.multiple === true ||
            rawValues.length > 1;
          const displays = getOptionDisplay(
            isMultiple ? rawValues : cellData,
            effectiveOptions,
            isMultiple,
          );

          const compareValues = isMultiple
            ? rawValues
            : cellData === null || cellData === undefined || cellData === ''
              ? []
              : [cellData];
          const allUnmatched =
            compareValues.length > 0 &&
            compareValues.every(
              (v) => !isOptionValueMatched(v, effectiveOptions),
            );
          if (
            allUnmatched &&
            displayValue != null &&
            displayValue !== '' &&
            displayValue !== cellData
          ) {
            return renderPlainTags(displayValue, col);
          }

          if (displays.length === 0) {
            return '-';
          }

          if (displays.length > 1) {
            return h(
              'div',
              { class: 'flex flex-wrap gap-1' },
              displays.map((item, idx) =>
                h(
                  ElTag,
                  {
                    key: idx,
                    type: item.type as any,
                    size: 'small',
                    effect: tagElProps.effect,
                    round: tagElProps.round,
                  },
                  () => item.label,
                ),
              ),
            );
          }

          const firstDisplay = displays[0]!;
          return h(
            ElTag,
            {
              type: firstDisplay.type as any,
              size: 'small',
              effect: tagElProps.effect,
              round: tagElProps.round,
            },
            () => firstDisplay.label,
          );
        }

        return renderPlainTags(displayValue, col);
      }

      const content = formatValue(displayValue, col);

      if (col.showOverflowTooltip || col.ellipsis) {
        return h(
          'div',
          {
            class: `truncate ${col.ellipsis ? 'w-full' : ''}`,
            title: col.showOverflowTooltip ? content : undefined,
          },
          content,
        );
      }
      return content;
      })();

      return wrapCellDataSourcePopover(col, rowData, rendered);
    }),
  };
}

function isColumnVisibleByPermission(col: any) {
  const perm = fieldPermissions.value[col.field];
  const permType = perm?.permission_type || perm?.permission;
  return permType !== 'hidden';
}

function buildTableColumnsFromConfig(nodes: any[]): any[] {
  const filtered = filterListColumnTree(nodes, isColumnVisibleByPermission);

  return filtered
    .map((node) => {
      if (isListColumnGroup(node)) {
        const children = buildTableColumnsFromConfig(node.children);
        if (!children.length) return null;
        return {
          key: node.id,
          label: node.label,
          headerAlign: node.headerAlign || node.align || 'center',
          align: node.align || 'center',
          children,
        };
      }
      return buildLeafColumn(node);
    })
    .filter(Boolean) as any[];
}

// 根据当前 View 的 list 配置生成表格列（支持多级表头）
const tableColumns = computed(() => {
  if (!sourceListConfig.value?.columns) return [];

  const columns = buildTableColumnsFromConfig(
    sourceListConfig.value.columns,
  );

  // 选择模式下添加选择列和序号列
  if (props.selectionMode) {
    const valueField = effectiveSelectionValueField.value;

    // 添加序号列（在选择列之后）
    columns.unshift({
      key: '_index',
      dataKey: '_index',
      title: '#',
      width: 60,
      fixed: 'left',
      align: 'center',
      cellRenderer: ({ rowIndex }: any) => {
        return h('span', {}, rowIndex + 1);
      },
    });

    // 添加选择列（在最前面）
    columns.unshift({
      key: '_selection',
      dataKey: '_selection',
      title: '',
      width: 50,
      fixed: 'left',
      align: 'center',
      // 多选模式下添加表头全选 checkbox
      headerCellRenderer: props.selectionMultiple
        ? () => {
            const allData = gridApi.tableData.value || [];
            const selectableData = allData.filter((row: any) =>
              isSelectionRowSelectable(row),
            );
            const allSelected =
              selectableData.length > 0 &&
              selectableData.every((row: any) =>
                props.selectedValues?.has(String(row[valueField])),
              );
            const someSelected =
              selectableData.some((row: any) =>
                props.selectedValues?.has(String(row[valueField])),
              ) && !allSelected;

            return h(ElCheckbox, {
              modelValue: allSelected,
              indeterminate: someSelected,
              disabled: selectableData.length === 0,
              onChange: () => emit('select-all', selectableData),
            });
          }
        : undefined,
      cellRenderer: ({ rowData }: any) => {
        const value = String(rowData[valueField]);
        const isSelected = props.selectedValues?.has(value) ?? false;
        const selectable = isSelectionRowSelectable(rowData);

        if (props.selectionMultiple) {
          // 多选模式：显示 checkbox
          return h(ElCheckbox, {
            modelValue: isSelected,
            disabled: !selectable,
            onChange: () => {
              if (selectable) emit('row-select', rowData);
            },
          });
        } else {
          // 单选模式：显示 radio
          return h(ElRadio, {
            modelValue: isSelected,
            value: true,
            disabled: !selectable,
            onChange: () => {
              if (selectable) emit('row-select', rowData);
            },
          });
        }
      },
    });
  }

  if (showWorkflowStatusColumn.value) {
    columns.push({
      key: '_workflow_status',
      dataKey: '_workflow',
      title: $t('form-manager.listDesign.workflowStatusColumn'),
      width: 150,
      minWidth: 120,
      align: 'center',
      cellRenderer: ({ rowData }: any) => {
        const wf = rowData?._workflow;
        const status = wf?.status || 'none';
        const label = getWorkflowStatusLabel(status);
        return h(
          'div',
          {
            class: 'flex cursor-pointer items-center justify-center',
            onClick: (e: Event) => {
              e.stopPropagation();
              handleApprovalDetail(rowData);
            },
          },
          [
            h(
              ElTag,
              {
                type: getWorkflowStatusTagType(status),
                size: 'small',
              },
              () => label,
            ),
          ],
        );
      },
    });
  }

  const showActions =
    effectiveButtons.value.showView ||
    effectiveButtons.value.showEdit ||
    effectiveButtons.value.showDelete ||
    effectiveButtons.value.showApprovalDetail;
  // 选择模式下不显示操作列
  if (showActions && !props.selectionMode) {
    // 动态计算操作列宽度：基础按钮（查看/编辑/删除/审批详情）+ 子表按钮 + 自定义行按钮
    let actionBtnCount = 0;
    if (effectiveButtons.value.showView) actionBtnCount++;
    if (effectiveButtons.value.showEdit) actionBtnCount++;
    if (effectiveButtons.value.showDelete) actionBtnCount++;
    if (effectiveButtons.value.showApprovalDetail) actionBtnCount++;
    actionBtnCount += listConfig.value.subTableButtons?.length || 0;
    actionBtnCount +=
      listConfig.value.customButtons?.filter(
        (btn: any) => btn.position === 'row',
      )?.length || 0;
    // 每个按钮约 70px，最小 120px
    const actionWidth = Math.max(120, actionBtnCount * 70 + 16);
    columns.push({
      key: 'actions',
      dataKey: 'actions',
      title: $t('common.operation'),
      width: actionWidth,
      minWidth: actionWidth,
      fixed: 'right',
      align: 'center',
    });
  }

  return columns;
});

const QUERY_WIDTH_CLASS_MAP: Record<number, string> = {
  3: 'col-span-1',
  4: 'col-span-2',
  6: 'col-span-3',
  8: 'col-span-4',
  12: 'col-span-6',
  24: 'col-span-12',
};

function getQueryFieldClass(width?: number) {
  if (!width) return QUERY_WIDTH_CLASS_MAP[6]!;
  return QUERY_WIDTH_CLASS_MAP[width] || QUERY_WIDTH_CLASS_MAP[6]!;
}

// 根据 list_config 生成查询表单配置（分栏+右侧顶部搜索等同 Table 顶部查询）
const formSchema = computed(() => {
  const queryFields = sourceListConfig.value?.queryFields || [];
  if (!queryFields.length) return [];

  const items = formMeta.value?.form_config?.items || [];

  return queryFields
    .filter((rawField: any) => !rawField.hidden)
    .map((rawField: any) => {
      const field = normalizeQueryFieldForRuntime(rawField, items);
      const sourceComponent = field.originalComponent || field.component;
      const componentType = mapComponent(sourceComponent);
      const componentProps = buildComponentProps(field, componentType);

      return {
        fieldName: field.field,
        label: field.label,
        component: componentType,
        componentProps,
        defaultValue: field.defaultValue,
        formItemClass: getQueryFieldClass(field.width),
      };
    });
});

function mapComponent(type: string) {
  const map: Record<string, string> = {
    input: 'Input',
    select: 'Select',
    radio: 'Select',
    checkbox: 'Select',
    transfer: 'Select',
    cascader: 'Cascader',
    'tree-select': 'TreeSelect',
    switch: 'Select',
    date: 'DatePicker',
    'date-picker': 'DatePicker',
    time: 'TimePicker',
    'time-picker': 'TimePicker',
    'user-select': 'UserSelector',
    'user-selector': 'UserSelector',
    'dept-select': 'DeptSelector',
    'dept-selector': 'DeptSelector',
    'department-selector': 'DeptSelector',
    'post-select': 'PostSelector',
    'post-selector': 'PostSelector',
    'position-selector': 'PostSelector',
    'form-selector': 'FormSelector',
    'table-selector': 'TableSelector',
  };
  return map[type] || 'Input';
}

function buildComponentProps(
  field: any,
  componentType: string,
): Record<string, any> {
  const componentProps: Record<string, any> = {
    clearable: true,
  };

  // 选择器组件的 placeholder
  componentProps.placeholder = [
    'Cascader',
    'DeptSelector',
    'FormSelector',
    'PostSelector',
    'Select',
    'TableSelector',
    'TreeSelect',
    'UserSelector',
  ].includes(componentType)
    ? `请选择${field.label}`
    : `请输入${field.label}`;

  if (componentType === 'Select') {
    const sourceComp = field.originalComponent || field.component;
    const itemProps = field.props || {};
    // 优先使用动态加载的选项（字典 / 表单数据源）
    const dynamicOpts = queryFieldDynamicOptions.value[field.field];
    if (sourceComp === 'switch') {
      componentProps.options = field.options?.length
        ? field.options.map((opt: any) => ({
            label: opt.label,
            value: opt.value,
          }))
        : [
            { label: $t('common.yes'), value: true },
            { label: $t('common.no'), value: false },
          ];
    } else if (dynamicOpts && dynamicOpts.length > 0) {
      componentProps.options = dynamicOpts;
    } else if (field.options?.length) {
      componentProps.options = field.options.map((opt: any) => ({
        label: opt.label,
        value: opt.value,
      }));
    } else {
      // ElSelectV2 要求 options 为可迭代数组，动态选项加载前也需占位
      componentProps.options = [];
    }
    // 查询 Select 默认可搜索；表单设计 props.filterable === false 时关闭
    componentProps.filterable = isQuerySelectFilterable(field);
    if (field.multiple || itemProps.multiple) {
      componentProps.multiple = true;
      componentProps.collapseTags = true;
      componentProps.collapseTagsTooltip = true;
    } else if (sourceComp === 'checkbox' || sourceComp === 'transfer') {
      componentProps.multiple = true;
      componentProps.collapseTags = true;
      componentProps.collapseTagsTooltip = true;
    }
  }

  if (componentType === 'Cascader') {
    const dynamicOpts = queryFieldDynamicOptions.value[field.field];
    if (dynamicOpts && dynamicOpts.length > 0) {
      componentProps.options = dynamicOpts;
    } else if (field.options?.length) {
      componentProps.options = field.options;
    } else {
      componentProps.options = [];
    }
    componentProps.filterable = true;
    componentProps.clearable = true;

    // 从原始组件 props 中读取级联配置（与表单 PreviewItem 中 cascaderElProps 保持一致）
    const itemProps = field.props || {};
    const cascaderConfig: Record<string, any> = {};
    if (itemProps.expandTrigger) cascaderConfig.expandTrigger = itemProps.expandTrigger;
    if (itemProps.checkStrictly) cascaderConfig.checkStrictly = itemProps.checkStrictly;
    if (itemProps.multiple !== undefined) cascaderConfig.multiple = itemProps.multiple;
    // emitPath 默认 false（只取最后一级值），与表单设计 MaterialPanel 默认值一致
    cascaderConfig.emitPath = itemProps.emitPath ?? false;
    componentProps.props = cascaderConfig;

    if (field.multiple || itemProps.multiple) {
      componentProps.collapseTags = true;
      componentProps.collapseTagsTooltip = true;
    }
  }

  if (componentType === 'TreeSelect') {
    const dynamicOpts = queryFieldDynamicOptions.value[field.field];
    if (dynamicOpts && dynamicOpts.length > 0) {
      componentProps.data = dynamicOpts;
    } else if (field.options?.length) {
      componentProps.data = field.options;
    } else {
      componentProps.data = [];
    }
    componentProps.nodeKey = 'value';
    componentProps.clearable = true;
    componentProps.renderAfterExpand = false;

    const itemProps = field.props || {};
    if (itemProps.filterable) componentProps.filterable = true;
    if (itemProps.checkStrictly) componentProps.checkStrictly = true;
    if (itemProps.checkOnClickNode) componentProps.checkOnClickNode = true;
    if (field.multiple || itemProps.multiple) {
      componentProps.multiple = true;
      componentProps.showCheckbox = true;
      componentProps.collapseTags = true;
      componentProps.collapseTagsTooltip = true;
    }
  }

  if (componentType === 'DatePicker') {
    // 检查是否显示时间（从查询字段配置中获取 showTime 属性）
    const showTime = field.showTime === true;
    // 查询类型（eq: 精确匹配, range: 范围查询）
    const queryType = field.type;

    // 根据查询类型和是否显示时间决定日期选择器类型
    if (queryType === 'range' && showTime) {
      // 范围查询 + 显示时间：使用 datetimerange
      componentProps.type = 'datetimerange';
      componentProps.format = 'YYYY-MM-DD HH:mm:ss';
      componentProps.valueFormat = 'YYYY-MM-DD HH:mm:ss';
    } else if (queryType === 'range') {
      // 范围查询：使用 daterange
      componentProps.type = 'daterange';
      componentProps.format = 'YYYY-MM-DD';
      componentProps.valueFormat = 'YYYY-MM-DD';
    } else if (queryType === 'eq' && showTime) {
      // 精确匹配 + 显示时间：使用 datetime
      componentProps.type = 'datetime';
      componentProps.format = 'YYYY-MM-DD HH:mm:ss';
      componentProps.valueFormat = 'YYYY-MM-DD HH:mm:ss';
    } else if (queryType === 'eq') {
      // 精确匹配：使用 date
      componentProps.type = 'date';
      componentProps.format = 'YYYY-MM-DD';
      componentProps.valueFormat = 'YYYY-MM-DD';
    } else {
      // 默认：使用 daterange（兼容旧配置）
      componentProps.type = 'daterange';
      componentProps.format = 'YYYY-MM-DD';
      componentProps.valueFormat = 'YYYY-MM-DD';
    }

    // 范围选择器的占位符
    if (
      componentProps.type === 'daterange' ||
      componentProps.type === 'datetimerange'
    ) {
      componentProps.startPlaceholder = '开始日期';
      componentProps.endPlaceholder = '结束日期';
      componentProps.rangeSeparator = '-';
    }
  }

  if (componentType === 'TimePicker') {
    componentProps.format = field.props?.format || 'HH:mm:ss';
    componentProps.valueFormat = field.props?.valueFormat || 'HH:mm:ss';
  }

  // 用户/部门/岗位选择器组件
  if (
    ['DeptSelector', 'PostSelector', 'UserSelector'].includes(componentType)
  ) {
    componentProps.multiple = true;
  }

  // 表单选择器组件
  if (componentType === 'FormSelector') {
    componentProps.formCode = field.formCode || '';
    componentProps.valueField = field.valueField || 'id';
    componentProps.labelField = field.labelField || 'name';
    componentProps.labelFields = field.labelFields;
    componentProps.labelSeparator = field.labelSeparator || '-';
    componentProps.multiple = true;
  }

  // 表格选择器组件
  if (componentType === 'TableSelector') {
    componentProps.dataSourceType = field.dataSourceType || 'static';
    componentProps.formCode = field.formCode || '';
    componentProps.dictCode = field.dictCode || '';
    componentProps.dataSourceCode = field.dataSourceCode || '';
    componentProps.valueField = field.valueField || 'id';
    componentProps.labelField = field.labelField || 'name';
    componentProps.labelFields = field.labelFields;
    componentProps.labelSeparator = field.labelSeparator || '-';
    componentProps.columns = field.columns;
    componentProps.searchFields = field.searchFields;
    componentProps.multiple = true;
  }

  return componentProps;
}

// 获取查询/侧栏筛选字段的配置
function getQueryFieldConfig(fieldName: string) {
  // 分栏+右侧顶部：查询类型等以 queryFields 为准（93429eb 侧栏优先导致 space_* 等失效）
  const preferQueryFields =
    isSplitMode.value && showRightSearch.value;
  return getListFilterFieldConfig(
    fieldName,
    sourceListConfig.value,
    { preferQueryFields },
  );
}

/** 分栏模式：合并侧栏与右侧顶部查询（同字段右侧覆盖侧栏） */
async function getMergedSplitFilterValues(): Promise<Record<string, any>> {
  const sidebar = sidebarFilterForm.value || {};
  if (!showRightSearch.value) return sidebar;

  let topQuery: Record<string, any> = {};
  if (splitRightIsTable.value) {
    try {
      topQuery =
        gridApi.formApi && typeof gridApi.formApi.getValues === 'function'
          ? await gridApi.formApi.getValues()
          : {};
    } catch {
      topQuery = {};
    }
  } else if (splitRightIsCard.value) {
    topQuery = cardQueryForm.value || {};
  }
  return { ...sidebar, ...topQuery };
}

async function getTableFilterFormValues(): Promise<Record<string, any>> {
  if (isSplitMode.value) {
    return getMergedSplitFilterValues();
  }
  try {
    return gridApi.formApi && typeof gridApi.formApi.getValues === 'function'
      ? await gridApi.formApi.getValues()
      : {};
  } catch {
    return {};
  }
}

function handleSplitSearch() {
  resetCursorState();
  if (splitRightIsTable.value) {
    gridApi.reload();
  } else if (splitRightIsCard.value) {
    cardPagination.value.current = 1;
    cursorVirtualPage.value = 1;
    cardCursorDirection.value = 'next';
    loadCardData();
  }
}

function handleSplitReset() {
  sidebarFilterForm.value = {};
  handleSplitSearch();
}

/**
 * 构建过滤/排序/搜索查询参数（供数据查询和导出共用）
 * @param formValues 表单查询字段的值
 */
function buildFilterQueryParams(formValues?: Record<string, any>): Record<string, any> {
  const queryParams: any = {};

  // 处理初始过滤条件（用于子表单过滤）
  if (props.initialFilters) {
    Object.entries(props.initialFilters).forEach(([field, config]) => {
      if (
        config &&
        typeof config === 'object' &&
        'type' in config &&
        'value' in config
      ) {
        const { type, value } = config as { type: string; value: any };
        if (value !== undefined && value !== null && value !== '') {
          switch (type) {
            case 'eq': {
              queryParams[`${field}__eq`] = value;
              break;
            }
            case 'in': {
              queryParams[`filter_${field}`] = Array.isArray(value)
                ? value.join(',')
                : value;
              break;
            }
            case 'like': {
              queryParams[`${field}__like`] = value;
              break;
            }
            default: {
              queryParams[`${field}__${type}`] = value;
            }
          }
        }
      }
    });
  }

  if (props.sourceFilterParams) {
    Object.assign(queryParams, props.sourceFilterParams);
  }

  // 处理默认过滤条件（列表设计时配置的固定过滤）
  Object.assign(queryParams, getTableDefaultFilterParams());

  // 处理表单查询参数
  if (formValues) {
    Object.entries(formValues).forEach(([key, value]) => {
      if (value === undefined || value === null || value === '') return;

      const fieldConfig = getQueryFieldConfig(key);
      const queryType = fieldConfig?.type || 'like';

      if (queryType === 'range' && Array.isArray(value) && value.length === 2) {
        if (value[0]) queryParams[`${key}__gte`] = value[0];
        if (value[1]) queryParams[`${key}__lte`] = value[1];
      } else if (
        queryType === 'in' ||
        (Array.isArray(value) && value.length > 0)
      ) {
        queryParams[`filter_${key}`] = Array.isArray(value)
          ? value.join(',')
          : value;
      } else if (queryType === 'eq') {
        queryParams[`${key}__eq`] = value;
        if (fieldConfig?.caseSensitive === false) {
          queryParams[`${key}__case_sensitive`] = 'false';
        }
      } else if (queryType === 'like') {
        queryParams[`${key}__like`] = value;
        // 大小写敏感标志（默认敏感，仅当明确设为 false 时传递）
        if (fieldConfig?.caseSensitive === false) {
          queryParams[`${key}__case_sensitive`] = 'false';
        }
      } else if (queryType === 'space_like_and') {
        queryParams[`${key}__space_like_and`] = value;
        if (fieldConfig?.caseSensitive === false) {
          queryParams[`${key}__case_sensitive`] = 'false';
        }
      } else if (queryType === 'space_like_or') {
        queryParams[`${key}__space_like_or`] = value;
        if (fieldConfig?.caseSensitive === false) {
          queryParams[`${key}__case_sensitive`] = 'false';
        }
      } else if (queryType === 'space_eq_and') {
        queryParams[`${key}__space_eq_and`] = value;
        if (fieldConfig?.caseSensitive === false) {
          queryParams[`${key}__case_sensitive`] = 'false';
        }
      } else if (queryType === 'space_eq_or') {
        queryParams[`${key}__space_eq_or`] = value;
        if (fieldConfig?.caseSensitive === false) {
          queryParams[`${key}__case_sensitive`] = 'false';
        }
      } else {
        queryParams[key] = value;
      }
    });
  }

  // 优先使用用户点击列头触发的排序
  if (currentSort.value.field && currentSort.value.order) {
    queryParams.sortFields = currentSort.value.field;
    queryParams.sortOrders =
      currentSort.value.order === 'ascending' ? 'asc' : 'desc';
  } else {
    const defaultSort = listConfig.value.table.defaultSort;
    if (Array.isArray(defaultSort) && defaultSort.length > 0) {
      const validSorts = defaultSort.filter((s: any) => s.field);
      if (validSorts.length > 0) {
        queryParams.sortFields = validSorts.map((s: any) => s.field).join(',');
        queryParams.sortOrders = validSorts.map((s: any) => s.order).join(',');
      }
    }
  }

  // 处理过滤参数（来自列头过滤）
  const filterEntries = Object.entries(currentFilters.value);
  if (filterEntries.length > 0) {
    filterEntries.forEach(([field, values]) => {
      if (!values) return;

      const colConfig = findListColumnLeaf(
        sourceListConfig.value?.columns || [],
        field,
      );
      const isDateComponent =
        colConfig?.originalComponent &&
        [
          'date',
          'date-picker',
          'datetime',
          'datetime-picker',
          'time',
          'time-picker',
        ].includes(colConfig.originalComponent);

      if (typeof values === 'string') {
        if (isDateComponent) {
          queryParams[`${field}__eq`] = values;
        } else {
          queryParams[`filter_${field}`] = values;
        }
        return;
      }

      if (Array.isArray(values) && values.length > 0) {
        const allValuesAreDateStrings =
          values.length === 2 &&
          values.every(
            (v: any) => typeof v === 'string' && /^\d{4}-\d{2}-\d{2}/.test(v),
          );

        const isDateRange = isDateComponent || allValuesAreDateStrings;

        if (isDateRange && values.length === 2) {
          queryParams[`${field}__gte`] = values[0];
          queryParams[`${field}__lte`] = values[1];
        } else {
          queryParams[`filter_${field}`] = values.join(',');
        }
      }
    });
  }

  return queryParams;
}

// 数据查询函数
async function queryData(params: { form: any; page: any; cursor?: any }) {
  if (!props.formCode) return { items: [], total: 0 };

  if (props.sourceFiltersBlocked) {
    return { items: [], total: 0 };
  }

  // 树形表格懒加载模式：使用专门的 API 获取根节点
  if (listConfig.value.tree.enabled && listConfig.value.tree.lazy) {
    const rootNodes = await getTreeChildrenApi(props.formCode, {
      parentId: undefined, // 获取根节点
      parentField: listConfig.value.tree.parentField,
      ...getTableDefaultFilterParams(),
    });
    return {
      items: rootNodes || [],
      total: rootNodes?.length || 0,
    };
  }

  const filterForm =
    listConfig.value.listType === 'split'
      ? await getMergedSplitFilterValues()
      : params.form;

  // 构建查询参数（树形和普通模式都需要）
  const queryParams: any = {
    page: params.page.currentPage,
    pageSize: params.page.pageSize,
    ...buildFilterQueryParams(filterForm),
  };

  // 树形表格非懒加载模式：需要获取全部数据来构建树
  if (listConfig.value.tree.enabled && !listConfig.value.tree.lazy) {
    queryParams.page = 1;
    queryParams.pageSize = 9999;
  }

  // 游标分页模式（由 zq-table api 传入 cursor 参数）
  if (listConfig.value.table.useCursorPagination && !listConfig.value.tree.enabled && params.cursor) {
    const cursorParams: any = { ...queryParams };
    delete cursorParams.page;

    if (params.cursor.direction === 'next' && params.cursor.nextCursor) {
      cursorParams.cursor = params.cursor.nextCursor;
      cursorParams.cursorDirection = 'next';
    } else if (params.cursor.direction === 'prev' && params.cursor.prevCursor) {
      cursorParams.cursor = params.cursor.prevCursor;
      cursorParams.cursorDirection = 'prev';
    }

    const res = await getFormDataListCursorApi(props.formCode, cursorParams);
    return res;
  }

  const res = await getFormDataListApi(props.formCode, queryParams);

  // 树形表格非懒加载模式：构建树形结构
  if (listConfig.value.tree.enabled && !listConfig.value.tree.lazy) {
    const treeData = buildTreeData(
      res.items || [],
      listConfig.value.tree.parentField,
    );
    console.log('[TreeTable] 树形数据构建完成:', {
      flatCount: res.items?.length,
      rootCount: treeData.length,
      parentField: listConfig.value.tree.parentField,
      searchParams: queryParams,
      firstRoot: treeData[0],
    });
    return {
      items: treeData,
      total: treeData.length, // 返回根节点数量
    };
  }

  return {
    items: res.items,
    total: res.total,
  };
}

// 构建树形数据（非懒加载模式）
function buildTreeData(flatData: any[], parentField: string): any[] {
  if (!flatData || flatData.length === 0) return [];

  const map = new Map<string, any>();
  const roots: any[] = [];

  // 第一遍：创建所有节点的映射
  flatData.forEach((item) => {
    const nodePk = getRowPk(item, pkField.value);
    map.set(String(nodePk), { ...item, children: [] });
  });

  // 第二遍：构建父子关系
  flatData.forEach((item) => {
    const nodePk = getRowPk(item, pkField.value);
    const node = map.get(String(nodePk));
    const parentId = item[parentField];

    if (parentId != null && parentId !== '' && map.has(String(parentId))) {
      // 有父节点，添加到父节点的 children
      const parent = map.get(String(parentId));
      parent.children.push(node);
    } else {
      // 没有父节点或父节点不存在，作为根节点
      roots.push(node);
    }
  });

  // 清理空的 children 数组（Element Plus 需要）
  const cleanChildren = (nodes: any[]) => {
    nodes.forEach((node) => {
      if (node.children && node.children.length === 0) {
        delete node.children;
      } else if (node.children) {
        cleanChildren(node.children);
      }
    });
  };
  cleanChildren(roots);

  return roots;
}

// 重置游标分页状态（排序/过滤/搜索变化时调用）
function resetCursorState() {
  // Table 模式：由 zq-table api 管理
  gridApi.resetCursorState();
  // Card 模式：由本地状态管理
  cursorState.value.nextCursor = null;
  cursorState.value.prevCursor = null;
  cursorState.value.hasMore = false;
  cursorState.value.hasPrev = false;
  cursorVirtualPage.value = 1;
}

// 处理排序变更（后端排序）
function handleSortChange(data: {
  column: any;
  order: 'ascending' | 'descending' | null;
  prop: string;
}) {
  // 检查该列是否配置为后端排序
  const colConfig = findListColumnLeaf(
    sourceListConfig.value?.columns || [],
    data.prop,
  );
  if (colConfig?.sortType === 'backend') {
    currentSort.value = {
      field: data.prop || '',
      order: data.order,
    };
    resetCursorState();
    gridApi.reload();
  }
}

// 处理过滤变更
function handleFilterChange(filters: Record<string, any[]>) {
  currentFilters.value = filters;
  resetCursorState();
  gridApi.reload();
}

// 过滤 API 函数（供 zq-table 调用）
async function filterApi(params: {
  field: string;
  page: number;
  pageSize: number;
  search?: string;
}) {
  if (!props.formCode) {
    return { items: [], total: 0, hasMore: false };
  }
  return await getFieldValuesApi(props.formCode, params.field, {
    page: params.page,
    pageSize: params.pageSize,
    search: params.search,
  });
}

// 使用 ZqTable
const [Grid, gridApi] = useZqTable({
  gridOptions: {
    columns: [],
    border: true,
    stripe: true,
    size: 'default',
    showSelection: true,
    showIndex: true,
    filterApi, // 传递过滤 API 函数
    proxyConfig: {
      enabled: true,
      autoLoad: false,
      ajax: {
        query: queryData,
      },
    },
    pagerConfig: {
      enabled: true,
      pageSize: 20,
    },
    toolbarConfig: {
      search: true,
      refresh: true,
      zoom: true,
      custom: true,
    },
  },
  formOptions: {
    schema: [],
    showCollapseButton: true,
    submitOnChange: false, // 初始化时禁用，避免重复请求
  },
});

// 树形表格懒加载函数
async function loadTreeChildren(
  row: any,
  _treeNode: any,
  resolve: (data: any[]) => void,
) {
  if (!props.formCode || !listConfig.value.tree.enabled) {
    resolve([]);
    return;
  }

  try {
    const children = await getTreeChildrenApi(props.formCode, {
      parentId: getRowPk(row, pkField.value),
      parentField: listConfig.value.tree.parentField,
      ...getTableDefaultFilterParams(),
    });
    resolve(children || []);
  } catch (error) {
    console.error('加载子节点失败:', error);
    resolve([]);
  }
}

// 处理选择变更
function handleSelectionChange(rows: any[]) {
  selectedRows.value = rows;
}

// 处理单元格点击（用于选择模式）
function handleCellClick(row: any, _column?: any, _cell?: any, event?: any) {
  if (!props.selectionMode || !row) return;
  // 点复选框/单选框/按钮等控件由控件自身处理，避免重复切换或误选
  const target = event?.target as HTMLElement | undefined;
  if (
    target?.closest?.(
      '.el-checkbox, .el-radio, .el-switch, button, a, input, textarea, select, .el-select, .el-dropdown',
    )
  ) {
    return;
  }
  if (!isSelectionRowSelectable(row)) return;
  emit('row-select', row);
}

// 选择模式：行是否可勾选（白名单语义：字段为空走 emptySelectable，命中白名单才可选）
function isSelectionRowSelectable(row: any): boolean {
  const field = props.selectableField;
  if (!props.selectionMode || !field) return true;
  const v = row?.[field];
  if (v === null || v === undefined || v === '') {
    return props.emptySelectable !== false;
  }
  return (props.selectableValues || [])
    .map(String)
    .includes(String(v));
}

// 选择模式下的行样式（高亮已选中的行）
function getSelectionRowClassName({ row }: { row: any }) {
  if (!props.selectionMode) return '';
  if (!isSelectionRowSelectable(row)) return 'selection-row-disabled';
  if (!props.selectedValues) return '';
  const valueField = effectiveSelectionValueField.value;
  const value = String(row[valueField]);
  return props.selectedValues.has(value)
    ? 'selection-row-selected'
    : 'selection-row-hover';
}

// CRUD 操作
function reloadListDataAfterMutation() {
  if (useCardView.value) {
    resetCursorState();
    cardCursorDirection.value = 'next';
    loadCardData();
  } else if (useTableGrid.value) {
    gridApi.reload();
  }
}

async function handleAdd(): Promise<boolean> {
  try {
    return await runListButtonAction({
      hooks: listConfig.value.buttonHooks,
      button: 'add',
      context: { formCode: props.formCode },
      action: async () => {
        if (props.onAdd) {
          props.onAdd();
          return;
        }
        if (navigateCrudByContainerType('add')) {
          return;
        }
        dialogMode.value = 'add';
        editingId.value = null;
        showFormDialog.value = true;
      },
    });
  } catch (error) {
    if (!isUserCancelError(error)) {
      console.warn('[ListButtonHook] handleAdd failed:', error);
    }
    return false;
  }
}

async function handleView(row: any) {
  try {
    await runListButtonAction({
      hooks: listConfig.value.buttonHooks,
      button: 'view',
      context: {
        formCode: props.formCode,
        row,
        selectedRows: row ? [row] : [],
        selectedIds: getRowPkString(row, pkField.value) ? [getRowPkString(row, pkField.value)!] : [],
      },
      action: async () => {
        if (props.onView) {
          props.onView(row);
          return;
        }
        if (navigateCrudByContainerType('view', row)) {
          return;
        }
        dialogMode.value = 'view';
        editingId.value = getRowPk(row, pkField.value);
        showFormDialog.value = true;
      },
    });
  } catch (error) {
    if (!isUserCancelError(error)) {
      console.warn('[ListButtonHook] handleView failed:', error);
    }
  }
}

async function handleEdit(row: any) {
  try {
    await runListButtonAction({
      hooks: listConfig.value.buttonHooks,
      button: 'edit',
      context: {
        formCode: props.formCode,
        row,
        selectedRows: row ? [row] : [],
        selectedIds: getRowPkString(row, pkField.value) ? [getRowPkString(row, pkField.value)!] : [],
      },
      action: async () => {
        if (props.onEdit) {
          props.onEdit(row);
          return;
        }
        if (navigateCrudByContainerType('edit', row)) {
          return;
        }
        dialogMode.value = 'edit';
        editingId.value = getRowPk(row, pkField.value);
        showFormDialog.value = true;
      },
    });
  } catch (error) {
    if (!isUserCancelError(error)) {
      console.warn('[ListButtonHook] handleEdit failed:', error);
    }
  }
}

// 处理表单选择器字段点击，弹窗显示关联表单详情
async function handleFormSelectorClick(formCode: string, recordId: string) {
  if (!formCode || !recordId) return;

  showRelatedFormDialog.value = true;
  relatedFormLoading.value = true;
  relatedFormCode.value = formCode;
  relatedRecordId.value = recordId;

  try {
    // 加载关联表单元数据
    relatedFormMeta.value = await getFormByCodeApi(formCode);

    // 加载字段权限
    try {
      relatedFormFieldPermissions.value =
        await getFieldPermissionsApi(formCode);
    } catch {
      relatedFormFieldPermissions.value = {};
    }

    // 加载表单数据
    const detail = await getFormDataDetailApi(formCode, recordId);
    let mainData = detail.main;
    if (!mainData && !detail.main && typeof detail === 'object') {
      const { sub_tables, ...rest } = detail;
      mainData = rest;
    }

    // 清空并填充数据
    Object.keys(relatedFormData).forEach((key) => delete relatedFormData[key]);
    Object.assign(relatedFormData, mainData || {});

    // 处理子表数据
    const subTables = detail.sub_tables;
    if (subTables) {
      Object.keys(subTables).forEach((key) => {
        if (Array.isArray(subTables[key])) {
          relatedFormData[key] = subTables[key].map((row: any) => ({
            ...row,
            _id: getRowUiKey(
              row,
              resolveSubTablePkField(relatedFormMeta.value, key),
            ),
            _isEditing: false,
          }));
        }
      });
    }
  } catch (error: any) {
    console.error('加载关联表单数据失败:', error);
    ElMessage.error(error?.message || '加载关联表单数据失败');
    showRelatedFormDialog.value = false;
  } finally {
    relatedFormLoading.value = false;
  }
}

async function handleDelete(row: any) {
  try {
    await runListButtonAction({
      hooks: listConfig.value.buttonHooks,
      button: 'delete',
      context: {
        formCode: props.formCode,
        row,
        selectedRows: row ? [row] : [],
        selectedIds: getRowPkString(row, pkField.value) ? [getRowPkString(row, pkField.value)!] : [],
      },
      action: async () => {
        await ElMessageBox.confirm('确定要删除这条数据吗？', '删除确认', {
          type: 'warning',
        });
        await deleteFormDataApi(props.formCode, getRowPk(row, pkField.value));
        ElMessage.success('删除成功');
        reloadListDataAfterMutation();
      },
    });
  } catch (error: any) {
    if (isUserCancelError(error)) {
      return;
    }
    ElMessage.error(error?.message || '删除失败');
  }
}

const batchDeleting = ref(false);

async function handleBatchDelete() {
  if (selectedRows.value.length === 0) {
    ElMessage.warning('请先选择要删除的数据');
    return;
  }

  try {
    await runListButtonAction({
      hooks: listConfig.value.buttonHooks,
      button: 'batchDelete',
      context: {
        formCode: props.formCode,
        selectedRows: selectedRows.value,
        selectedIds: selectedRows.value.map((row) => getRowPk(row, pkField.value)),
      },
      action: async () => {
        await ElMessageBox.confirm(
          `确定要删除选中的 ${selectedRows.value.length} 条数据吗？`,
          '批量删除确认',
          { type: 'warning' },
        );
        batchDeleting.value = true;
        try {
          const ids = selectedRows.value.map((row) => getRowPk(row, pkField.value));
          await batchDeleteFormDataApi(props.formCode, ids);
          ElMessage.success('删除成功');
          selectedRows.value = [];
          reloadListDataAfterMutation();
        } finally {
          batchDeleting.value = false;
        }
      },
    });
  } catch (error: any) {
    batchDeleting.value = false;
    if (isUserCancelError(error)) {
      return;
    }
    ElMessage.error(error?.message || '删除失败');
  }
}

function handleFormSaved() {
  if (useCardView.value) {
    loadCardData();
  } else if (useTableGrid.value) {
    gridApi.reload();
  }
}

// 导出
function handleExport() {
  showExportDialog.value = true;
}

/** 导出进度对话框完成/失败时，用于衔接 runListButtonAction 的 Promise */
let exportActionResolve: (() => void) | null = null;
let exportActionReject: ((error: Error) => void) | null = null;

function clearExportActionPending() {
  exportActionResolve = null;
  exportActionReject = null;
}

function handleExportCompleted() {
  exportActionResolve?.();
  clearExportActionPending();
}

function handleExportError(error: Error) {
  exportActionReject?.(error);
  clearExportActionPending();
}

async function handleConfirmExport(config: {
  exportAsZip?: boolean;
  includeImages?: boolean;
  includeSubTables: boolean;
  selectedFields: string[];
}) {
  // 获取当前表单查询条件
  let formValues: Record<string, any> = {};
  if (listConfig.value.listType === 'card' || splitRightIsCard.value) {
    formValues = isSplitMode.value
      ? await getMergedSplitFilterValues()
      : cardQueryForm.value || {};
  } else {
    formValues = await getTableFilterFormValues();
  }

  const filterParams = buildFilterQueryParams(formValues);

  try {
    await runListButtonAction({
      hooks: listConfig.value.buttonHooks,
      button: 'export',
      context: {
        formCode: props.formCode,
        selectedRows: selectedRows.value,
        selectedIds: selectedRows.value.map((row) =>
          getRowPk(row, pkField.value),
        ),
      },
      action: () =>
        new Promise<void>((resolve, reject) => {
          clearExportActionPending();
          exportActionResolve = resolve;
          exportActionReject = reject;
          // 设置进度对话框配置并打开（真正开始导出）
          exportProgressConfig.value = {
            selectedFields: config.selectedFields,
            includeSubTables: config.includeSubTables,
            exportAsZip: !!config.exportAsZip,
            includeImages: !!config.includeImages,
            queryParams: filterParams,
          };
          showExportProgressDialog.value = true;
        }),
    });
  } catch (error) {
    if (!isUserCancelError(error)) {
      console.warn('[ListButtonHook] handleExport failed:', error);
    }
  }
}

// 下载导入模板
async function handleDownloadTemplate() {
  try {
    const blob = await getImportTemplateApi(props.formCode);
    downloadBlob(blob, `${props.formCode}_template.xlsx`);
    ElMessage.success('模板下载成功');
  } catch (error) {
    ElMessage.error('模板下载失败');
    console.error('模板下载失败:', error);
  }
}

// 导入数据
const importDialogRef = ref<InstanceType<typeof ImportDialog> | null>(null);

const importFormFields = computed(() => {
  const columns = sourceListConfig.value?.columns || [];
  const pk = pkField.value;
  return columns
    .filter((col: any) => {
      if (!col.field || !col.label) return false;
      // 导入字段列表仅作展示；主键列由后端模板按策略决定是否包含
      return col.field !== pk && col.field !== 'id';
    })
    .map((col: any) => ({ field: col.field, label: col.label }));
});

function handleImport() {
  importDialogRef.value?.open();
}

async function handleImportBefore(): Promise<boolean> {
  const result = await executeListButtonHooks(
    listConfig.value.buttonHooks,
    'beforeClick',
    'import',
    { formCode: props.formCode },
  );
  return !result.blocked;
}

async function handleImportSuccess() {
  if (useCardView.value) {
    resetCursorState();
    cardCursorDirection.value = 'next';
    loadCardData();
  } else if (useTableGrid.value) {
    gridApi.reload();
  }
  try {
    await executeListButtonHooks(
      listConfig.value.buttonHooks,
      'afterClickSuccess',
      'import',
      { formCode: props.formCode },
    );
  } catch (error) {
    console.warn('[ListButtonHook] import afterClickSuccess failed:', error);
  }
}

async function handleImportFail(error: Error) {
  try {
    await executeListButtonHooks(
      listConfig.value.buttonHooks,
      'afterClickFail',
      'import',
      { formCode: props.formCode, error },
    );
  } catch (hookError) {
    console.warn('[ListButtonHook] import afterClickFail failed:', hookError);
  }
}

// 页面查看相关
const pageViewVisible = ref(false);
const currentPageCode = ref<string>('');
const currentPageTitle = ref<string>('');
const currentPageWidth = ref<string>('80%');
const currentPageFullscreen = ref(false);
const currentPageRowData = ref<Record<string, any>>({});

function handlePageView(button: any, row?: any) {
  const config = button.actionConfig || {};

  if (!config.pageCode) {
    ElMessage.warning($t('form-manager.listDesign.pageCodeRequired'));
    return;
  }

  currentPageCode.value = config.pageCode;
  currentPageTitle.value = config.dialogTitle
    ? replaceVariables(config.dialogTitle, row || {})
    : '';
  currentPageWidth.value = config.dialogWidth || '80%';
  currentPageFullscreen.value = config.dialogFullscreen || false;
  currentPageRowData.value = row || {};

  pageViewVisible.value = true;
}

// 发起流程相关
const boundWorkflows = ref<WorkflowListItem[]>([]);

// 加载绑定的工作流
async function loadBoundWorkflows() {
  if (!props.formCode || formMeta.value?.form_type !== 'workflow') return;
  try {
    boundWorkflows.value = await getWorkflowsByFormApi(props.formCode);
  } catch (error) {
    console.error('加载绑定工作流失败:', error);
    boundWorkflows.value = [];
  }
}

// 自定义按钮处理
function evaluateCondition(condition: string, row: any): boolean {
  if (!condition) return true;
  try {
    const func = new Function('row', `return ${condition}`);
    return func(row);
  } catch (error) {
    console.error('条件表达式执行错误:', error);
    return false;
  }
}

function replaceVariables(template: string, row: any): string {
  if (!template) return '';
  return template.replaceAll(/\{(\w+)\}/g, (match, key) => {
    return row[key] === undefined ? match : String(row[key]);
  });
}

function resolveCustomButtonRuntimeContext(row?: any) {
  if (row) {
    return {
      row,
      selectedRows: [row],
      selectedIds: getRowPk(row, pkField.value) !== undefined && getRowPk(row, pkField.value) !== null ? [getRowPk(row, pkField.value)] : [],
    };
  }

  const rows = selectedRows.value;
  return {
    row: rows[0] || {},
    selectedRows: rows,
    selectedIds: rows
      .map((item) => getRowPk(item, pkField.value))
      .filter((id) => id !== undefined && id !== null),
  };
}

async function handleCustomButtonClick(button: any, row?: any) {
  const runtimeContext = resolveCustomButtonRuntimeContext(row);

  // 检查显示条件
  if (
    row &&
    button.showCondition &&
    !evaluateCondition(button.showCondition, row)
  ) {
    return;
  }

  switch (button.actionType) {
    case 'script':
    case 'dataSource':
    case 'redirect':
    case 'message':
    case 'workflow': {
      try {
        await executeCustomButtonAction({
          button,
          row: runtimeContext.row,
          selectedRows: runtimeContext.selectedRows,
          selectedIds: runtimeContext.selectedIds,
          formCode: props.formCode,
          onSuccess: reloadListDataAfterMutation,
        });
      } catch (error) {
        if (!isUserCancelError(error)) {
          console.warn('[CustomButton] action failed:', error);
          ElMessage.error(
            error instanceof Error ? error.message : '操作失败',
          );
        }
      }
      break;
    }
    case 'api': {
      try {
        const actionRow = runtimeContext.row;
        // 显示确认对话框
        if (button.actionConfig.confirmMessage) {
          const confirmTitle = button.actionConfig.confirmTitle || '确认操作';
          await ElMessageBox.confirm(
            replaceVariables(button.actionConfig.confirmMessage, actionRow),
            replaceVariables(confirmTitle, actionRow),
            { type: 'warning' },
          );
        }

        const apiUrl = replaceVariables(
          button.actionConfig.apiUrl || '',
          actionRow,
        );
        const method = button.actionConfig.apiMethod || 'POST';

        switch (method) {
          case 'DELETE': {
            await requestClient.delete(apiUrl);

            break;
          }
          case 'GET': {
            await requestClient.get(apiUrl);

            break;
          }
          case 'POST': {
            await requestClient.post(apiUrl, actionRow);

            break;
          }
          case 'PUT': {
            await requestClient.put(apiUrl, actionRow);

            break;
          }
          // No default
        }

        // 显示成功消息
        const successMsg = button.actionConfig.successMessage || '操作成功';
        ElMessage.success(replaceVariables(successMsg, actionRow));

        // 根据配置决定是否刷新列表
        if (button.actionConfig.reloadAfterSuccess !== false) {
          gridApi.reload();
        }
      } catch (error: any) {
        if (error !== 'cancel') {
          const errorMsg =
            button.actionConfig.errorMessage || error?.message || '操作失败';
          ElMessage.error(replaceVariables(errorMsg, actionRow));
        }
      }
      break;
    }
    case 'event': {
      // 触发自定义事件，可以在外部监听
      const eventName = button.actionConfig.eventName;
      if (eventName) {
        window.dispatchEvent(
          new CustomEvent(eventName, {
            detail: {
              button,
              row: runtimeContext.row,
              selectedRows: runtimeContext.selectedRows,
              selectedIds: runtimeContext.selectedIds,
            },
          }),
        );
      }
      break;
    }
    case 'generate_document': {
      // 打开生成单据弹窗
      if (getRowPk(row, pkField.value) != null) {
        currentGenerateDocumentRow.value = row;
        const templateIds = button.actionConfig?.templateIds;
        currentGenerateDocumentTemplateIds.value =
          Array.isArray(templateIds) && templateIds.length > 0
            ? templateIds
            : undefined;
        currentGenerateDocumentAutoRefresh.value =
          button.actionConfig?.autoRefresh !== false;
        showGenerateDocumentDialog.value = true;
      }
      break;
    }
    case 'print_template': {
      const rawIds =
        button.actionConfig?.printTemplateIds ??
        button.actionConfig?.templateIds;
      const templateIds = Array.isArray(rawIds)
        ? rawIds.filter(Boolean)
        : [];
      if (templateIds.length === 0) {
        ElMessage.warning(
          $t('form-design.attribute.buttonPrintTemplateNeedIds'),
        );
        break;
      }
      const contextRecord =
        runtimeContext.selectedRows.length > 0
          ? (runtimeContext.row as Record<string, unknown>)
          : undefined;
      if (runtimeContext.selectedRows.length > 1) {
        ElMessage.info(
          $t('form-manager.listDesign.printTemplateMultiSelectHint'),
        );
      }
      // 仅传预设映射解析后的 params；不传 contextRecord，避免行主键 id 等同名
      // 字段覆盖打印数据源参数。在线表单模板则按 schema.form_pk 条件补注主键。
      const presets = resolvePrintPresetParams(
        button.actionConfig?.printParams,
        contextRecord,
      );
      const params = await injectFormRecordIdForTemplates(
        templateIds,
        presets,
        contextRecord,
        {
          pkField: pkField.value,
          pkValue: contextRecord
            ? getRowPk(contextRecord, pkField.value)
            : undefined,
        },
      );
      openPrintRuntime({
        templateIds,
        params,
      });
      break;
    }
    case 'link': {
      const url = replaceVariables(
        button.actionConfig.url || '',
        runtimeContext.row,
      );
      if (url) {
        if (button.actionConfig.openInNewTab) {
          window.open(url, '_blank');
        } else {
          window.location.href = url;
        }
      }
      break;
    }
    case 'page': {
      // 打开页面查看弹窗
      handlePageView(button, row);
      break;
    }
    default: {
      console.warn('[CustomButton] unsupported actionType:', button.actionType);
      ElMessage.warning('该按钮动作类型暂不支持');
    }
  }
}

// 过滤自定义按钮（根据位置和权限）
const toolbarCustomButtons = computed(() => {
  return listConfig.value.customButtons.filter(
    (btn: any) => btn.position === 'toolbar',
  );
});

const toolsCustomButtons = computed(() => {
  return listConfig.value.customButtons.filter(
    (btn: any) => btn.position === 'tools',
  );
});

const rowCustomButtons = computed(() => {
  return listConfig.value.customButtons.filter(
    (btn: any) => btn.position === 'row',
  );
});

// 获取行操作按钮的可见列表（根据条件过滤）
function getVisibleRowButtons(row: any) {
  return rowCustomButtons.value.filter((btn: any) => {
    if (!btn.showCondition) return true;
    return evaluateCondition(btn.showCondition, row);
  });
}

// 计算所有可见的行操作项（包括内置按钮、子表按钮、自定义按钮）
function getRowActionItems(row: any) {
  const items: Array<{
    data: any;
    key: string;
    type: 'builtin' | 'custom' | 'subtable';
  }> = [];

  // 内置按钮
  if (effectiveButtons.value.showView) {
    items.push({ type: 'builtin', key: 'view', data: null });
  }
  if (effectiveButtons.value.showApprovalDetail) {
    items.push({ type: 'builtin', key: 'approvalDetail', data: null });
  }
  if (effectiveButtons.value.showEdit) {
    items.push({ type: 'builtin', key: 'edit', data: null });
  }
  if (effectiveButtons.value.showDelete) {
    items.push({ type: 'builtin', key: 'delete', data: null });
  }

  // 子表按钮
  for (const subBtn of listConfig.value.subTableButtons || []) {
    items.push({ type: 'subtable', key: subBtn.id, data: subBtn });
  }

  // 自定义按钮（已过滤可见性）
  const visibleCustomButtons = getVisibleRowButtons(row);
  for (const btn of visibleCustomButtons) {
    items.push({ type: 'custom', key: btn.id, data: btn });
  }

  return items;
}

// 获取直接显示的按钮（前2个）
function getDirectRowActions(row: any) {
  return getRowActionItems(row).slice(0, 2);
}

// 获取更多菜单中的按钮（第3个及之后）
function getMoreRowActions(row: any) {
  return getRowActionItems(row).slice(2);
}

// 是否显示更多菜单
function hasMoreRowActions(row: any) {
  return getRowActionItems(row).length > 2;
}

/** 分栏模式默认关闭右侧顶部查询；开启后与 Table 模式使用完全相同的 Grid 查询区 */
function syncTableSearchToolbar() {
  const showTopSearch = shouldShowTableTopSearch();
  gridApi.setState((prev) => ({
    showSearchForm: showTopSearch,
    formOptions: showTopSearch ? getTableSearchFormOptions() : undefined,
    gridOptions: {
      ...prev.gridOptions,
      toolbarConfig: {
        ...prev.gridOptions?.toolbarConfig,
        search: props.showToolbar && showTopSearch,
        refresh: props.showToolbar,
        zoom: props.showToolbar,
        custom: props.showToolbar,
      },
    },
  }));
  if (!showTopSearch) {
    gridApi.toggleSearchForm(false);
  }
}

// 从列配置中提取统计列配置（使用当前 View 的 columns）
const summaryColumns = computed(() => {
  if (!sourceListConfig.value?.columns) return [];

  return flattenListColumns(sourceListConfig.value.columns)
    .filter((col: any) => col.summaryEnabled)
    .map((col: any) => ({
      field: col.field,
      enabled: col.summaryEnabled,
    }));
});

// 监听 formCode 变化
watch(
  () => props.formCode,
  async (newCode) => {
    if (newCode) {
      await loadFieldPermissions();
      await loadFormMeta();
      await loadQueryFieldOptions();
      await loadUserPermissions();
      await loadBoundWorkflows();
      gridApi.setState({
        gridOptions: {
          columns: tableColumns.value,
          // 选择模式下隐藏复选框列和序号列（由 tableColumns 手动添加）
          showSelection: props.selectionMode
            ? false
            : effectiveButtons.value.showBatchDelete,
          showIndex: props.selectionMode
            ? false
            : listConfig.value.table.showIndex,
          stripe: props.selectionMode ? false : listConfig.value.table.stripe,
          border: listConfig.value.table.border,
          showSummary: listConfig.value.table.showSummary,
          summaryType: listConfig.value.table.summaryType,
          summaryPrecision: listConfig.value.table.summaryPrecision,
          summaryColumns: summaryColumns.value,
          // 选择模式下添加行样式
          rowClassName: props.selectionMode
            ? getSelectionRowClassName
            : undefined,
          highlightCurrentRow: props.selectionMode,
          rowKey: pkField.value,
          // 树形表格配置
          ...(listConfig.value.tree.enabled
            ? {
                treeProps: {
                  children: 'children',
                  hasChildren: 'has_children',
                },
                lazy: listConfig.value.tree.lazy,
                load: listConfig.value.tree.lazy ? loadTreeChildren : undefined,
                defaultExpandAll: listConfig.value.tree.defaultExpandAll,
                indent: listConfig.value.tree.indent,
              }
            : {}),
          pagerConfig: {
            enabled: listConfig.value.tree.enabled
              ? false
              : listConfig.value.table.showPagination,
            pageSize: listConfig.value.table.pageSize,
            cursorMode: listConfig.value.table.useCursorPagination && !listConfig.value.tree.enabled,
          },
          toolbarConfig: {
            search:
              props.showToolbar && shouldShowTableTopSearch(),
            refresh: props.showToolbar,
            zoom: props.showToolbar,
            custom: props.showToolbar,
          },
        },
        showSearchForm: shouldShowTableTopSearch(),
        formOptions: shouldShowTableTopSearch()
          ? getTableSearchFormOptions()
          : undefined,
      });

      syncTableSearchToolbar();

      // 初始化游标分页 pageSize
      if (listConfig.value.table.useCursorPagination) {
        cursorState.value.pageSize = listConfig.value.table.pageSize;
      }

      // 表格模式：手动触发数据加载
      if (useTableGrid.value) {
        await gridApi.reload();
        loading.value = false;
      }
    }

    // 卡片模式：初始化分页大小并加载数据
    if (useCardView.value) {
      cardPagination.value.pageSize = listConfig.value.card.pageSize;
      loadCardData();
    }
  },
  { immediate: true },
);

watch(showRightSearch, () => {
  syncTableSearchToolbar();
});

/** 选择模式：外部过滤条件变化时刷新列表（弹窗打开期间联动字段变更） */
watch(
  () => [
    props.initialFilters,
    props.sourceFilterParams,
    props.sourceFiltersBlocked,
  ],
  () => {
    if (!props.selectionMode || !props.formCode) return;
    if (useCardView.value) {
      cardPagination.value.current = 1;
      loadCardData();
      return;
    }
    if (useTableGrid.value) {
      gridApi.reload();
    }
  },
  { deep: true },
);

/** 查询 schema 或动态选项变化后刷新顶部查询表单 */
watch(
  [formSchema, () => queryFieldDynamicOptions.value],
  () => {
    if (!useTableGrid.value) return;
    if (!shouldShowTableTopSearch()) return;
    if (!formSchema.value.length) return;
    gridApi.setState({
      formOptions: getTableSearchFormOptions(),
    });
  },
  { deep: true },
);

// onMounted 不再需要，watch immediate: true 已经处理了初始化逻辑

// 暴露方法供外部调用
defineExpose({
  reload: () => {
    resetCursorState();
    if (useCardView.value) {
      cardCursorDirection.value = 'next';
      loadCardData();
    } else if (useTableGrid.value) {
      gridApi.reload();
    }
  },
  getFormMeta: () => formMeta.value,
});
</script>

<template>
  <div class="form-data-list h-full" :class="selectionMode ? 'flex min-h-0 flex-col' : ''">
    <!-- 子表 Layout 条件渲染模式：表单视图 -->
    <Page
      v-if="subTableLayoutMode !== 'none' && subTableLayoutMode !== 'list'"
      :title="subTableLayoutPageTitle"
      auto-content-height
      :height-offset="35"
    >
      <template #title>
        <div class="header-back flex items-center gap-2">
          <ElButton :icon="ArrowLeft" text @click="handleSubTableLayoutBack">
            {{ $t('common.back') }}
          </ElButton>
          <h1 class="header-title text-lg font-medium">
            {{ subTableLayoutPageTitle }}
          </h1>
        </div>
      </template>
      <template #extra>
        <div class="flex items-center gap-2">
          <ElButton
            v-if="!subTableLayoutIsReadonly"
            type="primary"
            :icon="Save"
            :loading="subTableLayoutSaving"
            @click="handleSubTableLayoutSave"
          >
            {{ $t('common.save') }}
          </ElButton>
        </div>
      </template>

      <div v-loading="subTableLayoutLoading" class="h-full">
        <div
          v-if="!subTableLayoutLoading && subTableFormMeta"
          class="form-container"
          :style="subTableFormContainerStyle"
        >
          <ElForm
            ref="subTableLayoutFormRef"
            :model="subTableLayoutFormData"
            :label-width="`${subTableFormConf.labelWidth || 100}px`"
            :label-position="subTableFormConf.labelPosition || 'right'"
            :size="subTableFormConf.size || 'default'"
            :style="{
              '--el-form-item-margin-bottom': `${subTableFormConf.itemSpacing || 18}px`,
            }"
          >
            <PreviewItem
              v-for="item in subTableFormConf.items"
              :key="item.id"
              :item="item"
              :model-value="subTableLayoutFormData"
              :is-edit="subTableLayoutMode !== 'add'"
              :form-readonly="subTableLayoutIsReadonly"
              :field-permissions="subTableLayoutFieldPermissions"
              :form-code="currentSubTableButton?.subFormCode"
              :edit-id="subTableLayoutEditId ?? undefined"
            />
          </ElForm>
        </div>
      </div>
    </Page>

    <!-- 子表 Layout 条件渲染模式：列表视图 -->
    <Page
      v-else-if="subTableLayoutMode === 'list'"
      :title="subTableLayoutPageTitle"
      auto-content-height
      :height-offset="35"
    >
      <template #title>
        <div class="header-back flex items-center gap-2">
          <ElButton :icon="ArrowLeft" text @click="handleSubTableLayoutClose">
            {{ $t('common.back') }}
          </ElButton>
          <h1 class="header-title text-lg font-medium">
            {{ subTableLayoutPageTitle }}
          </h1>
        </div>
      </template>

      <div v-loading="subTableLayoutLoading" class="h-full">
        <FormDataList
          v-if="subTableFormMeta"
          ref="subTableFormDataListRef"
          :form-code="currentSubTableButton?.subFormCode"
          :initial-filters="subTableInitialFilters"
          :default-form-data="subTableDefaultFormData"
          :on-add="handleSubTableLayoutAdd"
          :on-edit="handleSubTableLayoutEdit"
          :on-view="handleSubTableLayoutView"
          :show-margin="false"
        />
      </div>
    </Page>

    <!-- 主表视图 -->
    <template v-else>
      <div class="flex h-full min-h-0 flex-col">
        <div
          v-if="showViewTabs"
          class="shrink-0"
          :class="showMargin ? 'mx-3 mt-3' : 'mt-2'"
        >
          <ZqTabs
            :items="viewTabItems"
            :model-value="activeViewTabId"
            width="fit-content"
            @change="handleViewTabChange"
          />
        </div>
        <div class="min-h-0 flex-1 overflow-hidden">
      <div
        v-if="tabsKeepAlive || showingHomeListContent"
        v-show="!tabsKeepAlive || showingHomeListContent"
        class="h-full min-h-0"
      >
      <!-- <Page
        auto-content-height
        v-if="!formMeta"
        v-loading="loading"
        :show-margin="showMargin"
        :height-offset="selectionMode ? heightOffset : 26"
      /> -->
      <FormDataListTableShell
        v-if="formMeta && useTableGrid"
        :is-split="isSplitMode"
        :split="listConfig.split"
        :fields="sidebarFilterFieldsList"
        :form-code="formCode"
        :dynamic-options="queryFieldDynamicOptions"
        v-model:filter-model="sidebarFilterForm"
        :height-offset="selectionMode ? heightOffset : listShellHeightOffset"
        :show-margin="showMargin"
        :fill-container="selectionMode"
        @search="handleSplitSearch"
        @reset="handleSplitReset"
      >
        <Grid
          @selection-change="handleSelectionChange"
          @sort-change="handleSortChange"
          @filter-change="handleFilterChange"
          @cell-click="handleCellClick"
        >
          <template #toolbar-actions>
            <ElButton
              v-if="effectiveButtons.showAdd && !selectionMode"
              type="primary"
              :icon="Plus"
              @click="handleAdd"
            >
              {{ $t('common.add') }}
            </ElButton>
            <ElButton
              v-if="effectiveButtons.showBatchDelete && !selectionMode"
              :disabled="selectedRows.length === 0"
              :loading="batchDeleting"
              type="danger"
              plain
              :icon="Trash2"
              @click="handleBatchDelete"
            >
              {{
                selectedRows.length > 0
                  ? `${$t('common.batchDelete')} (${selectedRows.length})`
                  : $t('common.batchDelete')
              }}
            </ElButton>
            <ElButton
              v-if="effectiveButtons.showExport"
              type="success"
              plain
              :icon="Download"
              @click="handleExport"
            >
              {{ $t('common.export') }}
            </ElButton>
            <ElButton
              v-if="effectiveButtons.showImport"
              type="warning"
              plain
              :icon="Upload"
              @click="handleDownloadTemplate"
            >
              {{ $t('common.downloadTemplate') }}
            </ElButton>
            <ElButton
              v-if="effectiveButtons.showImport"
              type="primary"
              plain
              :icon="Upload"
              @click="handleImport"
            >
              {{ $t('common.import') }}
            </ElButton>

            <!-- 自定义工具栏按钮 -->
            <ElTooltip
              v-for="button in toolbarCustomButtons"
              :key="button.id"
              :content="button.tooltip"
              :disabled="!button.tooltip"
            >
              <ElButton
                :type="button.type"
                :plain="button.plain"
                :round="button.round"
                :circle="button.circle"
                :text="button.text"
                :link="button.link"
                :size="button.size || 'default'"
                :disabled="
                  button.disabled ||
                  (button.disabledCondition &&
                    evaluateCondition(button.disabledCondition, {}))
                "
                :loading="button.loading"
                @click="handleCustomButtonClick(button)"
              >
                <template v-if="button.badge">
                  <ElBadge
                    :value="button.badge"
                    :type="button.badgeType || 'primary'"
                  >
                    <IconifyIcon
                      v-if="button.icon"
                      :icon="button.icon"
                      class="mr-1"
                    />
                    <span v-if="!button.iconOnly">{{ button.name }}</span>
                  </ElBadge>
                </template>
                <template v-else>
                  <IconifyIcon
                    v-if="button.icon"
                    :icon="button.icon"
                    :class="{ 'mr-1': !button.iconOnly }"
                  />
                  <span v-if="!button.iconOnly">{{ button.name }}</span>
                </template>
              </ElButton>
            </ElTooltip>
          </template>

          <template #toolbar-tools>
            <!-- 自定义工具栏右侧按钮 -->
            <ElTooltip
              v-for="button in toolsCustomButtons"
              :key="button.id"
              :content="button.tooltip"
              :disabled="!button.tooltip"
            >
              <ElButton
                :type="button.type"
                :plain="button.plain"
                :round="button.round"
                :circle="button.circle"
                :text="button.text"
                :link="button.link"
                :size="button.size || 'default'"
                :disabled="
                  button.disabled ||
                  (button.disabledCondition &&
                    evaluateCondition(button.disabledCondition, {}))
                "
                :loading="button.loading"
                @click="handleCustomButtonClick(button)"
              >
                <template v-if="button.badge">
                  <ElBadge
                    :value="button.badge"
                    :type="button.badgeType || 'primary'"
                  >
                    <IconifyIcon
                      v-if="button.icon"
                      :icon="button.icon"
                      class="mr-1"
                    />
                    <span v-if="!button.iconOnly">{{ button.name }}</span>
                  </ElBadge>
                </template>
                <template v-else>
                  <IconifyIcon
                    v-if="button.icon"
                    :icon="button.icon"
                    :class="{ 'mr-1': !button.iconOnly }"
                  />
                  <span v-if="!button.iconOnly">{{ button.name }}</span>
                </template>
              </ElButton>
            </ElTooltip>
          </template>

          <template #cell-actions="{ row }">
            <div class="row-actions">
              <!-- 直接显示的按钮（前2个） -->
              <template
                v-for="action in getDirectRowActions(row)"
                :key="action.key"
              >
                <!-- 内置按钮 -->
                <ElButton
                  v-if="action.type === 'builtin' && action.key === 'view'"
                  link
                  type="primary"
                  :icon="Eye"
                  @click="handleView(row)"
                >
                  {{ $t('common.view') }}
                </ElButton>
                <ElButton
                  v-else-if="
                    action.type === 'builtin' && action.key === 'approvalDetail'
                  "
                  link
                  type="primary"
                  :icon="Workflow"
                  @click="handleApprovalDetail(row)"
                >
                  {{ $t('form-manager.listDesign.approvalDetail') }}
                </ElButton>
                <ElButton
                  v-else-if="action.type === 'builtin' && action.key === 'edit'"
                  link
                  type="primary"
                  :icon="Edit"
                  @click="handleEdit(row)"
                >
                  {{ $t('common.edit') }}
                </ElButton>
                <ElButton
                  v-else-if="
                    action.type === 'builtin' && action.key === 'delete'
                  "
                  link
                  type="danger"
                  :icon="Trash2"
                  @click="handleDelete(row)"
                >
                  {{ $t('common.delete') }}
                </ElButton>
                <!-- 子表按钮 -->
                <ElButton
                  v-else-if="action.type === 'subtable'"
                  link
                  :type="action.data.buttonType || 'primary'"
                  @click="handleOpenSubTable(row, action.data)"
                >
                  <IconifyIcon
                    v-if="action.data.buttonIcon"
                    :icon="action.data.buttonIcon"
                    class="mr-1"
                  />
                  {{ action.data.buttonText }}
                </ElButton>
                <!-- 自定义按钮 -->
                <ElTooltip
                  v-else-if="action.type === 'custom'"
                  :content="replaceVariables(action.data.tooltip || '', row)"
                  :disabled="!action.data.tooltip"
                >
                  <ElButton
                    :type="action.data.type"
                    :plain="action.data.plain"
                    :round="action.data.round"
                    :circle="action.data.circle"
                    :text="action.data.text"
                    :link="action.data.link !== false"
                    :size="action.data.size || 'default'"
                    :disabled="
                      action.data.disabled ||
                      (action.data.disabledCondition &&
                        evaluateCondition(action.data.disabledCondition, row))
                    "
                    :loading="action.data.loading"
                    @click="handleCustomButtonClick(action.data, row)"
                  >
                    <template v-if="action.data.badge">
                      <ElBadge
                        :value="
                          replaceVariables(String(action.data.badge), row)
                        "
                        :type="action.data.badgeType || 'primary'"
                      >
                        <IconifyIcon
                          v-if="action.data.icon"
                          :icon="action.data.icon"
                          class="mr-1"
                        />
                        <span v-if="!action.data.iconOnly">{{
                          action.data.name
                        }}</span>
                      </ElBadge>
                    </template>
                    <template v-else>
                      <IconifyIcon
                        v-if="action.data.icon"
                        :icon="action.data.icon"
                        :class="{ 'mr-1': !action.data.iconOnly }"
                      />
                      <span v-if="!action.data.iconOnly">{{
                        action.data.name
                      }}</span>
                    </template>
                  </ElButton>
                </ElTooltip>
              </template>

              <!-- 更多菜单（第3个及之后的按钮） -->
              <ElDropdown v-if="hasMoreRowActions(row)" trigger="click">
                <ElButton link type="primary" :icon="MoreVertical">
                  {{ $t('common.more') }}
                </ElButton>
                <template #dropdown>
                  <ElDropdownMenu>
                    <template
                      v-for="action in getMoreRowActions(row)"
                      :key="action.key"
                    >
                      <!-- 内置按钮 -->
                      <ElDropdownItem
                        v-if="
                          action.type === 'builtin' && action.key === 'view'
                        "
                        @click="handleView(row)"
                      >
                        <Eye class="mr-2 h-4 w-4" />
                        {{ $t('common.view') }}
                      </ElDropdownItem>
                      <ElDropdownItem
                        v-else-if="
                          action.type === 'builtin' &&
                          action.key === 'approvalDetail'
                        "
                        @click="handleApprovalDetail(row)"
                      >
                        <Workflow class="mr-2 h-4 w-4" />
                        {{ $t('form-manager.listDesign.approvalDetail') }}
                      </ElDropdownItem>
                      <ElDropdownItem
                        v-else-if="
                          action.type === 'builtin' && action.key === 'edit'
                        "
                        @click="handleEdit(row)"
                      >
                        <Edit class="mr-2 h-4 w-4" />
                        {{ $t('common.edit') }}
                      </ElDropdownItem>
                      <ElDropdownItem
                        v-else-if="
                          action.type === 'builtin' && action.key === 'delete'
                        "
                        @click="handleDelete(row)"
                      >
                        <Trash2 class="mr-2 h-4 w-4 text-red-500" />
                        <span class="text-red-500">{{
                          $t('common.delete')
                        }}</span>
                      </ElDropdownItem>
                      <!-- 子表按钮 -->
                      <ElDropdownItem
                        v-else-if="action.type === 'subtable'"
                        @click="handleOpenSubTable(row, action.data)"
                      >
                        <IconifyIcon
                          v-if="action.data.buttonIcon"
                          :icon="action.data.buttonIcon"
                          class="mr-2 h-4 w-4"
                        />
                        {{ action.data.buttonText }}
                      </ElDropdownItem>
                      <!-- 自定义按钮 -->
                      <ElDropdownItem
                        v-else-if="action.type === 'custom'"
                        :disabled="
                          action.data.disabled ||
                          (action.data.disabledCondition &&
                            evaluateCondition(
                              action.data.disabledCondition,
                              row,
                            ))
                        "
                        @click="handleCustomButtonClick(action.data, row)"
                      >
                        <IconifyIcon
                          v-if="action.data.icon"
                          :icon="action.data.icon"
                          class="mr-2 h-4 w-4"
                        />
                        {{ action.data.name }}
                      </ElDropdownItem>
                    </template>
                  </ElDropdownMenu>
                </template>
              </ElDropdown>
            </div>
          </template>
        </Grid>
      </FormDataListTableShell>

      <!-- Card 模式 -->
      <FormDataListCardShell
        v-if="formMeta && useCardView"
        :is-split="isSplitMode"
        :split="listConfig.split"
        :fields="sidebarFilterFieldsList"
        :form-code="formCode"
        :dynamic-options="queryFieldDynamicOptions"
        v-model:filter-model="sidebarFilterForm"
        :height-offset="selectionMode ? heightOffset : listShellHeightOffset"
        :show-margin="showMargin"
        :loading="loading"
        :fill-container="selectionMode"
        @search="handleSplitSearch"
        @reset="handleSplitReset"
      >
        <template #title>
          <div class="flex items-center justify-between">
            <!-- 查询字段（非分栏模式，或分栏+右侧顶部搜索） -->
            <div
              v-if="!isSplitMode || showRightSearch"
              class="flex items-center gap-3"
            >
              <template v-for="field in cardQueryFields" :key="field.field">
                <!-- 输入框 -->
                <ElInput
                  v-if="!field.component || field.component === 'input'"
                  v-model="cardQueryForm[field.field]"
                  :placeholder="field.label"
                  clearable
                  class="w-40"
                  @keyup.enter="handleCardSearch"
                  @clear="handleCardSearch"
                />
                <!-- 选择器 -->
                <ElSelect
                  v-else-if="field.component === 'select'"
                  v-model="cardQueryForm[field.field]"
                  :placeholder="field.label"
                  clearable
                  :filterable="isQuerySelectFilterable(field)"
                  :multiple="field.multiple"
                  collapse-tags
                  collapse-tags-tooltip
                  class="min-w-56"
                  @change="handleCardSearch"
                  @clear="handleCardSearch"
                >
                  <ElOption
                    v-for="opt in field.options"
                    :key="opt.value"
                    :label="opt.label"
                    :value="opt.value"
                  />
                </ElSelect>
                <!-- 日期选择器 -->
                <ElDatePicker
                  v-else-if="
                    field.component === 'date' ||
                    field.component === 'date-picker'
                  "
                  v-model="cardQueryForm[field.field]"
                  :type="
                    field.type === 'range'
                      ? field.showTime
                        ? 'datetimerange'
                        : 'daterange'
                      : field.showTime
                        ? 'datetime'
                        : 'date'
                  "
                  :placeholder="field.label"
                  :start-placeholder="$t('common.startDate')"
                  :end-placeholder="$t('common.endDate')"
                  :format="
                    field.showTime ? 'YYYY-MM-DD HH:mm:ss' : 'YYYY-MM-DD'
                  "
                  :value-format="
                    field.showTime ? 'YYYY-MM-DD HH:mm:ss' : 'YYYY-MM-DD'
                  "
                  clearable
                  class="min-w-56"
                  @change="handleCardSearch"
                  @clear="handleCardSearch"
                />
                <!-- 用户选择器 -->
                <UserSelector
                  v-else-if="
                    field.component === 'user-selector' ||
                    field.component === 'user-select'
                  "
                  v-model="cardQueryForm[field.field]"
                  :placeholder="field.label"
                  multiple
                  clearable
                  collapse-tags
                  collapse-tags-tooltip
                  class="min-w-56"
                  @change="handleCardSearch"
                />
                <!-- 部门选择器 -->
                <DeptSelector
                  v-else-if="
                    field.component === 'dept-selector' ||
                    field.component === 'dept-select' ||
                    field.component === 'department-selector'
                  "
                  v-model="cardQueryForm[field.field]"
                  :placeholder="field.label"
                  multiple
                  clearable
                  collapse-tags
                  collapse-tags-tooltip
                  class="w-48"
                  @change="handleCardSearch"
                />
                <!-- 岗位选择器 -->
                <PostSelector
                  v-else-if="
                    field.component === 'post-selector' ||
                    field.component === 'post-select' ||
                    field.component === 'position-selector'
                  "
                  v-model="cardQueryForm[field.field]"
                  :placeholder="field.label"
                  multiple
                  clearable
                  collapse-tags
                  collapse-tags-tooltip
                  class="w-48"
                  @change="handleCardSearch"
                />
                <!-- 表单选择器 -->
                <FormSelector
                  v-else-if="
                    field.component === 'form-selector' ||
                    field.originalComponent === 'form-selector'
                  "
                  v-model="cardQueryForm[field.field]"
                  :form-code="field.formCode"
                  :value-field="field.valueField || 'id'"
                  :label-field="field.labelField || 'name'"
                  :label-fields="field.labelFields"
                  :label-separator="field.labelSeparator || '-'"
                  :placeholder="field.label"
                  multiple
                  clearable
                  class="min-w-56"
                  @change="handleCardSearch"
                />
                <!-- 表格选择器 -->
                <TableSelector
                  v-else-if="
                    field.component === 'table-selector' ||
                    field.originalComponent === 'table-selector'
                  "
                  v-model="cardQueryForm[field.field]"
                  :data-source-type="field.dataSourceType || 'static'"
                  :form-code="field.formCode"
                  :dict-code="field.dictCode"
                  :data-source-code="field.dataSourceCode"
                  :value-field="field.valueField || 'id'"
                  :label-field="field.labelField || 'name'"
                  :label-fields="field.labelFields"
                  :label-separator="field.labelSeparator || '-'"
                  :columns="field.columns"
                  :search-fields="field.searchFields"
                  :placeholder="field.label"
                  multiple
                  clearable
                  class="min-w-56"
                  @change="handleCardSearch"
                />
                <!-- 其他组件默认使用输入框 -->
                <ElInput
                  v-else
                  v-model="cardQueryForm[field.field]"
                  :placeholder="field.label"
                  clearable
                  class="w-40"
                  @keyup.enter="handleCardSearch"
                  @clear="handleCardSearch"
                />
              </template>
              <ElButton type="primary" @click="handleCardSearch">
                {{ $t('common.search') }}
              </ElButton>
              <ElButton @click="handleCardReset">
                {{ $t('common.reset') }}
              </ElButton>
            </div>
            <!-- 操作按钮（选择模式下隐藏） -->
            <div v-if="!selectionMode" class="flex items-center gap-2">
              <ElButton
                v-if="effectiveButtons.showAdd"
                type="primary"
                :icon="Plus"
                @click="handleAdd"
              >
                {{ $t('common.add') }}
              </ElButton>
              <ElButton
                v-if="effectiveButtons.showExport"
                type="success"
                plain
                :icon="Download"
                @click="handleExport"
              >
                {{ $t('common.export') }}
              </ElButton>
            </div>
          </div>
        </template>

        <!-- 卡片网格 -->
        <div
          v-if="cardDataList.length > 0"
          :style="cardGridStyle"
        >
          <ElCard
            v-for="item in cardDataList"
            :key="String(getRowPk(item, pkField) ?? getRowUiKey(item, pkField))"
            class="card-item h-full cursor-pointer transition-shadow hover:shadow-lg"
            :class="{
              'card-item-selected':
                selectionMode &&
                selectedValues?.has(
                  String(item[effectiveSelectionValueField] ?? ''),
                ),
            }"
            :shadow="listConfig.card.shadow"
            style="border: none"
            @click="handleCardClick(item)"
          >
            <SharedCardBlocksRenderer
              :blocks="listConfig.cardBlocks"
              :row="item"
              :title-field="listConfig.cardTitleField"
              :untitled-text="getRowPkString(item, pkField) || ''"
              :resolve-field-props="resolveListCardFieldProps"
              :resolve-field-meta="resolveListCardFieldMeta"
              :is-user-selector-field="isListCardUserSelectorField"
            >
              <template #cover="{ field, row, isUserAvatar, coverText, rawValue }">
                <template v-if="field">
                  <UserAvatar
                    v-if="isUserAvatar"
                    :user-id="String(rawValue)"
                    :size="40"
                    :font-size="16"
                    :shadow="false"
                    :show-popover="true"
                    auto-load
                    class="flex-shrink-0"
                  />
                  <CardFileImage
                    v-else-if="
                      isCardFileImageField({ field, component: resolveListCardFieldMeta(field).component }) &&
                      getCardFileImageRawValue(row, { field })
                    "
                    :value="getCardFileImageRawValue(row, { field })"
                    :form-code="formCode"
                    :record-pk="getRowPk(row, pkField)"
                    :size="40"
                    class="flex-shrink-0"
                  />
                  <ElAvatar
                    v-else-if="resolveListCardFieldProps(field).showAsAvatar"
                    :size="40"
                    :src="getCardAvatarUrl(row, { field })"
                    class="flex-shrink-0"
                  >
                    {{ String(coverText || '-').charAt(0) }}
                  </ElAvatar>
                  <div
                    v-else-if="coverText"
                    class="bg-primary/10 flex h-10 w-10 flex-shrink-0 items-center justify-center rounded-lg"
                  >
                    <span class="text-primary text-sm font-medium">
                      {{ coverText || '-' }}
                    </span>
                  </div>
                </template>
              </template>

              <template #title="{ text, row, field }">
                <span
                  v-if="
                    field &&
                    isCardFieldFormSelector({
                      field,
                      component: resolveListCardFieldMeta(field).component,
                    }) &&
                    text
                  "
                  class="text-primary inline-flex cursor-pointer items-center gap-1"
                  @click="
                    handleCardFormSelectorClick($event, row, {
                      field,
                      component: resolveListCardFieldMeta(field).component,
                    })
                  "
                >
                  <Link class="h-3 w-3 flex-shrink-0" />
                  {{ text }}
                </span>
                <CardFileImage
                  v-else-if="
                    field &&
                    isCardFileImageField({
                      field,
                      component: resolveListCardFieldMeta(field).component,
                    }) &&
                    getCardFileImageRawValue(row, { field })
                  "
                  :value="getCardFileImageRawValue(row, { field })"
                  :form-code="formCode"
                  :record-pk="getRowPk(row, pkField)"
                />
                <template v-else>{{ text }}</template>
              </template>

              <template #header-extra="{ row }">
                <div
                  v-if="selectionMode"
                  class="ml-2 flex-shrink-0"
                  @click.stop="emit('row-select', row)"
                >
                  <ElCheckbox
                    v-if="selectionMultiple"
                    :model-value="
                      selectedValues?.has(
                        String(row[effectiveSelectionValueField] ?? ''),
                      )
                    "
                  />
                  <ElRadio
                    v-else
                    :model-value="
                      selectedValues?.has(
                        String(row[effectiveSelectionValueField] ?? ''),
                      )
                    "
                    :value="true"
                  />
                </div>
                <div
                  v-else
                  class="ml-2 flex flex-shrink-0 items-center"
                  @click.stop
                >
                  <ElTooltip
                    v-if="effectiveButtons.showApprovalDetail"
                    :content="$t('form-manager.listDesign.approvalDetail')"
                    placement="top"
                  >
                    <ElButton
                      link
                      size="small"
                      @click="handleApprovalDetail(row)"
                    >
                      <Workflow class="h-4 w-4" />
                    </ElButton>
                  </ElTooltip>
                  <ElTag
                    v-if="showWorkflowStatusColumn"
                    class="mr-1 cursor-pointer"
                    size="small"
                    :type="
                      getWorkflowStatusTagType(row._workflow?.status || 'none')
                    "
                    @click="handleApprovalDetail(row)"
                  >
                    {{
                      getWorkflowStatusLabel(row._workflow?.status || 'none')
                    }}
                  </ElTag>
                  <ElTooltip
                    v-if="effectiveButtons.showEdit"
                    :content="$t('common.edit')"
                    placement="top"
                  >
                    <ElButton link size="small" @click="handleEdit(row)">
                      <Edit class="h-4 w-4" />
                    </ElButton>
                  </ElTooltip>
                  <ElTooltip
                    v-if="effectiveButtons.showDelete"
                    :content="$t('common.delete')"
                    placement="top"
                  >
                    <ElButton
                      link
                      size="small"
                      type="danger"
                      @click="handleDelete(row)"
                    >
                      <Trash2 class="h-4 w-4" />
                    </ElButton>
                  </ElTooltip>
                  <ElTooltip
                    v-for="subBtn in listConfig.subTableButtons"
                    :key="subBtn.id"
                    :content="subBtn.buttonText"
                    placement="top"
                  >
                    <ElButton
                      link
                      size="small"
                      :type="subBtn.buttonType || 'primary'"
                      @click="handleOpenSubTable(row, subBtn)"
                    >
                      <IconifyIcon
                        v-if="subBtn.buttonIcon"
                        :icon="subBtn.buttonIcon"
                        class="h-4 w-4"
                      />
                      <span v-else>{{ subBtn.buttonText }}</span>
                    </ElButton>
                  </ElTooltip>
                </div>
              </template>
            </SharedCardBlocksRenderer>
          </ElCard>
        </div>

        <!-- 空状态 -->
        <ElEmpty v-else :description="$t('common.noData')" />

        <!-- 分页 -->
        <template #footer>
          <!-- 游标分页模式 -->
          <div
            v-if="listConfig.card.showPagination && listConfig.card.useCursorPagination"
            class="flex w-full items-center justify-end"
          >
            <ElPagination
              :current-page="cursorVirtualPage"
              :page-size="cardPagination.pageSize"
              :total="cardCursorVirtualTotal"
              :page-sizes="[12, 24, 36, 48]"
              layout="sizes, prev, next"
              background
              size="small"
              @current-change="handleCardCursorPageChange"
              @size-change="handleCardCursorSizeChange"
            />
          </div>
          <!-- 传统分页模式 -->
          <div
            v-else-if="listConfig.card.showPagination"
            class="flex w-full items-center justify-end"
          >
            <ElPagination
              v-model:current-page="cardPagination.current"
              v-model:page-size="cardPagination.pageSize"
              :total="cardPagination.total"
              :page-sizes="[12, 24, 36, 48]"
              :pager-count="7"
              layout="total, sizes, prev, pager, next, jumper"
              background
              size="small"
              @current-change="handleCardPageChange"
              @size-change="handleCardSizeChange"
            />
          </div>
        </template>
      </FormDataListCardShell>
      </div>
      <div
        v-for="vid in renderedAltViewIds"
        :key="vid"
        v-show="!tabsKeepAlive || vid === activeViewTabId"
        class="h-full min-h-0"
      >
        <FormDataList
          v-if="getTabViewById(vid)?.type === 'list'"
          :form-code="formCode"
          :view-id="vid"
          :view-config="(getTabViewById(vid)?.config as Record<string, any>) || {}"
          :use-export-config="useExportConfig"
          :show-margin="showMargin"
          :height-offset="listShellHeightOffset"
          hide-view-tabs
        />
        <FormPage
          v-else-if="getTabViewById(vid)?.type === 'form'"
          class="min-h-0 h-full flex-1"
          :form-code="formCode"
          :view-id="vid"
          :form-view-config="(getTabViewById(vid)?.config as FormViewFormConfig)"
          standalone
        />
        <FormDataKanban
          v-else-if="getTabViewById(vid)?.type === 'kanban'"
          :form-code="formCode"
          :view-id="vid"
          :view-config="(getTabViewById(vid)?.config as Record<string, any>) || {}"
        />
        <FormDataGantt
          v-else-if="getTabViewById(vid)?.type === 'gantt'"
          :form-code="formCode"
          :view-id="vid"
          :view-config="(getTabViewById(vid)?.config as Record<string, any>) || {}"
          :height-offset="listShellHeightOffset"
        />
        <FormDataCalendar
          v-else-if="getTabViewById(vid)?.type === 'calendar'"
          :form-code="formCode"
          :view-id="vid"
          :view-config="(getTabViewById(vid)?.config as Record<string, any>) || {}"
          :height-offset="listShellHeightOffset"
        />
        <FormDataDataSourceList
          v-else-if="getTabViewById(vid)?.type === 'dataSource'"
          :form-code="formCode"
          :view-id="vid"
          :view-config="(getTabViewById(vid)?.config as Record<string, any>) || {}"
          :height-offset="listShellHeightOffset"
        />
      </div>
        </div>
      </div>
    </template>

    <FormDataDialog
      v-if="formMeta && usesModalContainer"
      v-model="showFormDialog"
      :mode="dialogMode"
      :form-code="formCode"
      :form-config="formMeta.form_config"
      :edit-id="editingId"
      :pk-field="pkField"
      :view-id="props.viewId"
      :container-type="
        listConfig.containerType === 'dialog' ? 'dialog' : 'drawer'
      "
      :dialog-config="listConfig.dialog"
      :drawer-config="listConfig.drawer"
      :show-confirm-button="listConfig.showConfirmButton"
      :after-save-action="listConfig.afterSaveAction"
      :form-type="formMeta.form_type"
      :enable-start-workflow-on-add="listConfig.enableStartWorkflowOnAdd"
      :bound-workflows="boundWorkflows"
      :default-form-data="props.defaultFormData"
      @saved="handleFormSaved"
    />

    <FormApprovalDetailDrawer
      v-if="props.formCode"
      v-model="showApprovalDetailDrawer"
      :form-code="props.formCode"
      :form-data-id="approvalDetailFormDataId"
      :size="listConfig.approvalDetailDrawerSize"
      @success="handleApprovalDetailSuccess"
      @view-form="handleApprovalDetailViewForm"
    />

    <ExportConfigDialog
      v-if="formMeta && sourceListConfig.columns"
      v-model="showExportDialog"
      :columns="flattenListColumns(sourceListConfig.columns || [])"
      :has-sub-tables="formMeta.sub_tables && formMeta.sub_tables.length > 0"
      :image-fields="exportImageFields"
      @confirm="handleConfirmExport"
    />

    <!-- 导出进度对话框 -->
    <ExportProgressDialog
      v-model="showExportProgressDialog"
      :form-code="formCode"
      :export-config="exportProgressConfig"
      @completed="handleExportCompleted"
      @error="handleExportError"
    />

    <!-- 导入对话框 -->
    <ImportDialog
      ref="importDialogRef"
      :form-code="formCode"
      :form-fields="importFormFields"
      :before-import="handleImportBefore"
      @success="handleImportSuccess"
      @fail="handleImportFail"
    />

    <!-- 图片预览 -->
    <Teleport to="body">
      <ElImageViewer
        v-if="showImageViewer"
        :url-list="previewImages"
        :initial-index="0"
        :z-index="IMAGE_PREVIEW_Z_INDEX"
        @close="showImageViewer = false"
      />
    </Teleport>

    <!-- 页面查看弹窗 -->
    <PageViewDialog
      v-model="pageViewVisible"
      :page-code="currentPageCode"
      :title="currentPageTitle"
      :width="currentPageWidth"
      :fullscreen="currentPageFullscreen"
      :row-data="currentPageRowData"
    />

    <!-- 子表单容器 -->
    <SubTableFormContainer
      v-if="
        currentSubTableButton &&
        currentSubTableButton.containerType !== 'layout'
      "
      v-model="showSubTableContainer"
      :button-config="currentSubTableButton"
      :main-record-id="currentMainRecordId"
      @closed="handleSubTableClosed"
    />

    <!-- 生成单据弹窗 -->
    <GenerateDocumentDialog
      v-model="showGenerateDocumentDialog"
      :form-code="formMeta?.code || ''"
      :form-data-id="getRowPkString(currentGenerateDocumentRow, pkField) || ''"
      :template-ids="currentGenerateDocumentTemplateIds"
      :auto-refresh="currentGenerateDocumentAutoRefresh"
    />

    <!-- 关联表单详情弹窗 -->
    <ZqDialog
      v-model="showRelatedFormDialog"
      :title="relatedFormDialogTitle"
      width="1200px"
      :show-footer="false"
      destroy-on-close
      class="h-[90%]"
    >
      <div v-loading="relatedFormLoading" class="600px">
        <ElForm
          v-if="relatedFormMeta && !relatedFormLoading"
          :model="relatedFormData"
          :label-width="`${relatedFormConf.labelWidth || 100}px`"
          :label-position="relatedFormConf.labelPosition || 'right'"
          :size="relatedFormConf.size || 'default'"
        >
          <PreviewItem
            v-for="item in relatedFormConf.items"
            :key="item.id"
            :item="item"
            :model-value="relatedFormData"
            :is-edit="true"
            :form-readonly="true"
            :field-permissions="relatedFormFieldPermissions"
            :form-code="relatedFormCode"
            :edit-id="relatedRecordId"
          />
        </ElForm>
      </div>
    </ZqDialog>
  </div>
</template>

<style scoped>
.form-data-list {
  display: flex;
  flex-direction: column;
}

/* 行操作按钮容器 */
.row-actions {
  display: flex;
  align-items: center;
  justify-content: center;
  flex-wrap: nowrap;
}

/* 修复更多按钮下拉菜单的对齐问题 */
.row-actions .el-dropdown {
  display: inline-flex;
  align-items: center;
}

/* 选择模式下的行样式 */
.selection-row-hover {
  cursor: pointer;
}

.selection-row-hover:hover {
  background-color: var(--el-fill-color-light) !important;
}

.selection-row-selected {
  cursor: pointer;
  background-color: var(--el-color-primary-light-9) !important;
}

.selection-row-selected:hover {
  background-color: var(--el-color-primary-light-8) !important;
}

/* 选择模式下不可选的行（置灰） */
.selection-row-disabled {
  cursor: not-allowed;
  color: var(--el-text-color-placeholder) !important;
  opacity: 0.55;
}

.selection-row-disabled:hover {
  background-color: transparent !important;
}

/* 卡片选择模式下的样式 */
.card-item-selected {
  border: 2px solid var(--el-color-primary) !important;
  background-color: var(--el-color-primary-light-9);
}

.card-item-selected:hover {
  background-color: var(--el-color-primary-light-8);
}
</style>
