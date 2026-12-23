<script lang="ts" setup>
import { ZqCollapsePanel, ZqTabs, type ZqTabItem } from '@zq/ui';
import type {
  FormLifecycleActionConfig,
  FormLifecycleActionType,
} from '#/components/form-design/store/formDesignStore';
import {
  normalizeListButtonHooks,
  type ListButtonHook,
} from '../types/list-button-hook';
import type { DocumentTemplateListItem } from '#/api/online-dev/document-generator';
import type { PrintParamField, PrintTemplateListItem } from '#/api/online-dev/print-manager';
import type { PublishedFormSimple } from '#/api/online-dev/form-manager';

import { computed, onMounted, ref, watch } from 'vue';

import {
  GripVertical,
  PanelLeft,
  Search,
  TableProperties,
  Trash2,
} from '@vben/icons';
import { $t } from '@vben/locales';

import { ArrowDown, ArrowRight } from '@element-plus/icons-vue';
import {
  ElButton,
  ElCheckbox,
  ElCheckboxGroup,
  ElForm,
  ElFormItem,
  ElIcon,
  ElInput,
  ElInputNumber,
  ElOption,
  ElRadio,
  ElRadioGroup,
  ElScrollbar,
  ElSelect,
  ElSwitch,
  ElTag,
  ElDatePicker,
  ElMessage,
} from 'element-plus';
import draggable from 'vuedraggable';

import { getDictItemByCodeApi } from '#/api/core/dict';
import { getTemplatesByFormCodeApi } from '#/api/online-dev/document-generator';
import {
  getPrintTemplateListApi,
} from '#/api/online-dev/print-manager';
import {
  fetchMergedPrintParamSchema,
  warnPrintParamSchemaAllFailed,
  warnPrintParamSchemaPartialFailure,
} from '#/composables/usePrintButtonParamSchema';
import PrintParamPresetForm from '#/components/print-runtime/PrintParamPresetForm.vue';
import {
  syncPrintPresetMappings,
} from '#/utils/print-param-schema';
import { collectListParamFields } from '../utils/collectListScriptFields';
import {
  getFormByCodeApi,
  getPublishedFormsSimpleApi,
} from '#/api/online-dev/form-manager';
import { getPageListApi } from '#/api/online-dev/page-manager';
import { ZqIconPicker } from '#/components/zq-form/zq-icon-picker';


import { useAppContextStore } from '#/store/app-context';
import {
  canUseSidebarTreeStyle,
  enrichSelectorFilterField,
  inferDefaultSidebarDisplayStyle,
  isSidebarOptionsTreeStyle,
  type SidebarDisplayStyle,
} from '#/views/online-dev/form-render/utils/list-filter-fields';

import { extractFormFieldOptions } from '../utils/extractFormDesignFields';
import { generateDisplayField } from '../utils/list-field-display';
import { normalizeCustomButtons } from '../utils/normalizeCustomButtons';
import {
  buildLegacyFixedCardFields,
  createCardTemplateBlocks,
  createDefaultListFixedCardFields,
  normalizeListCardBlocks,
  type FormViewCardBlock,
} from '../utils/card-blocks';
import SharedCardBlocksDesigner from './card-blocks/SharedCardBlocksDesigner.vue';
import ListDisplaySettingsPanel from './ListDisplaySettingsPanel.vue';
import type { ListDisplaySettingsModel } from './ListDisplaySettingsPanel.vue';
import ListHeaderDesignPanel from './ListHeaderDesignPanel.vue';
import ListButtonHooksPanel from './ListButtonHooksPanel.vue';
import ListColumnCellPopoverConfig from './ListColumnCellPopoverConfig.vue';
import {
  createDefaultListCellPopoverConfig,
  normalizeListCellPopoverConfig,
  toPersistedListCellPopoverConfig,
} from '../types/list-column';
import ActionHookConfigFields from './ActionHookConfigFields.vue';
import ViewFormSettingsPanel from './ViewFormSettingsPanel.vue';
import {
  applyViewFormSettingsToListSettings,
  extractViewFormSettingsFromListConfig,
} from '../utils/view-form-settings';
import {
  extractHeaderStructureFromTree,
  filterListColumnTree,
  flattenListColumns,
  isFlatHeaderTree,
  mapListColumnTree,
  mergeHeaderWithLeafConfigs,
  normalizeListColumns,
  removeFieldFromListColumnTree,
  serializeListColumnGroup,
} from '#/utils/list-column-tree';
import {
  isListColumnGroup,
  type ListColumnLeaf,
  type ListColumnNode,
} from '#/views/online-dev/form-manager/types/list-column';
import type { FormViewItem } from '../views/types';
import {
  createDefaultViewTabsConfig,
  normalizeViewTabsConfig,
} from '../views/types';
import { FORM_VIEW_REGISTRY } from '../views/registry';

// 从表单设计获取的字段数据
const props = defineProps<{
  embedded?: boolean;
  formCode?: string;
  formFields?: any[];
  formType?: 'normal' | 'workflow';
  /** 主表业务主键字段名 */
  pkField?: string;
  /** 当前表单下全部视图（用于 Tab 多选） */
  availableViews?: FormViewItem[];
  /** 当前正在编辑的 list 视图 id（开启 Tab 时默认勾选自身） */
  currentViewId?: string;
  subTables?: Array<{
    alias?: string;
    foreignKey: string;
    relatedField?: string;
    tableName: string;
  }>;
}>();

// 是否是流程表单
const isWorkflowForm = computed(() => props.formType === 'workflow');

/** 审批详情按钮 / 状态列是否已由配置或用户显式设置（避免初始 false 覆盖流程表单默认开） */
const approvalDetailExplicit = ref(false);
const workflowStatusColumnExplicit = ref(false);

const resolvedPkField = computed(() => props.pkField || 'id');

// 确保有数据，避免为空报错
const availableFields = computed(() => props.formFields || []);

// 查询字段配置 (左侧表格数据)
const queryFields = ref<any[]>([]);

// 列表固定按钮操作钩子
const buttonHooks = ref<ListButtonHook[]>([]);

// 分栏模式：侧边筛选字段
const sidebarFilterFields = ref<any[]>([]);

// 列表字段配置：列表设计（平铺）+ 表头设计（树形）
const listLeafConfigs = ref<ListColumnLeaf[]>([]);
const headerColumnTree = ref<ListColumnNode[]>([]);
const listFieldConfigTab = ref<'header' | 'list'>('list');

const listFieldTabItems = computed<ZqTabItem[]>(() => [
  {
    key: 'list',
    label: $t('form-manager.listDesign.listDesignTab'),
  },
  {
    key: 'header',
    label: $t('form-manager.listDesign.headerDesignTab'),
  },
]);

function getMergedListColumns(): ListColumnNode[] {
  return mergeHeaderWithLeafConfigs(
    headerColumnTree.value,
    listLeafConfigs.value,
  );
}

function syncHeaderTreeWithLeafConfigs() {
  const leafFields = new Set(listLeafConfigs.value.map((item) => item.field));
  const labelMap = new Map(
    listLeafConfigs.value.map((item) => [item.field, item.label]),
  );

  headerColumnTree.value = filterListColumnTree(
    headerColumnTree.value,
    (leaf) => leafFields.has(leaf.field),
  );

  headerColumnTree.value = mapListColumnTree(
    headerColumnTree.value,
    (node) => {
      if (isListColumnGroup(node)) return node;
      return {
        ...node,
        label: labelMap.get(node.field) || node.label,
      };
    },
  );

  const fieldsInTree = new Set(
    flattenListColumns(headerColumnTree.value).map((item) => item.field),
  );

  for (const config of listLeafConfigs.value) {
    if (!fieldsInTree.has(config.field)) {
      headerColumnTree.value.push({
        type: 'field',
        field: config.field,
        label: config.label,
      });
      fieldsInTree.add(config.field);
    }
  }

  if (isFlatHeaderTree(headerColumnTree.value)) {
    const orderMap = new Map(
      listLeafConfigs.value.map((item, index) => [item.field, index]),
    );
    headerColumnTree.value = [...headerColumnTree.value].sort((a, b) => {
      const aIndex =
        orderMap.get((a as ListColumnLeaf).field) ?? Number.MAX_SAFE_INTEGER;
      const bIndex =
        orderMap.get((b as ListColumnLeaf).field) ?? Number.MAX_SAFE_INTEGER;
      return aIndex - bIndex;
    });
  }
}

function loadListColumnsFromData(cols: any[]) {
  const restored = restoreColumnsTreeFromData(cols);
  listLeafConfigs.value = flattenListColumns(restored) as ListColumnLeaf[];
  headerColumnTree.value = extractHeaderStructureFromTree(restored);
  syncHeaderTreeWithLeafConfigs();
  // 二次进入：表单数据选择器已开启「显示关联字段」时预加载选项
  for (const col of listLeafConfigs.value) {
    if (col.isFormDataSelector && col.showDisplayName && col.formCode) {
      void loadFormDataDisplayFieldOptions(col);
    }
  }
}

// 右侧 Checkbox 选中的值 (用于同步状态)
const selectedQueryFieldKeys = computed({
  get: () => queryFields.value.map((item) => item.field),
  set: (val) => {
    // 这里 set 主要用于处理全选等逻辑，实际增删通过 change 事件单独处理更可控
    // 但为了配合 ElCheckboxGroup v-model，我们需要处理值的变化
    const currentKeys = queryFields.value.map((item) => item.field);
    // 找出新增的
    val.forEach((key) => {
      if (!currentKeys.includes(key)) {
        const field = availableFields.value.find((f) => f.field === key);
        if (field) addQueryField(field);
      }
    });
    // 找出移除的
    currentKeys.forEach((key) => {
      if (!val.includes(key)) {
        const index = queryFields.value.findIndex((item) => item.field === key);
        if (index !== -1) removeQueryField(index);
      }
    });
  },
});

const selectedListColumnKeys = computed({
  get: () => listLeafConfigs.value.map((item) => item.field),
  set: (val) => {
    const currentKeys = listLeafConfigs.value.map((item) => item.field);
    val.forEach((key) => {
      if (!currentKeys.includes(key)) {
        const field = availableFields.value.find((f) => f.field === key);
        if (field) addListColumn(field);
      }
    });
    currentKeys.forEach((key) => {
      if (!val.includes(key)) {
        removeListColumnByField(key);
      }
    });
  },
});

const isQueryAllSelected = computed({
  get: () =>
    availableFields.value.length > 0 &&
    selectedQueryFieldKeys.value.length === availableFields.value.length,
  set: (val) => {
    selectedQueryFieldKeys.value = val
      ? availableFields.value.map((item) => item.field)
      : [];
  },
});

const isQueryIndeterminate = computed(() => {
  return (
    selectedQueryFieldKeys.value.length > 0 &&
    selectedQueryFieldKeys.value.length < availableFields.value.length
  );
});

const isListAllSelected = computed({
  get: () =>
    availableFields.value.length > 0 &&
    selectedListColumnKeys.value.length === availableFields.value.length,
  set: (val) => {
    selectedListColumnKeys.value = val
      ? availableFields.value.map((item) => item.field)
      : [];
  },
});

const isListIndeterminate = computed({
  get: () =>
    selectedListColumnKeys.value.length > 0 &&
    selectedListColumnKeys.value.length < availableFields.value.length,
  set: () => {}, // dummy setter
});

/** 分栏模式：侧栏 + 顶部查询字段并集（互斥，同一字段只出现一处） */
const selectedSplitFilterFieldKeys = computed({
  get: () => [
    ...sidebarFilterFields.value.map((item) => item.field),
    ...queryFields.value.map((item) => item.field),
  ],
  set: (val) => {
    const currentKeys = new Set(selectedSplitFilterFieldKeys.value);
    val.forEach((key) => {
      if (!currentKeys.has(key)) {
        const field = availableFields.value.find((f) => f.field === key);
        if (field) addSplitFilterField(field);
      }
    });
    currentKeys.forEach((key) => {
      if (!val.includes(key)) {
        removeFieldFromSplitFilters(key);
      }
    });
  },
});

const isSplitFilterAllSelected = computed({
  get: () =>
    availableFields.value.length > 0 &&
    selectedSplitFilterFieldKeys.value.length === availableFields.value.length,
  set: (val) => {
    selectedSplitFilterFieldKeys.value = val
      ? availableFields.value.map((item) => item.field)
      : [];
  },
});

const isSplitFilterIndeterminate = computed(() => {
  return (
    selectedSplitFilterFieldKeys.value.length > 0 &&
    selectedSplitFilterFieldKeys.value.length < availableFields.value.length
  );
});

/** 分栏模式：查询配置 UI 统一列表（保持拖拽/改位置后的显示顺序） */
const splitFilterUnifiedList = ref<any[]>([]);

function tagSplitFilterPlacement(
  field: any,
  placement: 'sidebar' | 'top',
) {
  field._placement = placement;
  return field;
}

function syncSplitFilterUnifiedFromStores() {
  splitFilterUnifiedList.value = [
    ...sidebarFilterFields.value.map((f) =>
      tagSplitFilterPlacement(f, 'sidebar'),
    ),
    ...queryFields.value.map((f) => tagSplitFilterPlacement(f, 'top')),
  ];
}

function applySplitFilterStoresFromUnified() {
  sidebarFilterFields.value = splitFilterUnifiedList.value.filter(
    (f) => f._placement === 'sidebar',
  );
  queryFields.value = splitFilterUnifiedList.value.filter(
    (f) => f._placement === 'top',
  );
}

const isTableListMode = computed(
  () =>
    listSettings.value.listType === 'table' ||
    (listSettings.value.listType === 'split' &&
      listSettings.value.split.rightListType === 'table'),
);

const isCardListMode = computed(
  () =>
    listSettings.value.listType === 'card' ||
    (listSettings.value.listType === 'split' &&
      listSettings.value.split.rightListType === 'card'),
);

// 列表属性配置
const listSettings = ref({
  // 列表类型：table、card 或 split（分栏筛选）
  listType: 'table' as 'card' | 'split' | 'table',
  // 分栏布局配置
  split: {
    rightListType: 'table' as 'card' | 'table',
    width: 280,
    minWidth: 220,
    maxWidth: 400,
    collapsible: true,
    defaultCollapsed: false,
    submitMode: 'auto' as 'auto' | 'manual',
    showReset: true,
    showRightSearch: false,
    title: '',
  },
  // 容器类型：dialog、drawer、page 或 layout
  containerType: 'drawer' as 'dialog' | 'drawer' | 'layout' | 'page',
  // Table 属性
  table: {
    showPagination: true,
    useCursorPagination: false,
    pageSize: 20,
    showIndex: true,
    showSelection: true,
    stripe: true,
    border: true, // 默认开启边框以支持列宽拖拽
    size: 'default' as 'default' | 'large' | 'small',
    height: 'auto', // auto, 400, 500, 600 等
    // 排序规则（支持多字段排序）
    defaultSort: [] as Array<{
      field: string;
      order: 'asc' | 'desc';
    }>,
    // 默认过滤条件
    defaultFilterMode: 'conditions' as 'conditions' | 'sql',
    defaultFilterSql: '',
    defaultFilterLogic: 'and' as 'and' | 'or',
    defaultFilters: [] as Array<{
      field: string;
      operator: 'eq' | 'ne' | 'gt' | 'gte' | 'lt' | 'lte' | 'like' | 'in' | 'null' | 'not_null';
      value: string;
      valueType?: 'fixed' | 'variable';
      valueVariable?: 'currentDeptId' | 'currentUserId';
    }>,
    // 表尾统计配置
    showSummary: false,
    summaryType: 'sum' as 'avg' | 'count' | 'max' | 'min' | 'sum',
    summaryPrecision: 2,
  },
  // Dialog 属性
  dialog: {
    width: '800px',
    fullscreen: false,
    draggable: true,
    closeOnClickModal: true,
    closeOnPressEscape: true,
  },
  // Drawer 属性
  drawer: {
    size: '800px',
    direction: 'rtl' as 'btt' | 'ltr' | 'rtl' | 'ttb',
    withHeader: true,
    closeOnClickModal: true,
    closeOnPressEscape: true,
  },
  // Page 属性
  page: {
    showBackButton: true,
    openInNewTab: true,
  },
  // Layout 属性（在系统布局中显示）
  layout: {
    showBackButton: true,
    renderMode: 'condition' as 'condition' | 'route', // 渲染模式：route-路由渲染，condition-条件渲染
  },
  // 按钮显示
  buttons: {
    showAdd: true,
    showEdit: true,
    showDelete: true,
    showView: true,
    showExport: true,
    showImport: false,
    showBatchDelete: true,
    // 未显式配置时由 isWorkflowForm 推导（见 applyWorkflowApprovalDefaults）
    showApprovalDetail: false,
  },
  // 流程表单审批状态列（未显式配置时由 isWorkflowForm 推导）
  showWorkflowStatusColumn: false,
  // 审批详情侧边栏宽度
  approvalDetailDrawerSize: '90%',
  // Card 属性
  card: {
    columns: 4, // 每行显示数量 (1-6)
    gap: 16, // 卡片间距 (px)
    shadow: 'hover' as 'always' | 'hover' | 'never',
    pageSize: 12, // 每页数量
    showPagination: true, // 显示分页
    useCursorPagination: false,
  },
  // 卡片区块（权威）
  cardBlocks: createCardTemplateBlocks('classic') as FormViewCardBlock[],
  cardTitleField: '',
  // 卡片字段映射（旧结构镜像）
  cardFields: createDefaultListFixedCardFields(),
  // 新增/编辑时显示确认按钮（流程表单默认关闭，其他类型默认打开）
  showConfirmButton: true,
  // 保存后行为：close-关闭返回列表, editMode-切换编辑模式, continueAdd-清空继续新增
  afterSaveAction: 'close' as 'close' | 'continueAdd' | 'editMode',
  // 新增时可发起流程（仅流程表单有效，流程表单默认打开）
  enableStartWorkflowOnAdd: false,
  // 子表操作按钮（用于打开子表独立表单）
  subTableButtons: [] as Array<{
    buttonIcon?: string; // 按钮图标
    buttonText: string; // 按钮文本
    buttonType?:
      | 'danger'
      | 'default'
      | 'info'
      | 'primary'
      | 'success'
      | 'warning';
    containerConfig: {
      direction?: 'btt' | 'ltr' | 'rtl' | 'ttb';
      fullscreen?: boolean;
      // Layout 配置
      renderMode?: 'condition' | 'route';
      // Drawer 配置
      size?: string;
      // Dialog 配置
      width?: string;
    };
    containerType: 'dialog' | 'drawer' | 'layout'; // 容器类型
    foreignKeyField?: string; // 外键字段名（自动从子表配置获取）
    id: string;
    sort: number;
    subFormCode: string; // 子表独立表单编码
    subTableName: string; // 子表名（对应数据源配置中的子表）
  }>,
  // 自定义按钮
  customButtons: [] as Array<{
    actionConfig: FormLifecycleActionConfig & {
      apiHeaders?: Record<string, string>;
      apiMethod?: 'DELETE' | 'GET' | 'POST' | 'PUT';
      apiParams?: Record<string, any>;
      apiUrl?: string;
      confirmMessage?: string;
      confirmTitle?: string;
      dialogFullscreen?: boolean;
      dialogTitle?: string;
      dialogWidth?: string;
      errorMessage?: string;
      eventName?: string;
      pageCode?: string;
      reloadAfterSuccess?: boolean;
      successMessage?: string;
      templateIds?: string[];
      /** 打印模板 ID（与 generate_document 的 templateIds 分离，避免串绑） */
      printTemplateIds?: string[];
      /** 打印默认参数（打开运行态时预填） */
      printParams?: Record<string, unknown>;
      autoRefresh?: boolean;
    };
    actionType:
      | FormLifecycleActionType
      | 'generate_document'
      | 'print_template'
      | 'link'
      | 'page';
    badge?: number | string;
    badgeType?: 'danger' | 'info' | 'primary' | 'success' | 'warning';
    circle?: boolean;
    // 状态控制
    disabled?: boolean;
    disabledCondition?: string;
    icon: string;
    id: string;
    link?: boolean;
    loading?: boolean;
    name: string;
    permissionCode?: string;
    // 样式属性
    plain?: boolean;
    position: 'row' | 'toolbar' | 'tools';
    round?: boolean;
    showCondition?: string;
    size?: 'default' | 'large' | 'small';
    sort: number;
    text?: boolean;
    // 提示和徽标
    tooltip?: string;
    type: 'danger' | 'default' | 'info' | 'primary' | 'success' | 'warning';
  }>,
  // 树形表格配置
  tree: {
    enabled: false, // 是否启用树形表格
    parentField: 'parent_id', // 父节点字段名（可选择其他字段）
    lazy: false, // 是否懒加载（关闭时一次加载全部，开启时按需加载子节点）
    defaultExpandAll: false, // 默认展开所有（仅非懒加载模式有效）
    indent: 16, // 缩进像素
    checkStrictly: false, // 父子节点不关联选择
  },
  // 列表页顶部视图 Tab 切换
  viewTabs: createDefaultViewTabsConfig(),
});

function applyWorkflowApprovalDefaults() {
  if (!approvalDetailExplicit.value) {
    listSettings.value.buttons.showApprovalDetail = isWorkflowForm.value;
  }
  if (!workflowStatusColumnExplicit.value) {
    listSettings.value.showWorkflowStatusColumn = isWorkflowForm.value;
  }
}

watch(
  isWorkflowForm,
  () => {
    applyWorkflowApprovalDefaults();
  },
  { immediate: true },
);

const viewTabOptions = computed(() => {
  const views = props.availableViews || [];
  return [...views]
    .sort((a, b) => a.sort - b.sort)
    .map((view) => ({
      id: view.id,
      name: view.name,
      typeLabel: $t(
        FORM_VIEW_REGISTRY[view.type]?.labelKey || 'form-manager.views.types.list',
      ),
    }));
});

const showViewTabsConfig = computed(
  () => (props.availableViews?.length ?? 0) > 0,
);

watch(
  () => listSettings.value.viewTabs.enabled,
  (enabled) => {
    if (
      enabled &&
      listSettings.value.viewTabs.viewIds.length === 0 &&
      props.currentViewId
    ) {
      listSettings.value.viewTabs.viewIds = [props.currentViewId];
    }
  },
);

const viewFormSettings = computed({
  get: () => extractViewFormSettingsFromListConfig(listSettings.value),
  set: (value) => applyViewFormSettingsToListSettings(listSettings.value, value),
});

const listDisplaySettings = computed({
  get: (): ListDisplaySettingsModel => ({
    listType: listSettings.value.listType,
    split: listSettings.value.split,
    table: { ...listSettings.value.table },
    card: { ...listSettings.value.card },
    tree: { ...listSettings.value.tree },
  }),
  set: (value: ListDisplaySettingsModel) => {
    listSettings.value.listType = value.listType;
    listSettings.value.split = { ...listSettings.value.split, ...value.split };
    listSettings.value.table = {
      ...listSettings.value.table,
      ...value.table,
      summaryType:
        (value.table?.summaryType as typeof listSettings.value.table.summaryType) ??
        listSettings.value.table.summaryType,
    };
    listSettings.value.card = {
      ...listSettings.value.card,
      ...value.card,
    };
    if (value.tree) {
      listSettings.value.tree = {
        ...listSettings.value.tree,
        ...value.tree,
      };
    }
  },
});

const activeTab = ref('query');

// Tabs 配置（固定三个：查询字段 / 列表字段 / 列表属性）
const tabItems = computed<ZqTabItem[]>(() => [
  {
    key: 'query',
    label: $t('form-manager.listDesign.queryTab'),
    icon: undefined,
  },
  {
    key: 'columns',
    label: $t('form-manager.listDesign.listTab'),
    icon: undefined,
  },
  {
    key: 'properties',
    label: $t('form-manager.listDesign.propertyTab'),
    icon: undefined,
  },
]);

watch(
  () => listSettings.value.listType,
  (type, prevType) => {
    if (type !== 'split' && activeTab.value === 'sidebar') {
      activeTab.value = 'query';
    }
    if (type === 'split') {
      dedupeSplitFilterFields();
      if (!listSettings.value.split.showRightSearch) {
        migrateTopFiltersToSidebar();
      } else {
        syncSplitFilterUnifiedFromStores();
      }
    } else if (prevType === 'split') {
      migrateSidebarFiltersToQuery();
    }
  },
);

watch(
  () => listSettings.value.split.showRightSearch,
  (enabled) => {
    if (listSettings.value.listType !== 'split' || enabled) return;
    migrateTopFiltersToSidebar();
  },
);

function removeQueryField(index: number) {
  queryFields.value.splice(index, 1);
}

function removeSidebarFilterField(index: number) {
  sidebarFilterFields.value.splice(index, 1);
}

function removeFieldFromSplitFilters(fieldName: string) {
  splitFilterUnifiedList.value = splitFilterUnifiedList.value.filter(
    (f) => f.field !== fieldName,
  );
  applySplitFilterStoresFromUnified();
}

/** 同一字段不可同时出现在侧栏与顶部；冲突时以顶部 queryFields 为准 */
function dedupeSplitFilterFields() {
  const queryNames = new Set(queryFields.value.map((f) => f.field));
  sidebarFilterFields.value = sidebarFilterFields.value.filter(
    (f) => !queryNames.has(f.field),
  );
  if (splitFilterUnifiedList.value.length === 0) return;
  splitFilterUnifiedList.value = splitFilterUnifiedList.value.filter(
    (f) => f._placement !== 'sidebar' || !queryNames.has(f.field),
  );
  applySplitFilterStoresFromUnified();
}

function migrateTopFiltersToSidebar() {
  for (const qf of [...queryFields.value]) {
    if (!sidebarFilterFields.value.some((f) => f.field === qf.field)) {
      sidebarFilterFields.value.push({
        ...qf,
        sidebarDisplayStyle:
          qf.sidebarDisplayStyle ||
          inferDefaultSidebarDisplayStyle(qf),
        facetShowSearch: qf.facetShowSearch ?? true,
        facetShowCheckbox: qf.facetShowCheckbox ?? true,
        facetHeightMode: qf.facetHeightMode === 'fill' ? 'fill' : 'fixed',
        facetMaxHeight: qf.facetMaxHeight ?? 160,
      });
    }
  }
  queryFields.value = [];
  syncSplitFilterUnifiedFromStores();
}

/** 离开分栏模式：侧栏筛选字段合并回顶部 queryFields（Table/Card 仅认 queryFields） */
function stripSidebarFilterMeta(field: any) {
  const {
    sidebarDisplayStyle: _s,
    facetShowSearch: _fs,
    facetShowCheckbox: _fc,
    facetHeightMode: _fh,
    facetMaxHeight: _fm,
    _placement: _p,
    ...rest
  } = field;
  return rest;
}

function migrateSidebarFiltersToQuery() {
  const existing = new Set(queryFields.value.map((f) => f.field));
  for (const sf of sidebarFilterFields.value) {
    if (!existing.has(sf.field)) {
      queryFields.value.push(stripSidebarFilterMeta(sf));
    }
  }
  sidebarFilterFields.value = [];
}

function addSplitFilterField(field: any) {
  if (
    sidebarFilterFields.value.some((f) => f.field === field.field) ||
    queryFields.value.some((f) => f.field === field.field)
  ) {
    return;
  }
  addSidebarFilterField(field);
  const added = sidebarFilterFields.value.find((f) => f.field === field.field);
  if (added) {
    splitFilterUnifiedList.value.push(tagSplitFilterPlacement(added, 'sidebar'));
  }
}

function onSplitFilterPlacementChange(
  element: any,
  placement: 'sidebar' | 'top',
) {
  if (placement === 'top' && !listSettings.value.split.showRightSearch) {
    return;
  }
  if (element._placement === placement) return;

  if (placement === 'sidebar') {
    element.sidebarDisplayStyle =
      element.sidebarDisplayStyle ||
      inferDefaultSidebarDisplayStyle(element);
    element.facetShowSearch = element.facetShowSearch ?? true;
    element.facetShowCheckbox = element.facetShowCheckbox ?? true;
    element.facetHeightMode =
      element.facetHeightMode === 'fill' ? 'fill' : 'fixed';
    element.facetMaxHeight = element.facetMaxHeight ?? 160;
  } else {
    element.width = element.width ?? 6;
    element.hidden = element.hidden ?? false;
    element.showTime = element.showTime ?? false;
  }

  element._placement = placement;
  applySplitFilterStoresFromUnified();
}

function removeUnifiedSplitFilterField(element: any) {
  removeFieldFromSplitFilters(element.field);
}

function removeListColumnByField(fieldName: string) {
  listLeafConfigs.value = listLeafConfigs.value.filter(
    (item) => item.field !== fieldName,
  );
  headerColumnTree.value = removeFieldFromListColumnTree(
    headerColumnTree.value,
    fieldName,
  );
  removeCardFieldByFieldName(fieldName);
}

function removeListColumn(index: number) {
  const leaf = listLeafConfigs.value[index];
  if (leaf?.field) {
    removeListColumnByField(leaf.field);
  }
}

// 卡片选中字段（提前声明，供 removeCardFieldByFieldName / setData 使用）
const selectedCardFieldKey = ref<null | string>(null);

// 根据字段名清除卡片区块中引用该字段的配置
function removeCardFieldByFieldName(fieldName: string) {
  if (!fieldName) return;
  listSettings.value.cardBlocks = listSettings.value.cardBlocks.map((block) => {
    const next = { ...block };
    if (next.coverField === fieldName) next.coverField = '';
    if (next.subtitleField === fieldName) next.subtitleField = '';
    if (next.field === fieldName) next.field = '';
    if (next.leftField === fieldName) next.leftField = '';
    if (next.rightField === fieldName) next.rightField = '';
    if (Array.isArray(next.fields)) {
      next.fields = next.fields.filter((f) => f !== fieldName);
    }
    return next;
  });
  if (listSettings.value.cardTitleField === fieldName) {
    listSettings.value.cardTitleField = '';
  }
  if (selectedCardFieldKey.value === fieldName) {
    selectedCardFieldKey.value = null;
  }
  listSettings.value.cardFields = buildLegacyFixedCardFields(
    listSettings.value.cardBlocks,
    listSettings.value.cardTitleField,
  );
}

// 页面列表管理
const appContextStore = useAppContextStore();
const publishedPages = ref<Array<{ code: string; name: string }>>([]);
const pagesLoading = ref(false);

// 加载已发布的页面列表
async function loadPublishedPages() {
  try {
    pagesLoading.value = true;
    const params: any = {
      page: 1,
      pageSize: 100,
      status: 'published',
    };

    // 只有当 applicationId 存在时才添加
    if (appContextStore.currentApp?.id) {
      params.applicationId = appContextStore.currentApp.id;
    }

    console.log('加载页面列表，参数:', params);
    const res = await getPageListApi(params);
    console.log('页面列表响应:', res);

    if (res && Array.isArray(res.items)) {
      publishedPages.value = res.items.map((item: any) => ({
        code: item.code,
        name: item.name,
      }));
      console.log('已发布页面列表:', publishedPages.value);
    } else {
      console.warn('页面列表响应格式不正确:', res);
      publishedPages.value = [];
    }
  } catch (error) {
    console.error('加载页面列表失败:', error);
    publishedPages.value = [];
  } finally {
    pagesLoading.value = false;
  }
}

// 已发布表单列表管理（用于子表操作按钮选择子表单）
const publishedForms = ref<PublishedFormSimple[]>([]);
const formsLoading = ref(false);

// 加载已发布的表单列表
async function loadPublishedForms() {
  try {
    formsLoading.value = true;
    publishedForms.value = await getPublishedFormsSimpleApi(
      appContextStore.currentApp?.id,
    );
  } catch (error) {
    console.error('加载表单列表失败:', error);
    publishedForms.value = [];
  } finally {
    formsLoading.value = false;
  }
}

function isExternalPublishedForm(form: PublishedFormSimple): boolean {
  return (form.application_id ?? null) !== (appContextStore.currentApp?.id ?? null);
}

// 组件挂载时加载数据
onMounted(() => {
  loadPublishedPages();
  loadPublishedForms();
  loadDocumentTemplates();
});

// 子表操作按钮管理
const expandedSubTableButtons = ref<Set<string>>(new Set());

function toggleSubTableButtonExpand(buttonId: string) {
  if (expandedSubTableButtons.value.has(buttonId)) {
    expandedSubTableButtons.value.delete(buttonId);
  } else {
    expandedSubTableButtons.value.add(buttonId);
  }
}

function addSubTableButton() {
  const id = `sub_table_btn_${Date.now()}`;
  listSettings.value.subTableButtons.push({
    id,
    subTableName: '',
    subFormCode: '',
    buttonText: '',
    buttonIcon: 'lucide:list',
    buttonType: 'primary',
    containerType: 'layout',
    containerConfig: {
      width: '80%',
      size: '70%',
      direction: 'rtl',
      renderMode: 'condition',
    },
    foreignKeyField: '',
    sort: listSettings.value.subTableButtons.length,
  });
  // 新添加的按钮默认展开
  expandedSubTableButtons.value.add(id);
}

function removeSubTableButton(index: number) {
  const button = listSettings.value.subTableButtons[index];
  if (button) {
    expandedSubTableButtons.value.delete(button.id);
  }
  listSettings.value.subTableButtons.splice(index, 1);
}

// 当选择子表时，自动填充外键字段
function onSubTableSelect(button: any, tableName: string) {
  const subTable = props.subTables?.find((t) => t.tableName === tableName);
  if (subTable) {
    button.foreignKeyField = subTable.foreignKey;
    // 如果没有设置按钮文本，使用子表别名
    if (!button.buttonText) {
      button.buttonText = subTable.alias || tableName;
    }
  }
}

// 自定义按钮管理
// 按钮展开/折叠状态（默认全部折叠）
const expandedButtons = ref<Set<string>>(new Set());

function toggleButtonExpand(buttonId: string) {
  if (expandedButtons.value.has(buttonId)) {
    expandedButtons.value.delete(buttonId);
  } else {
    expandedButtons.value.add(buttonId);
  }
}

// 单据模板（用于「生成单据」按钮绑定）
const documentTemplates = ref<DocumentTemplateListItem[]>([]);
const documentTemplatesLoading = ref(false);

async function loadDocumentTemplates() {
  if (!props.formCode) {
    documentTemplates.value = [];
    return;
  }
  documentTemplatesLoading.value = true;
  try {
    documentTemplates.value = await getTemplatesByFormCodeApi(props.formCode);
  } catch {
    documentTemplates.value = [];
  } finally {
    documentTemplatesLoading.value = false;
  }
}

watch(
  () => props.formCode,
  () => {
    loadDocumentTemplates();
  },
);

// 打印模板（用于「打印模板」按钮绑定）
const printTemplates = ref<PrintTemplateListItem[]>([]);
const printTemplatesLoading = ref(false);
const listPrintParamSchemaCache = ref<Record<string, PrintParamField[]>>({});
const listPrintParamSchemaLoading = ref<Record<string, boolean>>({});
/** 按模板集合 key 计数，避免快速切换后 loading 卡死 */
const listPrintParamSchemaRequestSeq = ref<Record<string, number>>({});
/** 全部拉取失败（与「成功但无参数」区分，避免误显 empty） */
const listPrintParamSchemaFailed = ref<Record<string, boolean>>({});

function printTemplateIdsKey(ids?: string[]) {
  return (ids || []).filter(Boolean).slice().sort().join('|');
}

async function loadPrintTemplates() {
  if (printTemplates.value.length > 0) return;
  printTemplatesLoading.value = true;
  try {
    const res = await getPrintTemplateListApi({
      page: 1,
      pageSize: 200,
      status: 'published',
      applicationId: appContextStore.currentApp?.id,
    });
    printTemplates.value = res?.items || [];
  } catch {
    printTemplates.value = [];
  } finally {
    printTemplatesLoading.value = false;
  }
}

async function ensureListButtonPrintParamSchema(
  button: (typeof listSettings.value.customButtons)[number],
) {
  if (!button.actionConfig) button.actionConfig = {};
  if (
    !button.actionConfig.printParams ||
    typeof button.actionConfig.printParams !== 'object' ||
    Array.isArray(button.actionConfig.printParams)
  ) {
    button.actionConfig.printParams = {};
  }
  const ids = Array.isArray(button.actionConfig.printTemplateIds)
    ? button.actionConfig.printTemplateIds.filter(Boolean)
    : [];
  const key = printTemplateIdsKey(ids);
  if (!key) {
    button.actionConfig.printParams = {};
    return [];
  }
  // 有缓存先同步展示；后台始终刷新，避免打印管理改参后设计态过期
  const cached = listPrintParamSchemaCache.value[key];
  if (cached) {
    button.actionConfig.printParams = syncPrintPresetMappings(
      cached,
      button.actionConfig.printParams || {},
    );
  }
  const seq = (listPrintParamSchemaRequestSeq.value[key] || 0) + 1;
  listPrintParamSchemaRequestSeq.value = {
    ...listPrintParamSchemaRequestSeq.value,
    [key]: seq,
  };
  if (!cached) {
    listPrintParamSchemaLoading.value = {
      ...listPrintParamSchemaLoading.value,
      [key]: true,
    };
  }
  try {
    const result = await fetchMergedPrintParamSchema(ids);
    if (listPrintParamSchemaRequestSeq.value[key] !== seq) {
      return cached || [];
    }
    // 按钮模板可能已变更，避免写回旧结果
    const currentKey = printTemplateIdsKey(button.actionConfig?.printTemplateIds);
    if (currentKey !== key) {
      return cached || [];
    }
    // 全部失败：不写空缓存、不清空已有 printParams
    if (result.successCount === 0) {
      // 仅在无缓存时标记失败；有缓存则保留展示，避免误显失败态
      if (!cached) {
        listPrintParamSchemaFailed.value = {
          ...listPrintParamSchemaFailed.value,
          [key]: true,
        };
        warnPrintParamSchemaAllFailed();
      }
      return cached || [];
    }
    if (result.failedIds.length) {
      warnPrintParamSchemaPartialFailure(result.failedIds.length);
    }
    const schema = result.schema;
    listPrintParamSchemaFailed.value = {
      ...listPrintParamSchemaFailed.value,
      [key]: false,
    };
    listPrintParamSchemaCache.value = {
      ...listPrintParamSchemaCache.value,
      [key]: schema,
    };
    button.actionConfig.printParams = syncPrintPresetMappings(
      schema,
      button.actionConfig.printParams || {},
      { retainUnlisted: result.failedIds.length > 0 },
    );
    return schema;
  } finally {
    if (listPrintParamSchemaRequestSeq.value[key] === seq) {
      listPrintParamSchemaLoading.value = {
        ...listPrintParamSchemaLoading.value,
        [key]: false,
      };
    }
  }
}

function getListButtonPrintParamSchema(
  button: (typeof listSettings.value.customButtons)[number],
) {
  const key = printTemplateIdsKey(button.actionConfig?.printTemplateIds);
  return key ? listPrintParamSchemaCache.value[key] || [] : [];
}

const listPrintParamFieldOptions = computed(() =>
  collectListParamFields({
    columns: getMergedListColumns(),
    queryFields: queryFields.value,
    pkField: resolvedPkField.value,
  }),
);

function isListButtonPrintParamSchemaLoading(
  button: (typeof listSettings.value.customButtons)[number],
) {
  const key = printTemplateIdsKey(button.actionConfig?.printTemplateIds);
  return key ? !!listPrintParamSchemaLoading.value[key] : false;
}

function isListButtonPrintParamSchemaFailed(
  button: (typeof listSettings.value.customButtons)[number],
) {
  const key = printTemplateIdsKey(button.actionConfig?.printTemplateIds);
  return key ? !!listPrintParamSchemaFailed.value[key] : false;
}

function getListButtonPrintParamsModel(
  button: (typeof listSettings.value.customButtons)[number],
) {
  return (button.actionConfig?.printParams || {}) as Record<string, unknown>;
}

function setListButtonPrintParams(
  button: (typeof listSettings.value.customButtons)[number],
  value: Record<string, unknown>,
) {
  if (!button.actionConfig) button.actionConfig = {};
  button.actionConfig.printParams = value;
}

function addCustomButton() {
  const id = `custom_btn_${Date.now()}`;
  listSettings.value.customButtons.push({
    id,
    name: $t('form-manager.listDesign.defaultButtonName'),
    icon: 'lucide:mouse-pointer-click',
    type: 'primary',
    position: 'toolbar',
    actionType: 'link',
    actionConfig: {},
    sort: listSettings.value.customButtons.length,
  });
  // 新添加的按钮默认展开
  expandedButtons.value.add(id);
}

function applyGenerateDocumentButtonDefaults(button: {
  actionConfig?: Record<string, unknown>;
  actionType?: string;
  icon?: string;
  name?: string;
  position?: string;
}) {
  button.position = 'row';
  button.actionConfig = {
    ...(button.actionConfig || {}),
    templateIds: Array.isArray(button.actionConfig?.templateIds)
      ? button.actionConfig.templateIds
      : [],
    autoRefresh: button.actionConfig?.autoRefresh !== false,
  };
  if (!button.icon || button.icon === 'lucide:mouse-pointer-click') {
    button.icon = 'lucide:file-text';
  }
  const defaultName = $t('form-manager.listDesign.defaultButtonName');
  if (
    !button.name ||
    button.name === defaultName ||
    button.name === $t('form-manager.listDesign.actionPrintTemplate')
  ) {
    button.name = $t('form-manager.generateDocument.buttonLabel');
  }
}

function applyPrintTemplateButtonDefaults(button: {
  actionConfig?: Record<string, unknown>;
  actionType?: string;
  icon?: string;
  name?: string;
  position?: string;
}) {
  button.position = button.position || 'row';
  button.actionConfig = {
    ...(button.actionConfig || {}),
    printTemplateIds: Array.isArray(button.actionConfig?.printTemplateIds)
      ? button.actionConfig.printTemplateIds
      : [],
    printParams:
      button.actionConfig?.printParams &&
      typeof button.actionConfig.printParams === 'object' &&
      !Array.isArray(button.actionConfig.printParams)
        ? button.actionConfig.printParams
        : {},
  };
  // 与 generate_document 的 templateIds 分离，避免残留单据模板 ID
  delete button.actionConfig.templateIds;
  void ensureListButtonPrintParamSchema(button);
  if (!button.icon || button.icon === 'lucide:mouse-pointer-click') {
    button.icon = 'lucide:printer';
  }
  const defaultName = $t('form-manager.listDesign.defaultButtonName');
  if (
    !button.name ||
    button.name === defaultName ||
    button.name === $t('form-manager.generateDocument.buttonLabel')
  ) {
    button.name = $t('form-manager.listDesign.actionPrintTemplate');
  }
}

function onCustomButtonActionTypeChange(
  button: (typeof listSettings.value.customButtons)[number],
  actionType: string,
) {
  if (!button.actionConfig) {
    button.actionConfig = {};
  }
  if (actionType === 'generate_document') {
    applyGenerateDocumentButtonDefaults(button);
  }
  if (actionType === 'print_template') {
    applyPrintTemplateButtonDefaults(button);
    void loadPrintTemplates();
  }
  if (actionType === 'message' && !button.actionConfig.messageType) {
    button.actionConfig.messageType = 'success';
  }
  if (actionType === 'workflow' && button.actionConfig.async === undefined) {
    button.actionConfig.async = true;
  }
}

const CUSTOM_BUTTON_HOOK_ACTION_TYPES = new Set<FormLifecycleActionType>([
  'script',
  'dataSource',
  'redirect',
  'message',
  'workflow',
]);

function isCustomButtonHookActionType(actionType: string) {
  return CUSTOM_BUTTON_HOOK_ACTION_TYPES.has(
    actionType as FormLifecycleActionType,
  );
}

function addGenerateDocumentButton() {
  const id = `custom_btn_${Date.now()}`;
  const button = {
    id,
    name: $t('form-manager.generateDocument.buttonLabel'),
    icon: 'lucide:file-text',
    type: 'primary',
    position: 'row',
    actionType: 'generate_document' as const,
    actionConfig: { autoRefresh: true },
    sort: listSettings.value.customButtons.length,
  };
  listSettings.value.customButtons.push(button);
  // 新添加的按钮默认展开
  expandedButtons.value.add(id);
}

function removeCustomButton(index: number) {
  const button = listSettings.value.customButtons[index];
  if (button) {
    expandedButtons.value.delete(button.id);
  }
  listSettings.value.customButtons.splice(index, 1);
}

// 根据表单组件类型映射查询组件类型
function mapQueryComponent(componentType: string): string {
  // 用户/部门/岗位/表单/表格选择器保持原组件
  if (
    [
      'department-selector',
      'dept-select',
      'dept-selector',
      'form-selector',
      'position-selector',
      'post-selector',
      'table-selector',
      'user-select',
      'user-selector',
    ].includes(componentType)
  ) {
    return componentType;
  }
  // 开关组件映射为 select（是/否下拉选择）
  if (componentType === 'switch') {
    return 'select';
  }
  // 带选项的组件映射为 select
  const selectTypes = [
    'select',
    'radio',
    'checkbox',
    'transfer',
    'cascader',
    'tree-select',
  ];
  if (selectTypes.includes(componentType)) {
    return 'select';
  }
  // 日期类组件保持日期选择（包括 date-picker）
  if (['date', 'date-picker', 'time'].includes(componentType)) {
    return 'date';
  }
  // 其他组件默认使用输入框
  return 'input';
}

// 根据组件类型确定默认查询类型
function getDefaultQueryType(componentType: string): string {
  // 用户/部门/岗位/表单/表格选择器使用 in 查询（支持多选）
  if (
    [
      'department-selector',
      'dept-select',
      'dept-selector',
      'form-selector',
      'position-selector',
      'post-selector',
      'table-selector',
      'user-select',
      'user-selector',
    ].includes(componentType)
  ) {
    return 'in';
  }
  // 开关组件默认精确匹配
  if (componentType === 'switch') {
    return 'eq';
  }
  const selectTypes = [
    'select',
    'radio',
    'checkbox',
    'transfer',
    'cascader',
    'tree-select',
  ];
  if (selectTypes.includes(componentType)) {
    return 'eq'; // 选择类组件默认精确匹配
  }
  // 日期类组件默认范围查询（包括 date-picker）
  if (['date', 'date-picker', 'time'].includes(componentType)) {
    return 'range'; // 日期时间默认范围查询
  }
  return 'like'; // 文本类默认模糊匹配
}

// 判断是否为选择器组件（查询类型和组件类型不可修改）
function isSelectorComponent(componentType: string): boolean {
  return [
    'department-selector',
    'dept-select',
    'dept-selector',
    'form-selector',
    'position-selector',
    'post-selector',
    'table-selector',
    'user-select',
    'user-selector',
  ].includes(componentType);
}

function createListFilterFieldFromFormField(field: any) {
  const queryComponent = mapQueryComponent(field.component);
  const queryType = getDefaultQueryType(field.component);

  const isDatetimeField =
    field.dbType?.toLowerCase().includes('timestamp') ||
    field.dbType?.toLowerCase().includes('datetime') ||
    (field.component === 'date-picker' && field.props?.type?.includes('time'));

  const switchOptions =
    field.component === 'switch'
      ? [
          { label: $t('common.yes'), value: true },
          { label: $t('common.no'), value: false },
        ]
      : undefined;

  const dataSourceType =
    field.dataSourceType || field.props?.dataSourceType || '';
  const isStaticOptions =
    !dataSourceType || dataSourceType === 'static';

  return {
    label: field.label,
    field: field.field,
    type: queryType,
    component: queryComponent,
    originalComponent: field.component,
    options: switchOptions || (isStaticOptions ? field.options : undefined),
    props: field.props,
    dbType: field.dbType,
    width: 6,
    defaultValue: '',
    hidden: false,
    multiple: isSelectorComponent(field.component)
      ? true
      : field.props?.multiple || false,
    showTime: isDatetimeField,
    caseSensitive: true,
    formCode: field.formCode || '',
    valueField: field.valueField || field.props?.valueField || 'id',
    labelField: field.labelField || field.props?.labelField || 'name',
    labelFields: field.labelFields,
    labelSeparator: field.labelSeparator,
    dataSourceType,
    dictCode: field.dictCode || '',
    dataSourceCode: field.dataSourceCode || '',
    columns: field.columns,
    searchFields: field.searchFields,
  };
}

function addQueryField(field: any) {
  if (queryFields.value.find((f) => f.field === field.field)) return;
  if (listSettings.value.listType === 'split') {
    removeFieldFromSplitFilters(field.field);
  }
  queryFields.value.push(createListFilterFieldFromFormField(field));
}

function addSidebarFilterField(field: any) {
  if (sidebarFilterFields.value.find((f) => f.field === field.field)) return;
  if (listSettings.value.listType === 'split') {
    const qi = queryFields.value.findIndex((f) => f.field === field.field);
    if (qi !== -1) queryFields.value.splice(qi, 1);
  }
  const base = createListFilterFieldFromFormField(field);
  sidebarFilterFields.value.push({
    ...base,
    sidebarDisplayStyle: inferDefaultSidebarDisplayStyle({
      ...base,
      component: field.component,
    }),
    facetShowSearch: true,
    facetShowCheckbox: true,
    facetHeightMode: 'fixed',
    facetMaxHeight: 160,
  });
}

function onSidebarDisplayStyleChange(
  element: any,
  style: SidebarDisplayStyle,
) {
  if (style === 'tree' && !canUseSidebarTreeStyle(element)) {
    ElMessage.warning($t('form-manager.listDesign.sidebarTreeStyleInvalid'));
    element.sidebarDisplayStyle = inferDefaultSidebarDisplayStyle(element);
    return;
  }
  element.sidebarDisplayStyle = style;
  if (isSidebarOptionsTreeStyle(style)) {
    element.facetHeightMode =
      element.facetHeightMode === 'fill' ? 'fill' : 'fixed';
    element.facetMaxHeight = element.facetMaxHeight ?? 160;
  }
}

// 获取组件类型的显示标签
function getComponentLabel(component: string): string {
  const labels: Record<string, string> = {
    input: $t('form-manager.listDesign.compInput'),
    select: $t('form-manager.listDesign.compSelect'),
    date: $t('form-manager.listDesign.compDate'),
    time: $t('form-manager.listDesign.compTime'),
  };

  // 如果已有映射，直接返回
  if (labels[component]) {
    return labels[component];
  }

  // 处理带连字符的组件名称，将 -selector 后缀统一映射为 -select
  let normalizedComponent = component;
  if (component.endsWith('-selector')) {
    normalizedComponent = component.replace('-selector', '-select');
  }

  // 首字母大写
  const capitalizedComponent =
    normalizedComponent.charAt(0).toUpperCase() + normalizedComponent.slice(1);

  return $t(`form-manager.listDesign.comp${capitalizedComponent}`);
}

// 判断是否为带选项的组件类型
function isOptionComponent(componentType: string): boolean {
  return ['cascader', 'checkbox', 'radio', 'select', 'tree-select', 'transfer'].includes(
    componentType,
  );
}

// 判断是否为日期时间组件类型
function isDateComponent(componentType: string): boolean {
  return [
    'date',
    'date-picker',
    'datetime',
    'datetime-picker',
    'time',
    'time-picker',
  ].includes(componentType);
}

// 判断是否为关联组件（需要显示名称而非ID）
function isRelationComponent(componentType: string): boolean {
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
  ].includes(componentType);
}

/** 是否展示逐项 Tag 样式配置（静态 / 字典 / 开关） */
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

/** 从字典 API 构建列表列 options，按 value 保留已配置的 tagType */
async function buildDictColumnOptions(
  dictCode: string,
  existing: Array<{ value: any; tagType?: string }> = [],
): Promise<Array<{ label: string; value: any; tagType: string }>> {
  const tagByValue = new Map(
    existing.map((opt) => [String(opt.value), opt.tagType || '']),
  );
  try {
    const items = (await getDictItemByCodeApi(dictCode)) || [];
    return items.map((item: any) => ({
      label: item.label ?? '',
      value: item.value,
      tagType: tagByValue.get(String(item.value)) || '',
    }));
  } catch (error) {
    console.error('加载字典选项失败:', error);
    return existing.map((opt) => ({
      label: opt.label ?? String(opt.value),
      value: opt.value,
      tagType: opt.tagType || '',
    }));
  }
}

/** 为字典列刷新 options（保留 tagType） */
async function refreshDictColumnOptions(column: any) {
  if (!column?.dictCode) return;
  column.optionsLoading = true;
  try {
    column.options = await buildDictColumnOptions(
      column.dictCode,
      column.options || [],
    );
  } finally {
    column.optionsLoading = false;
  }
}

/** 加载后批量刷新字典列 options，并清理动态数据源列残留 options */
async function syncListColumnOptionsAfterLoad() {
  const tasks: Promise<void>[] = [];
  for (const col of listLeafConfigs.value) {
    const ds = col.dataSourceType || 'static';
    if (ds === 'formData' || ds === 'dataSource') {
      col.options = undefined;
      continue;
    }
    if (ds === 'dict' && col.dictCode && supportsPerOptionTagConfig(col)) {
      tasks.push(refreshDictColumnOptions(col));
    }
  }
  if (tasks.length > 0) {
    await Promise.all(tasks);
  }
}

function resolveColumnOptionsForAdd(field: any): any[] | undefined {
  const isSwitch = field.component === 'switch';
  if (isSwitch) {
    return [
      { label: $t('common.yes'), value: true, tagType: 'success' },
      { label: $t('common.no'), value: false, tagType: 'danger' },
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
  return undefined;
}

// 判断是否为表单数据选择器组件
function isFormDataSelectorComponent(field: any): boolean {
  // select 或 table-selector 组件，且数据源类型为 formData
  // 或者 form-selector 组件（本身就是表单数据选择器）
  const componentType = field.component || field.originalComponent;

  // form-selector 组件本身就是表单数据选择器
  if (componentType === 'form-selector') {
    return true;
  }

  const isSelectType = ['select', 'tree-select', 'radio', 'checkbox', 'cascader', 'table-selector', 'transfer'].includes(componentType);
  const isFormDataSource =
    field.dataSourceType === 'formData' ||
    field.props?.dataSourceType === 'formData';
  return isSelectType && isFormDataSource;
}

// 判断是否为不支持排序和过滤的组件类型（文件、图片等）
function isNoSortFilterComponent(componentType: string): boolean {
  return [
    'editor',
    'file-selector',
    'file-upload',
    'image-selector',
    'image-upload',
    'image-compress-upload',
    'rich-text',
    'zq-mark',
    'signature-pad',
    'json-visual-editor',
  ].includes(componentType);
}

/** 图片选择器、手写签名等以文件 ID 存储、列表自动渲染缩略图的组件 */
function isFileImageComponent(componentType?: string): boolean {
  return ['image-selector', 'signature-pad', 'image-compress-upload'].includes(componentType || '');
}

// 判断是否为需要弹窗选择器过滤的组件类型
function isDialogFilterComponent(componentType: string): boolean {
  return [
    'department-selector',
    'dept-select',
    'dept-selector',
    'position-selector',
    'post-selector',
    'user-select',
    'user-selector',
  ].includes(componentType);
}

// 判断是否为用户选择器组件（支持显示头像）
function isUserSelectorComponent(componentType: string): boolean {
  return ['user-select', 'user-selector', 'UserSelector'].includes(componentType);
}

// 根据组件类型确定默认过滤类型
function getDefaultFilterType(
  componentType: string,
): 'date-range' | 'dept-select' | 'input' | 'select' | 'user-select' {
  switch (componentType) {
    case 'date-picker': {
      return 'date-range';
    }
    case 'department-selector':
    case 'dept-select':
    case 'dept-selector': {
      return 'dept-select';
    }
    case 'user-select':
    case 'user-selector': {
      return 'user-select';
    }
    case 'switch': {
      return 'select';
    }
    default: {
      if (isOptionComponent(componentType)) {
        return 'select';
      }
    }
  }
  return 'input';
}

function addListColumn(field: any) {
  if (listLeafConfigs.value.some((item) => item.field === field.field)) {
    return;
  }

  const hasOptions = isOptionComponent(field.component);
  const isRelation = isRelationComponent(field.component);
  const isFormDataSelector = isFormDataSelectorComponent(field);

  const isSwitch = field.component === 'switch';
  const dataSourceType =
    field.dataSourceType || field.props?.dataSourceType || '';
  const isStaticOptions =
    hasOptions &&
    !field.dictCode &&
    (!dataSourceType || dataSourceType === 'static');
  const clonedOptions = resolveColumnOptionsForAdd(field);

  // 使用传入的 isNumeric 属性（基于数据库字段类型判断）
  const isNumericField = field.isNumeric ?? false;

  // 根据组件类型确定默认过滤类型
  const defaultFilterType = getDefaultFilterType(field.component);

  // 判断是否为 datetime 类型字段
  const isDatetimeField =
    field.dbType?.toLowerCase().includes('timestamp') ||
    field.dbType?.toLowerCase().includes('datetime');

  const isFileImage = isFileImageComponent(field.component);

  listLeafConfigs.value.push({
    label: field.label,
    field: field.field,
    // 排序配置
    sortable: false,
    sortType: 'frontend' as 'backend' | 'frontend', // 排序类型：前端排序 | 后端排序
    // 过滤配置
    filterable: false,
    filterType: defaultFilterType as 'date-range' | 'input' | 'select', // 过滤类型
    filterQueryType: 'range' as 'eq' | 'range', // 过滤查询类型：精确匹配 | 范围查询（仅日期类型有效）
    filterShowTime: isDatetimeField, // 是否显示时间（仅日期类型有效）
    filterMultiple: true, // 是否多选过滤（仅 select 类型有效）
    // 列显示配置
    fixed: false,
    align: 'left',
    width: '',
    minWidth: '',
    resizable: true,
    showOverflowTooltip: !isFileImage,
    ellipsis: !isFileImage,
    copyable: false,
    formatter: 'none',
    formatPattern: '',
    prefix: '',
    suffix: '',
    // 保存原始组件类型和选项数据，用于 Tag 显示
    originalComponent: field.component,
    options: clonedOptions,
    // 是否使用 Tag 显示（带选项的组件和开关组件）
    showAsTag: hasOptions || isSwitch,
    tagEffect: 'light' as const,
    tagRound: false,
    // 关联组件配置
    isRelation,
    showDisplayName: isRelation, // 默认显示名称
    displayField: isRelation
      ? generateDisplayField(field.field)
      : isStaticOptions
        ? `${field.field}_label`
        : field.dataSourceType === 'dict' && field.dictCode
          ? `${field.field}_label`
          : '',
    // 用户选择器配置（显示头像）：用户选择器默认开，其它默认关
    isUserSelector: isUserSelectorComponent(field.component),
    showAsAvatar: isUserSelectorComponent(field.component),
    // 表尾统计配置（基于数据库字段类型）
    dbType: field.dbType || '',
    isNumeric: isNumericField,
    summaryEnabled: false,
    // 表单数据选择器配置（用于显示关联表单的其他字段）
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
    displayFieldName: '', // 选中的显示字段名（如 name, phone 等）
    displayFieldOptions: [] as Array<{ label: string; value: string }>, // 可选的显示字段列表
    displayFieldOptionsLoading: false, // 字段选项加载状态
    optionsLoading: false,
    // 虚拟字段配置（值关联，不保存到数据库，由后端动态填充）
    isVirtualField: field.props?.isVirtualField ?? false,
    valueSourceField: field.props?.valueSourceField || '',
    valueDisplayField: field.props?.valueDisplayField || '',
    showVirtualValue: true, // 默认开启，显示关联值
    cellPopover: createDefaultListCellPopoverConfig(),
  });

  syncHeaderTreeWithLeafConfigs();

  if (dataSourceType === 'dict' && field.dictCode) {
    const col = findColumnConfig(field.field);
    if (col) {
      void refreshDictColumnOptions(col);
    }
  }
}

// 卡片字段配置相关
// selectedCardFieldKey 已在上方提前声明

// 卡片可用字段列表：仅显示已选中的列表字段
const cardAvailableFields = computed(() => {
  const selectedKeys = new Set(
    listLeafConfigs.value.map((col: any) => col.field),
  );
  return availableFields.value.filter((f: any) => selectedKeys.has(f.field));
});

// 从列表字段配置中查找字段
function findColumnConfig(fieldName: string) {
  return listLeafConfigs.value.find((item) => item.field === fieldName) || null;
}

// 获取当前选中的卡片字段配置（从 listColumns 中读取）
const selectedCardField = computed(() => {
  if (!selectedCardFieldKey.value) return null;
  const columnConfig = findColumnConfig(selectedCardFieldKey.value);
  if (columnConfig) return columnConfig;
  return (
    availableFields.value.find(
      (f: any) => f.field === selectedCardFieldKey.value,
    ) || null
  );
});

function ensureCardFieldColumn(field: {
  field: string;
  label: string;
  component?: string;
}) {
  let columnConfig = findColumnConfig(field.field);
  if (!columnConfig) {
    addListColumn(field);
    columnConfig = findColumnConfig(field.field);
  }
  if (columnConfig) {
    const isRelation = isRelationComponent(field.component || '');
    const isUserSelector = isUserSelectorComponent(field.component || '');
    if ((isRelation || isUserSelector) && !columnConfig.displayField) {
      columnConfig.displayField = generateDisplayField(field.field);
      columnConfig.showDisplayName = true;
    }
    if (isUserSelector && columnConfig.showAsAvatar === undefined) {
      columnConfig.showAsAvatar = true;
    }
  }
  return columnConfig;
}

function onCardSelectField(field: string | null) {
  selectedCardFieldKey.value = field;
}

function onCardAssignField(payload: {
  field: { field: string; label: string; component?: string };
  slot?: { slot: string };
}) {
  const columnConfig = ensureCardFieldColumn(payload.field);
  selectedCardFieldKey.value = payload.field.field;
  // 封面槽位 + 用户选择器：显式开启头像
  if (
    columnConfig &&
    payload.slot?.slot === 'cover' &&
    isUserSelectorComponent(payload.field.component || '')
  ) {
    columnConfig.showAsAvatar = true;
  }
}

watch(
  () =>
    [listSettings.value.cardBlocks, listSettings.value.cardTitleField] as const,
  () => {
    listSettings.value.cardFields = buildLegacyFixedCardFields(
      listSettings.value.cardBlocks,
      listSettings.value.cardTitleField,
      Object.fromEntries(
        listLeafConfigs.value
          .filter((col: any) => col?.field)
          .map((col: any) => [
            col.field,
            {
              label: col.label,
              component: col.component || col.originalComponent,
            },
          ]),
      ),
    );
  },
  { deep: true },
);

// 加载表单数据选择器的可选字段
async function loadFormDataDisplayFieldOptions(column: any) {
  if (!column.formCode || column.displayFieldOptionsLoading) return;

  column.displayFieldOptionsLoading = true;
  try {
    const formMeta = await getFormByCodeApi(column.formCode);
    const formConfig = formMeta.form_config || {};
    const items = formConfig.items || [];

    const fields = extractFormFieldOptions(items);
    column.displayFieldOptions = fields;

    // 如果没有选中的字段，默认选择 name 字段（如果存在）
    if (!column.displayFieldName && fields.length > 0) {
      const nameField = fields.find((f) => f.value === 'name');
      column.displayFieldName = nameField ? 'name' : fields[0]?.value || '';
    }
  } catch (error) {
    console.error('加载表单字段选项失败:', error);
    column.displayFieldOptions = [];
  } finally {
    column.displayFieldOptionsLoading = false;
  }
}

function processLeafColumnForSave(col: any) {
  const {
    isRelation,
    showDisplayName,
    displayField,
    isUserSelector,
    isFormDataSelector,
    displayFieldOptions,
    displayFieldOptionsLoading,
    ...rest
  } = col;

  let finalDisplayField: string | undefined;
  if (isRelation && showDisplayName) {
    finalDisplayField = displayField;
  } else if (isFormDataSelector && showDisplayName && rest.displayFieldName) {
    finalDisplayField = `${rest.field}_${rest.displayFieldName}`;
  } else if (rest.dataSourceType === 'dict' && rest.dictCode) {
    finalDisplayField = `${rest.field}_label`;
  } else if (
    rest.options &&
    rest.options.length > 0 &&
    !rest.dictCode &&
    (!rest.dataSourceType || rest.dataSourceType === 'static')
  ) {
    finalDisplayField = `${rest.field}_label`;
  }

  const isTableSelector = rest.originalComponent === 'table-selector';
  const needSelectorConfig = isFormDataSelector || isTableSelector;
  const keepPerOptionTag = supportsPerOptionTagConfig(rest);
  const isOptionCol =
    isOptionComponent(rest.originalComponent) ||
    rest.originalComponent === 'switch';

  return {
    ...rest,
    displayField: finalDisplayField,
    options: keepPerOptionTag ? rest.options : undefined,
    optionsLoading: undefined,
    showAsAvatar:
      isUserSelector
        ? rest.showAsAvatar
          ? true
          : false
        : undefined,
    isFormDataSelector: isFormDataSelector || undefined,
    displayFieldName:
      isFormDataSelector && showDisplayName ? rest.displayFieldName : undefined,
    formCode: needSelectorConfig ? rest.formCode : undefined,
    valueField: needSelectorConfig ? rest.valueField || 'id' : undefined,
    labelField: needSelectorConfig ? rest.labelField || 'name' : undefined,
    labelFields: needSelectorConfig ? rest.labelFields : undefined,
    labelSeparator: needSelectorConfig ? rest.labelSeparator : undefined,
    dataSourceType:
      isOptionCol || isTableSelector ? rest.dataSourceType : undefined,
    dictCode: isOptionCol || isTableSelector ? rest.dictCode : undefined,
    dataSourceCode:
      isOptionCol || isTableSelector ? rest.dataSourceCode : undefined,
    columns: isTableSelector ? rest.columns : undefined,
    searchFields: isTableSelector ? rest.searchFields : undefined,
    cellPopover: toPersistedListCellPopoverConfig(rest.cellPopover),
  };
}

function processColumnsTreeForSave(nodes: ListColumnNode[]): ListColumnNode[] {
  return nodes.map((node) => {
    if (isListColumnGroup(node)) {
      return serializeListColumnGroup({
        ...node,
        children: processColumnsTreeForSave(node.children || []),
      });
    }
    return processLeafColumnForSave(node);
  });
}

function restoreLeafColumnFromData(col: any) {
  const isRelation = isRelationComponent(col.originalComponent);
  const isFormDataSelector = col.isFormDataSelector ?? false;
  const hasDisplayField = !!col.displayField;
  const showDisplayName =
    (isRelation && hasDisplayField) ||
    (isFormDataSelector && hasDisplayField);

  const ds = col.dataSourceType || 'static';
  const keepPerOptionTag = supportsPerOptionTagConfig(col);
  const normalizedOptions =
    keepPerOptionTag && col.options
      ? col.options.map((opt: any) => ({
          ...opt,
          tagType: opt.tagType || '',
        }))
      : ds === 'formData' || ds === 'dataSource'
        ? undefined
        : keepPerOptionTag
          ? col.options
          : undefined;

  return {
    ...col,
    type: 'field' as const,
    options: normalizedOptions,
    optionsLoading: false,
    sortable: col.sortable ?? false,
    sortType: col.sortType || 'frontend',
    filterable: col.filterable ?? false,
    filterType: col.filterType || 'input',
    filterQueryType: col.filterQueryType || 'range',
    filterShowTime: col.filterShowTime ?? false,
    filterMultiple: col.filterMultiple ?? true,
    isRelation,
    showDisplayName,
    displayField:
      col.displayField ||
      (isRelation ? generateDisplayField(col.field) : '') ||
      (col.dataSourceType === 'dict' && col.dictCode
        ? `${col.field}_label`
        : '') ||
      (col.options &&
      col.options.length > 0 &&
      !col.dictCode &&
      (!col.dataSourceType || col.dataSourceType === 'static')
        ? `${col.field}_label`
        : ''),
    isUserSelector: isUserSelectorComponent(col.originalComponent),
    showAsAvatar:
      col.showAsAvatar === undefined || col.showAsAvatar === null
        ? isUserSelectorComponent(col.originalComponent)
        : Boolean(col.showAsAvatar),
    tagEffect: col.tagEffect || 'light',
    tagRound: col.tagRound ?? false,
    dbType: col.dbType || '',
    isNumeric: col.isNumeric ?? false,
    summaryEnabled: col.summaryEnabled ?? false,
    isFormDataSelector,
    formCode: col.formCode || '',
    valueField: col.valueField || 'id',
    labelField: col.labelField || 'name',
    labelFields: col.labelFields,
    labelSeparator: col.labelSeparator,
    dataSourceType: col.dataSourceType || '',
    dictCode: col.dictCode || '',
    dataSourceCode: col.dataSourceCode || '',
    columns: col.columns,
    searchFields: col.searchFields,
    displayFieldName: col.displayFieldName || '',
    displayFieldOptions: [] as Array<{ label: string; value: string }>,
    displayFieldOptionsLoading: false,
    isVirtualField: col.isVirtualField ?? false,
    valueSourceField: col.valueSourceField || '',
    valueDisplayField: col.valueDisplayField || '',
    showVirtualValue: col.showVirtualValue ?? true,
    cellPopover: normalizeListCellPopoverConfig(col.cellPopover),
  };
}

function restoreColumnsTreeFromData(cols: any[]): ListColumnNode[] {
  return normalizeListColumns(cols).map((node) => {
    if (isListColumnGroup(node)) {
      return {
        ...node,
        children: restoreColumnsTreeFromData(node.children || []),
      };
    }
    return restoreLeafColumnFromData(node);
  });
}

// 获取组件数据
function getData() {
  // 流程表单未显式配置时，序列化前补齐默认开启，避免初始 false 被持久化
  applyWorkflowApprovalDefaults();

  if (listSettings.value.listType === 'split') {
    dedupeSplitFilterFields();
  }

  const processedColumns = processColumnsTreeForSave(getMergedListColumns());

  return {
    queryFields: queryFields.value,
    sidebarFilterFields:
      listSettings.value.listType === 'split'
        ? sidebarFilterFields.value
        : [],
    split: listSettings.value.split,
    columns: processedColumns,
    listType: listSettings.value.listType,
    containerType: listSettings.value.containerType,
    table: listSettings.value.table,
    card: listSettings.value.card,
    cardBlocks: listSettings.value.cardBlocks,
    cardTitleField: listSettings.value.cardTitleField,
    cardFields: buildLegacyFixedCardFields(
      listSettings.value.cardBlocks,
      listSettings.value.cardTitleField,
      Object.fromEntries(
        listLeafConfigs.value
          .filter((col: any) => col?.field)
          .map((col: any) => [
            col.field,
            {
              label: col.label,
              component: col.component || col.originalComponent,
            },
          ]),
      ),
    ),
    dialog: listSettings.value.dialog,
    drawer: listSettings.value.drawer,
    page: listSettings.value.page,
    layout: listSettings.value.layout,
    buttons: listSettings.value.buttons,
    buttonHooks: buttonHooks.value,
    showConfirmButton: listSettings.value.showConfirmButton,
    afterSaveAction: listSettings.value.afterSaveAction,
    enableStartWorkflowOnAdd: listSettings.value.enableStartWorkflowOnAdd,
    showWorkflowStatusColumn: listSettings.value.showWorkflowStatusColumn,
    approvalDetailDrawerSize: listSettings.value.approvalDetailDrawerSize,
    subTableButtons: listSettings.value.subTableButtons,
    customButtons: normalizeCustomButtons(listSettings.value.customButtons),
    tree: listSettings.value.tree,
    viewTabs: normalizeViewTabsConfig(listSettings.value.viewTabs),
  };
}

// 设置组件数据
function mapFilterFieldsFromData(fields: any[]) {
  return (fields || []).map((qf: any) =>
    enrichSelectorFilterField(qf, availableFields.value),
  );
}

function setData(data: any) {
  // 每次加载配置时重置「显式」标记，由下方字段是否存在决定
  approvalDetailExplicit.value = false;
  workflowStatusColumnExplicit.value = false;

  queryFields.value = mapFilterFieldsFromData(data?.queryFields);
  sidebarFilterFields.value = mapFilterFieldsFromData(
    data?.sidebarFilterFields,
  ).map((f: any) => ({
    ...f,
    sidebarDisplayStyle:
      f.sidebarDisplayStyle || inferDefaultSidebarDisplayStyle(f),
    facetShowSearch: f.facetShowSearch ?? true,
    facetShowCheckbox: f.facetShowCheckbox ?? true,
    facetMaxHeight: f.facetMaxHeight ?? 160,
  }));

  // 重置列表字段，确保 options 中的 tagType 属性存在，并恢复关联组件配置
  loadListColumnsFromData(data?.columns || []);

  // 设置列表类型（默认 table）
  listSettings.value.listType = data?.listType || 'table';

  listSettings.value.split = {
    rightListType: data?.split?.rightListType || 'table',
    width: data?.split?.width ?? 280,
    minWidth: data?.split?.minWidth ?? 220,
    maxWidth: data?.split?.maxWidth ?? 400,
    collapsible: data?.split?.collapsible ?? true,
    defaultCollapsed: data?.split?.defaultCollapsed ?? false,
    submitMode: data?.split?.submitMode ?? 'auto',
    showReset: data?.split?.showReset ?? true,
    showRightSearch: data?.split?.showRightSearch ?? false,
    title: data?.split?.title || '',
  };

  if (listSettings.value.listType === 'split') {
    dedupeSplitFilterFields();
    if (!listSettings.value.split.showRightSearch) {
      migrateTopFiltersToSidebar();
    } else {
      syncSplitFilterUnifiedFromStores();
    }
  } else if (sidebarFilterFields.value.length > 0) {
    migrateSidebarFiltersToQuery();
  }

  if (activeTab.value === 'sidebar') {
    activeTab.value = 'query';
  }

  // 合并 table 设置（使用默认值）
  listSettings.value.table = {
    showPagination: data?.table?.showPagination ?? true,
    pageSize: data?.table?.pageSize || 20,
    showIndex: data?.table?.showIndex ?? true,
    showSelection: data?.table?.showSelection ?? true,
    stripe: data?.table?.stripe ?? true,
    border: data?.table?.border ?? true,
    size: data?.table?.size || 'default',
    height: data?.table?.height || 'auto',
    defaultSort: Array.isArray(data?.table?.defaultSort)
      ? data.table.defaultSort
      : (data?.table?.defaultSort?.field
        ? [
            {
              field: data.table.defaultSort.field,
              order: data.table.defaultSort.order || 'desc',
            },
          ]
        : []),
    defaultFilters: Array.isArray(data?.table?.defaultFilters)
      ? data.table.defaultFilters
      : [],
    defaultFilterMode:
      data?.table?.defaultFilterMode === 'sql' ? 'sql' : 'conditions',
    defaultFilterSql: data?.table?.defaultFilterSql || '',
    defaultFilterLogic:
      data?.table?.defaultFilterLogic === 'or' ? 'or' : 'and',
    showSummary: data?.table?.showSummary ?? false,
    summaryType: data?.table?.summaryType || 'sum',
    summaryPrecision: data?.table?.summaryPrecision ?? 2,
  };

  // 合并 card 设置（使用默认值）
  listSettings.value.card = {
    columns: data?.card?.columns ?? 4,
    gap: data?.card?.gap ?? 16,
    shadow: data?.card?.shadow || 'hover',
    pageSize: data?.card?.pageSize ?? 12,
    showPagination: data?.card?.showPagination ?? true,
  };

  // 恢复卡片区块（兼容旧 cardFields）
  const fieldMeta: Record<string, { label?: string; component?: string }> = {};
  for (const col of listLeafConfigs.value) {
    if (col?.field) {
      fieldMeta[col.field] = {
        label: col.label,
        component: col.component || col.originalComponent,
      };
    }
  }
  const normalizedCard = normalizeListCardBlocks(data || {}, fieldMeta);
  listSettings.value.cardBlocks = normalizedCard.cardBlocks;
  listSettings.value.cardTitleField = normalizedCard.cardTitleField;
  listSettings.value.cardFields = normalizedCard.cardFields;
  selectedCardFieldKey.value = null;

  // 设置容器类型（默认 drawer）
  listSettings.value.containerType = data?.containerType || 'drawer';

  // 合并 dialog 设置（使用默认值）
  listSettings.value.dialog = {
    width: data?.dialog?.width || '800px',
    fullscreen: data?.dialog?.fullscreen ?? false,
    draggable: data?.dialog?.draggable ?? true,
    closeOnClickModal: data?.dialog?.closeOnClickModal ?? true,
    closeOnPressEscape: data?.dialog?.closeOnPressEscape ?? true,
  };

  // 合并 drawer 设置（使用默认值）
  listSettings.value.drawer = {
    size: data?.drawer?.size || '800px',
    direction: data?.drawer?.direction || 'rtl',
    withHeader: data?.drawer?.withHeader ?? true,
    closeOnClickModal: data?.drawer?.closeOnClickModal ?? true,
    closeOnPressEscape: data?.drawer?.closeOnPressEscape ?? true,
  };

  // 合并 page 设置（使用默认值）
  listSettings.value.page = {
    showBackButton: data?.page?.showBackButton ?? true,
    openInNewTab: data?.page?.openInNewTab ?? true,
  };

  // 合并 layout 设置（使用默认值）
  listSettings.value.layout = {
    showBackButton: data?.layout?.showBackButton ?? true,
    renderMode: data?.layout?.renderMode || 'condition',
  };

  // 合并 buttons 设置（使用默认值）
  listSettings.value.buttons = {
    showAdd: data?.buttons?.showAdd ?? true,
    showEdit: data?.buttons?.showEdit ?? true,
    showDelete: data?.buttons?.showDelete ?? true,
    showView: data?.buttons?.showView ?? true,
    showExport: data?.buttons?.showExport ?? true,
    showImport: data?.buttons?.showImport ?? false,
    showBatchDelete: data?.buttons?.showBatchDelete ?? true,
    showApprovalDetail: isWorkflowForm.value,
  };
  approvalDetailExplicit.value =
    data?.buttons?.showApprovalDetail !== undefined &&
    data?.buttons?.showApprovalDetail !== null;
  if (approvalDetailExplicit.value) {
    listSettings.value.buttons.showApprovalDetail =
      !!data.buttons.showApprovalDetail;
  }

  buttonHooks.value = normalizeListButtonHooks(data?.buttonHooks);

  // 恢复确认按钮显示配置（流程表单默认关闭，其他类型默认打开）
  const defaultShowConfirm = !isWorkflowForm.value;
  listSettings.value.showConfirmButton =
    data?.showConfirmButton ?? defaultShowConfirm;

  // 恢复保存后行为配置（兼容旧版 closeAfterSave 布尔值）
  if (data?.afterSaveAction) {
    listSettings.value.afterSaveAction = data.afterSaveAction;
  } else if (data?.closeAfterSave === false) {
    listSettings.value.afterSaveAction = 'editMode';
  } else {
    listSettings.value.afterSaveAction = 'close';
  }

  // 恢复新增时可发起流程配置（流程表单默认打开）
  const defaultEnableWorkflow = isWorkflowForm.value;
  listSettings.value.enableStartWorkflowOnAdd =
    data?.enableStartWorkflowOnAdd ?? defaultEnableWorkflow;

  // 流程表单审批状态列（默认开启；仅配置里显式存在时才锁定）
  workflowStatusColumnExplicit.value =
    data?.showWorkflowStatusColumn !== undefined &&
    data?.showWorkflowStatusColumn !== null;
  listSettings.value.showWorkflowStatusColumn = workflowStatusColumnExplicit.value
    ? !!data.showWorkflowStatusColumn
    : isWorkflowForm.value;

  listSettings.value.approvalDetailDrawerSize =
    data?.approvalDetailDrawerSize || '90%';

  // 恢复子表操作按钮
  listSettings.value.subTableButtons = data?.subTableButtons || [];

  // 恢复自定义按钮（兼容旧数据：api/event 迁移为 link）
  listSettings.value.customButtons = normalizeCustomButtons(
    data?.customButtons || [],
  );
  for (const btn of listSettings.value.customButtons) {
    if (btn.actionType === 'print_template') {
      void ensureListButtonPrintParamSchema(btn);
    }
  }

  // 恢复树形表格配置
  listSettings.value.tree = {
    enabled: data?.tree?.enabled ?? false,
    parentField: data?.tree?.parentField || 'parent_id',
    lazy: data?.tree?.lazy ?? false,
    defaultExpandAll: data?.tree?.defaultExpandAll ?? false,
    indent: data?.tree?.indent ?? 16,
    checkStrictly: data?.tree?.checkStrictly ?? false,
  };

  listSettings.value.viewTabs = normalizeViewTabsConfig(data?.viewTabs);

  void syncListColumnOptionsAfterLoad();
}

defineExpose({
  getData,
  setData,
});
</script>

<template>
  <div class="dark:bg-background-deep flex h-full min-h-0 w-full overflow-hidden">
    <!-- 右侧属性配置区 -->
    <div
      class="bg-card flex h-[calc(100%-12px)] min-h-0 w-[320px] flex-col rounded-[8px]"
      :class="{ 'ml-4': !props.embedded }"
    >
      <!-- Tabs 导航 -->
      <div class="px-3 py-4 pb-0">
        <ZqTabs v-model="activeTab" :items="tabItems" />
      </div>

      <!-- Tab 内容 -->
      <div class="min-h-0 flex-1 overflow-hidden">
        <!-- Tab 1: 查询字段 -->
        <div v-show="activeTab === 'query'" class="h-full">
          <ElScrollbar class="h-full">
            <div class="p-4">
              <div class="border-border mb-4 flex items-center justify-between">
                <span class="text-muted-foreground text-xs">{{
                  listSettings.listType === 'split'
                    ? $t('form-manager.listDesign.splitFilterSelectionTip')
                    : $t('form-manager.listDesign.querySelectionTip')
                }}</span>
                <ElCheckbox
                  v-if="
                    availableFields.length > 0 &&
                    listSettings.listType === 'split'
                  "
                  v-model="isSplitFilterAllSelected"
                  :indeterminate="isSplitFilterIndeterminate"
                  size="small"
                >
                  {{ $t('form-manager.listDesign.selectAll') }}
                </ElCheckbox>
                <ElCheckbox
                  v-else-if="availableFields.length > 0"
                  v-model="isQueryAllSelected"
                  :indeterminate="isQueryIndeterminate"
                  size="small"
                >
                  {{ $t('form-manager.listDesign.selectAll') }}
                </ElCheckbox>
              </div>
              <ElCheckboxGroup
                v-if="listSettings.listType === 'split'"
                v-model="selectedSplitFilterFieldKeys"
                class="flex flex-col gap-2"
              >
                <div
                  v-for="field in availableFields"
                  :key="field.field"
                  class="border-border bg-background hover:border-primary flex items-center rounded border p-3"
                >
                  <ElCheckbox :label="field.field" class="!mr-0 w-full">
                    <div class="flex flex-col">
                      <span class="text-foreground text-sm font-medium">{{
                        field.label
                      }}</span>
                      <span class="text-muted-foreground text-xs">{{
                        field.field
                      }}</span>
                    </div>
                  </ElCheckbox>
                </div>
              </ElCheckboxGroup>
              <ElCheckboxGroup
                v-else
                v-model="selectedQueryFieldKeys"
                class="flex flex-col gap-2"
              >
                <div
                  v-for="field in availableFields"
                  :key="field.field"
                  class="border-border bg-background hover:border-primary flex items-center rounded border p-3"
                >
                  <ElCheckbox :label="field.field" class="!mr-0 w-full">
                    <div class="flex flex-col">
                      <span class="text-foreground text-sm font-medium">{{
                        field.label
                      }}</span>
                      <span class="text-muted-foreground text-xs">{{
                        field.field
                      }}</span>
                    </div>
                  </ElCheckbox>
                </div>
              </ElCheckboxGroup>
              <div
                v-if="availableFields.length === 0"
                class="text-muted-foreground py-8 text-center"
              >
                {{ $t('form-manager.listDesign.noAvailableFields') }}
              </div>
            </div>
          </ElScrollbar>
        </div>

        <!-- Tab 2: 列表字段 -->
        <div v-show="activeTab === 'columns'" class="h-full">
          <ElScrollbar class="h-full">
            <div class="p-4">
              <div
                class="mb-4 flex items-center justify-between pb-2"
              >
                <span class="text-muted-foreground text-xs">{{
                  $t('form-manager.listDesign.listSelectionTip')
                }}</span>
                <ElCheckbox
                  v-if="availableFields.length > 0"
                  v-model="isListAllSelected"
                  :indeterminate="isListIndeterminate"
                  size="small"
                >
                  {{ $t('form-manager.listDesign.selectAll') }}
                </ElCheckbox>
              </div>
              <ElCheckboxGroup
                v-model="selectedListColumnKeys"
                class="flex flex-col gap-2"
              >
                <div
                  v-for="field in availableFields"
                  :key="field.field"
                  class="border-border bg-background hover:border-primary flex items-center rounded border p-3"
                >
                  <ElCheckbox :label="field.field" class="!mr-0 w-full">
                    <div class="flex flex-col">
                      <span class="text-foreground text-sm font-medium">{{
                        field.label
                      }}</span>
                      <span class="text-muted-foreground text-xs">{{
                        field.field
                      }}</span>
                    </div>
                  </ElCheckbox>
                </div>
              </ElCheckboxGroup>
              <div
                v-if="availableFields.length === 0"
                class="text-muted-foreground py-8 text-center"
              >
                {{ $t('form-manager.listDesign.noAvailableFields') }}
              </div>
            </div>
          </ElScrollbar>
        </div>

        <!-- Tab 3: 列表属性 -->
        <div v-show="activeTab === 'properties'" class="h-full">
          <ElScrollbar class="h-full">
            <div class="flex flex-col gap-3 px-4 pb-4">
              <ListDisplaySettingsPanel
                v-model="listDisplaySettings"
                :tree-field-options="availableFields"
                :show-cursor-pagination="true"
                :show-tree-lazy="true"
              />

              <ViewFormSettingsPanel
                v-model="viewFormSettings"
                :available-fields="availableFields"
              />

              <ElForm :model="listSettings" label-position="top" size="small">
                <div class="flex flex-col gap-3">
                <!-- 视图 Tab 切换 -->
                <ZqCollapsePanel
                  v-if="showViewTabsConfig"
                  :title="$t('form-manager.listDesign.viewTabsTitle')"
                  :default-expanded="false"
                >
                  <ElFormItem
                    :label="$t('form-manager.listDesign.enableViewTabs')"
                    class="!mb-2"
                  >
                    <ElSwitch v-model="listSettings.viewTabs.enabled" />
                  </ElFormItem>
                  <div class="text-muted-foreground mb-3 text-xs">
                    {{ $t('form-manager.listDesign.enableViewTabsTip') }}
                  </div>
                  <ElFormItem
                    v-if="listSettings.viewTabs.enabled"
                    :label="$t('form-manager.listDesign.viewTabsSelect')"
                    class="!mb-2"
                  >
                    <ElSelect
                      v-model="listSettings.viewTabs.viewIds"
                      multiple
                      filterable
                      collapse-tags
                      collapse-tags-tooltip
                      class="w-full"
                      :placeholder="
                        $t('form-manager.listDesign.viewTabsSelectPlaceholder')
                      "
                    >
                      <ElOption
                        v-for="opt in viewTabOptions"
                        :key="opt.id"
                        :label="opt.name"
                        :value="opt.id"
                      >
                        <div class="flex items-center justify-between gap-2">
                          <span>{{ opt.name }}</span>
                          <span class="text-muted-foreground text-xs">{{
                            opt.typeLabel
                          }}</span>
                        </div>
                      </ElOption>
                    </ElSelect>
                  </ElFormItem>
                  <ElFormItem
                    v-if="listSettings.viewTabs.enabled"
                    :label="$t('form-manager.listDesign.viewTabsKeepAlive')"
                    class="!mb-0"
                  >
                    <ElSwitch v-model="listSettings.viewTabs.keepAlive" />
                  </ElFormItem>
                  <div
                    v-if="listSettings.viewTabs.enabled"
                    class="text-muted-foreground mt-1 text-xs"
                  >
                    {{ $t('form-manager.listDesign.viewTabsKeepAliveTip') }}
                  </div>
                </ZqCollapsePanel>

                <!-- 按钮显示 -->
                <ZqCollapsePanel
                  :title="$t('form-manager.listDesign.buttonDisplay')"
                  :default-expanded="false"
                >
                  <!-- 列表头部按钮 -->
                  <div class="mb-3 mt-2">
                    <div class="text-muted-foreground mb-2 text-xs font-medium">
                      {{ $t('form-manager.listDesign.toolbarButtons') }}
                    </div>

                    <div class="list-button-switch-item">
                      <div class="list-button-switch-row">
                        <span>{{ $t('form-manager.listDesign.addBtn') }}</span>
                        <ElSwitch
                          v-model="listSettings.buttons.showAdd"
                          size="small"
                        />
                      </div>
                      <div
                        v-if="listSettings.buttons.showAdd"
                        class="list-button-hook-panel"
                      >
                        <ListButtonHooksPanel
                          v-model="buttonHooks"
                          button="add"
                          :columns="getMergedListColumns()"
                          :query-fields="queryFields"
                          :pk-field="resolvedPkField"
                        />
                      </div>
                    </div>

                    <div class="list-button-switch-item">
                      <div class="list-button-switch-row">
                        <span>{{
                          $t('form-manager.listDesign.batchDeleteBtn')
                        }}</span>
                        <ElSwitch
                          v-model="listSettings.buttons.showBatchDelete"
                          size="small"
                        />
                      </div>
                      <div
                        v-if="listSettings.buttons.showBatchDelete"
                        class="list-button-hook-panel"
                      >
                        <ListButtonHooksPanel
                          v-model="buttonHooks"
                          button="batchDelete"
                          :columns="getMergedListColumns()"
                          :query-fields="queryFields"
                          :pk-field="resolvedPkField"
                        />
                      </div>
                    </div>

                    <div class="list-button-switch-item">
                      <div class="list-button-switch-row">
                        <span>{{ $t('form-manager.listDesign.exportBtn') }}</span>
                        <ElSwitch
                          v-model="listSettings.buttons.showExport"
                          size="small"
                        />
                      </div>
                      <div
                        v-if="listSettings.buttons.showExport"
                        class="list-button-hook-panel"
                      >
                        <ListButtonHooksPanel
                          v-model="buttonHooks"
                          button="export"
                          :columns="getMergedListColumns()"
                          :query-fields="queryFields"
                          :pk-field="resolvedPkField"
                        />
                      </div>
                    </div>

                    <div class="list-button-switch-item">
                      <div class="list-button-switch-row">
                        <span>{{ $t('form-manager.listDesign.importBtn') }}</span>
                        <ElSwitch
                          v-model="listSettings.buttons.showImport"
                          size="small"
                        />
                      </div>
                      <div
                        v-if="listSettings.buttons.showImport"
                        class="list-button-hook-panel"
                      >
                        <ListButtonHooksPanel
                          v-model="buttonHooks"
                          button="import"
                          :columns="getMergedListColumns()"
                          :query-fields="queryFields"
                          :pk-field="resolvedPkField"
                        />
                      </div>
                    </div>
                  </div>

                  <!-- 列表项操作按钮 -->
                  <div class="mt-3">
                    <div class="text-muted-foreground mb-2 text-xs font-medium">
                      {{ $t('form-manager.listDesign.rowActionButtons') }}
                    </div>

                    <div class="list-button-switch-item">
                      <div class="list-button-switch-row">
                        <span>{{ $t('form-manager.listDesign.viewBtn') }}</span>
                        <ElSwitch
                          v-model="listSettings.buttons.showView"
                          size="small"
                        />
                      </div>
                      <div
                        v-if="listSettings.buttons.showView"
                        class="list-button-hook-panel"
                      >
                        <ListButtonHooksPanel
                          v-model="buttonHooks"
                          button="view"
                          :columns="getMergedListColumns()"
                          :query-fields="queryFields"
                          :pk-field="resolvedPkField"
                        />
                      </div>
                    </div>

                    <div class="list-button-switch-item">
                      <div class="list-button-switch-row">
                        <span>{{ $t('form-manager.listDesign.editBtn') }}</span>
                        <ElSwitch
                          v-model="listSettings.buttons.showEdit"
                          size="small"
                        />
                      </div>
                      <div
                        v-if="listSettings.buttons.showEdit"
                        class="list-button-hook-panel"
                      >
                        <ListButtonHooksPanel
                          v-model="buttonHooks"
                          button="edit"
                          :columns="getMergedListColumns()"
                          :query-fields="queryFields"
                          :pk-field="resolvedPkField"
                        />
                      </div>
                    </div>

                    <div class="list-button-switch-item">
                      <div class="list-button-switch-row">
                        <span>{{
                          $t('form-manager.listDesign.deleteBtn')
                        }}</span>
                        <ElSwitch
                          v-model="listSettings.buttons.showDelete"
                          size="small"
                        />
                      </div>
                      <div
                        v-if="listSettings.buttons.showDelete"
                        class="list-button-hook-panel"
                      >
                        <ListButtonHooksPanel
                          v-model="buttonHooks"
                          button="delete"
                          :columns="getMergedListColumns()"
                          :query-fields="queryFields"
                          :pk-field="resolvedPkField"
                        />
                      </div>
                    </div>
                  </div>

                  <div v-if="isWorkflowForm" class="mt-3 space-y-3">
                    <div>
                      <ElFormItem
                        :label="
                          $t('form-manager.listDesign.enableStartWorkflowOnAdd')
                        "
                        class="!mb-2"
                      >
                        <ElSwitch
                          v-model="listSettings.enableStartWorkflowOnAdd"
                        />
                      </ElFormItem>
                      <div class="text-muted-foreground text-xs">
                        {{
                          $t(
                            'form-manager.listDesign.enableStartWorkflowOnAddTip',
                          )
                        }}
                      </div>
                    </div>
                    <div>
                      <ElFormItem
                        :label="
                          $t('form-manager.listDesign.approvalDetailBtn')
                        "
                        class="!mb-2"
                      >
                        <ElSwitch
                          v-model="listSettings.buttons.showApprovalDetail"
                          @change="approvalDetailExplicit = true"
                        />
                      </ElFormItem>
                      <div class="text-muted-foreground text-xs">
                        {{
                          $t('form-manager.listDesign.approvalDetailBtnTip')
                        }}
                      </div>
                    </div>
                    <div>
                      <ElFormItem
                        :label="
                          $t('form-manager.listDesign.showWorkflowStatusColumn')
                        "
                        class="!mb-2"
                      >
                        <ElSwitch
                          v-model="listSettings.showWorkflowStatusColumn"
                          @change="workflowStatusColumnExplicit = true"
                        />
                      </ElFormItem>
                      <div class="text-muted-foreground text-xs">
                        {{
                          $t(
                            'form-manager.listDesign.showWorkflowStatusColumnTip',
                          )
                        }}
                      </div>
                    </div>
                    <div>
                      <ElFormItem
                        :label="
                          $t(
                            'form-manager.listDesign.approvalDetailDrawerSize',
                          )
                        "
                        class="!mb-2"
                      >
                        <ElSelect
                          v-model="listSettings.approvalDetailDrawerSize"
                          class="w-full"
                          filterable
                          allow-create
                          default-first-option
                          :placeholder="
                            $t(
                              'form-manager.listDesign.containerSizePlaceholder',
                            )
                          "
                        >
                          <ElOption label="600px" value="600px" />
                          <ElOption label="800px" value="800px" />
                          <ElOption label="1000px" value="1000px" />
                          <ElOption label="1200px" value="1200px" />
                          <ElOption label="50%" value="50%" />
                          <ElOption label="60%" value="60%" />
                          <ElOption label="70%" value="70%" />
                          <ElOption label="80%" value="80%" />
                          <ElOption label="90%" value="90%" />
                        </ElSelect>
                      </ElFormItem>
                      <div class="text-muted-foreground text-xs">
                        {{
                          $t(
                            'form-manager.listDesign.approvalDetailDrawerSizeTip',
                          )
                        }}
                      </div>
                    </div>
                  </div>
                </ZqCollapsePanel>

                <!-- 子表操作按钮 -->
                <ZqCollapsePanel
                  v-if="props.subTables && props.subTables.length > 0"
                  :title="$t('form-manager.listDesign.subTableButtons')"
                  :default-expanded="true"
                >
                  <div class="text-muted-foreground mb-2 text-xs">
                    {{ $t('form-manager.listDesign.subTableButtonsTip') }}
                  </div>
                  <div class="mb-2">
                    <ElButton plain size="small" @click="addSubTableButton">
                      {{ $t('form-manager.listDesign.addSubTableButton') }}
                    </ElButton>
                  </div>

                  <div
                    v-if="listSettings.subTableButtons.length > 0"
                    class="flex flex-col gap-3"
                  >
                    <draggable
                      v-model="listSettings.subTableButtons"
                      item-key="id"
                      handle=".drag-handle"
                      animation="200"
                      class="flex flex-col gap-3"
                    >
                      <template #item="{ element, index }">
                        <div
                          class="border-border bg-background rounded-lg border p-3"
                        >
                          <!-- 按钮基础信息 -->
                          <div class="mb-3 flex items-center gap-2">
                            <div
                              class="drag-handle text-muted-foreground hover:text-foreground flex cursor-move items-center justify-center"
                            >
                              <GripVertical class="h-4 w-4" />
                            </div>
                            <ElInput
                              v-model="element.buttonText"
                              size="small"
                              :placeholder="
                                $t('form-manager.listDesign.subTableButtonText')
                              "
                              class="flex-1"
                            />
                            <ElButton
                              link
                              type="danger"
                              :icon="Trash2"
                              @click="removeSubTableButton(index)"
                            />
                            <ElButton
                              link
                              type="primary"
                              @click="toggleSubTableButtonExpand(element.id)"
                            >
                              <ElIcon>
                                <ArrowDown
                                  v-if="expandedSubTableButtons.has(element.id)"
                                />
                                <ArrowRight v-else />
                              </ElIcon>
                            </ElButton>
                          </div>

                          <!-- 按钮配置（可折叠） -->
                          <div
                            v-show="expandedSubTableButtons.has(element.id)"
                            class="flex flex-col gap-2"
                          >
                            <!-- 子表选择 -->
                            <ElFormItem
                              :label="
                                $t('form-manager.listDesign.selectSubTable')
                              "
                              class="!mb-0"
                            >
                              <ElSelect
                                v-model="element.subTableName"
                                size="small"
                                class="w-full"
                                :placeholder="
                                  $t(
                                    'form-manager.listDesign.selectSubTablePlaceholder',
                                  )
                                "
                                @change="
                                  (val) => onSubTableSelect(element, val)
                                "
                              >
                                <ElOption
                                  v-for="subTable in props.subTables"
                                  :key="subTable.tableName"
                                  :label="subTable.alias || subTable.tableName"
                                  :value="subTable.tableName"
                                />
                              </ElSelect>
                            </ElFormItem>

                            <!-- 子表单选择 -->
                            <ElFormItem
                              :label="
                                $t('form-manager.listDesign.selectSubForm')
                              "
                              class="!mb-0"
                            >
                              <ElSelect
                                v-model="element.subFormCode"
                                size="small"
                                class="w-full"
                                :placeholder="
                                  $t(
                                    'form-manager.listDesign.selectSubFormPlaceholder',
                                  )
                                "
                                :loading="formsLoading"
                                filterable
                                clearable
                              >
                                <ElOption
                                  v-for="form in publishedForms"
                                  :key="form.code"
                                  :label="form.name"
                                  :value="form.code"
                                >
                                  <div
                                    class="flex items-center justify-between"
                                  >
                                    <span>{{ form.name }}</span>
                                    <span class="ml-2 flex items-center gap-2 text-xs text-gray-400">
                                      <ElTag
                                        v-if="isExternalPublishedForm(form)"
                                        size="small"
                                        type="info"
                                        effect="plain"
                                      >
                                        {{
                                          $t('form-manager.sharedFromApp', {
                                            app:
                                              form.application_name ||
                                              form.application_id,
                                          })
                                        }}
                                      </ElTag>
                                      <span>{{ form.code }}</span>
                                    </span>
                                  </div>
                                </ElOption>
                              </ElSelect>
                            </ElFormItem>

                            <!-- 外键字段（只读） -->
                            <ElFormItem
                              :label="
                                $t('form-manager.listDesign.foreignKeyField')
                              "
                              class="!mb-0"
                            >
                              <ElInput
                                v-model="element.foreignKeyField"
                                size="small"
                                disabled
                                :placeholder="
                                  $t(
                                    'form-manager.listDesign.foreignKeyFieldPlaceholder',
                                  )
                                "
                              />
                            </ElFormItem>

                            <!-- 按钮样式 -->
                            <div class="border-border rounded border p-2">
                              <div
                                class="text-muted-foreground mb-2 text-xs font-medium"
                              >
                                {{ $t('form-manager.listDesign.buttonStyle') }}
                              </div>
                              <div class="grid grid-cols-2 gap-2">
                                <ElFormItem
                                  :label="
                                    $t('form-manager.listDesign.buttonType')
                                  "
                                  class="!mb-0"
                                >
                                  <ElSelect
                                    v-model="element.buttonType"
                                    size="small"
                                    class="w-full"
                                  >
                                    <ElOption label="Primary" value="primary" />
                                    <ElOption label="Success" value="success" />
                                    <ElOption label="Warning" value="warning" />
                                    <ElOption label="Danger" value="danger" />
                                    <ElOption label="Info" value="info" />
                                    <ElOption label="Default" value="default" />
                                  </ElSelect>
                                </ElFormItem>
                                <ElFormItem
                                  :label="
                                    $t('form-manager.listDesign.buttonIcon')
                                  "
                                  class="!mb-0"
                                >
                                  <ZqIconPicker
                                    v-model="element.buttonIcon"
                                    prefix="lucide"
                                    :auto-fetch-api="false"
                                    class="w-full"
                                  />
                                </ElFormItem>
                              </div>
                            </div>

                            <!-- 容器类型 -->
                            <ElFormItem
                              :label="
                                $t(
                                  'form-manager.listDesign.subFormContainerType',
                                )
                              "
                              class="!mb-0"
                            >
                              <ElRadioGroup
                                v-model="element.containerType"
                                size="small"
                              >
                                <ElRadio value="dialog">Dialog</ElRadio>
                                <ElRadio value="drawer">Drawer</ElRadio>
                                <ElRadio value="layout">Layout</ElRadio>
                              </ElRadioGroup>
                            </ElFormItem>

                            <!-- Dialog 配置 -->
                            <template v-if="element.containerType === 'dialog'">
                              <div class="grid grid-cols-2 gap-2">
                                <ElFormItem
                                  :label="
                                    $t('form-manager.listDesign.dialogWidth')
                                  "
                                  class="!mb-0"
                                >
                                  <ElSelect
                                    v-model="element.containerConfig.width"
                                    size="small"
                                    class="w-full"
                                    filterable
                                    allow-create
                                    default-first-option
                                    :placeholder="
                                      $t(
                                        'form-manager.listDesign.containerSizePlaceholder',
                                      )
                                    "
                                  >
                                    <ElOption label="600px" value="600px" />
                                    <ElOption label="800px" value="800px" />
                                    <ElOption label="1000px" value="1000px" />
                                    <ElOption label="1200px" value="1200px" />
                                    <ElOption label="80%" value="80%" />
                                    <ElOption label="90%" value="90%" />
                                  </ElSelect>
                                </ElFormItem>
                                <ElFormItem
                                  :label="
                                    $t('form-manager.listDesign.fullscreen')
                                  "
                                  class="!mb-0"
                                >
                                  <ElSwitch
                                    v-model="element.containerConfig.fullscreen"
                                    size="small"
                                  />
                                </ElFormItem>
                              </div>
                            </template>

                            <!-- Drawer 配置 -->
                            <template v-if="element.containerType === 'drawer'">
                              <div class="grid grid-cols-2 gap-2">
                                <ElFormItem
                                  :label="
                                    $t('form-manager.listDesign.drawerSize')
                                  "
                                  class="!mb-0"
                                >
                                  <ElSelect
                                    v-model="element.containerConfig.size"
                                    size="small"
                                    class="w-full"
                                    filterable
                                    allow-create
                                    default-first-option
                                    :placeholder="
                                      $t(
                                        'form-manager.listDesign.containerSizePlaceholder',
                                      )
                                    "
                                  >
                                    <ElOption label="600px" value="600px" />
                                    <ElOption label="800px" value="800px" />
                                    <ElOption label="1000px" value="1000px" />
                                    <ElOption label="1200px" value="1200px" />
                                    <ElOption label="50%" value="50%" />
                                    <ElOption label="60%" value="60%" />
                                    <ElOption label="70%" value="70%" />
                                    <ElOption label="80%" value="80%" />
                                  </ElSelect>
                                </ElFormItem>
                                <ElFormItem
                                  :label="
                                    $t(
                                      'form-manager.listDesign.drawerDirection',
                                    )
                                  "
                                  class="!mb-0"
                                >
                                  <ElSelect
                                    v-model="element.containerConfig.direction"
                                    size="small"
                                    class="w-full"
                                  >
                                    <ElOption label="从右往左" value="rtl" />
                                    <ElOption label="从左往右" value="ltr" />
                                    <ElOption label="从上往下" value="ttb" />
                                    <ElOption label="从下往上" value="btt" />
                                  </ElSelect>
                                </ElFormItem>
                              </div>
                            </template>

                            <!-- Layout 配置 -->
                            <!-- <template v-if="element.containerType === 'layout'">
                              <ElFormItem :label="$t('form-manager.listDesign.layoutRenderMode')" class="!mb-0">
                                <ElRadioGroup v-model="element.containerConfig.renderMode" size="small">
                                  <ElRadio value="condition">{{ $t('form-manager.listDesign.conditionRender') }}</ElRadio>
                                  <ElRadio value="route">{{ $t('form-manager.listDesign.routeRender') }}</ElRadio>
                                </ElRadioGroup>
                              </ElFormItem>
                            </template> -->
                          </div>
                        </div>
                      </template>
                    </draggable>
                  </div>

                  <div
                    v-else
                    class="text-muted-foreground py-4 text-center text-xs"
                  >
                    {{ $t('form-manager.listDesign.noSubTableButtons') }}
                  </div>
                </ZqCollapsePanel>

                <!-- 自定义按钮 -->
                <ZqCollapsePanel
                  :title="$t('form-manager.listDesign.customButtons')"
                  :default-expanded="false"
                >
                  <div class="mb-2 flex gap-2">
                    <ElButton plain size="small" @click="addCustomButton">
                      {{ $t('form-manager.listDesign.addCustomButton') }}
                    </ElButton>
                    <ElButton
                      plain
                      size="small"
                      type="success"
                      @click="addGenerateDocumentButton"
                    >
                      {{ $t('form-manager.generateDocument.buttonLabel') }}
                    </ElButton>
                  </div>

                  <div
                    v-if="listSettings.customButtons.length > 0"
                    class="flex flex-col gap-3"
                  >
                    <draggable
                      v-model="listSettings.customButtons"
                      item-key="id"
                      handle=".drag-handle"
                      animation="200"
                      class="flex flex-col gap-3"
                    >
                      <template #item="{ element, index }">
                        <div
                          class="border-border bg-background rounded-lg border p-3"
                        >
                          <!-- 按钮基础信息 -->
                          <div class="mb-3 flex items-center gap-2">
                            <div
                              class="drag-handle text-muted-foreground hover:text-foreground flex cursor-move items-center justify-center"
                            >
                              <GripVertical class="h-4 w-4" />
                            </div>
                            <ElInput
                              v-model="element.name"
                              size="small"
                              :placeholder="
                                $t('form-manager.listDesign.buttonName')
                              "
                              class="flex-1"
                            />
                            <ElButton
                              link
                              type="danger"
                              :icon="Trash2"
                              @click="removeCustomButton(index)"
                            />
                            <ElButton
                              link
                              type="primary"
                              @click="toggleButtonExpand(element.id)"
                            >
                              <ElIcon>
                                <ArrowDown
                                  v-if="expandedButtons.has(element.id)"
                                />
                                <ArrowRight v-else />
                              </ElIcon>
                            </ElButton>
                          </div>

                          <!-- 按钮配置（可折叠） -->
                          <div
                            v-show="expandedButtons.has(element.id)"
                            class="flex flex-col gap-2"
                          >
                            <ElFormItem
                              :label="$t('form-manager.listDesign.buttonType')"
                              class="!mb-0"
                            >
                              <ElSelect
                                v-model="element.type"
                                size="small"
                                class="w-full"
                              >
                                <ElOption label="Primary" value="primary" />
                                <ElOption label="Success" value="success" />
                                <ElOption label="Warning" value="warning" />
                                <ElOption label="Danger" value="danger" />
                                <ElOption label="Info" value="info" />
                                <ElOption label="Default" value="default" />
                              </ElSelect>
                            </ElFormItem>

                            <ElFormItem
                              :label="
                                $t('form-manager.listDesign.buttonPosition')
                              "
                              class="!mb-0"
                            >
                              <ElRadioGroup
                                v-model="element.position"
                                size="small"
                              >
                                <ElRadio
                                  value="toolbar"
                                  :disabled="
                                    element.actionType === 'generate_document'
                                  "
                                >
                                  {{ $t('form-manager.listDesign.toolbar') }}
                                </ElRadio>
                                <ElRadio
                                  value="tools"
                                  :disabled="
                                    element.actionType === 'generate_document'
                                  "
                                >
                                  {{ $t('form-manager.listDesign.tools') }}
                                </ElRadio>
                                <ElRadio value="row">
                                  {{ $t('form-manager.listDesign.row') }}
                                </ElRadio>
                              </ElRadioGroup>
                              <div
                                v-if="
                                  element.actionType === 'generate_document'
                                "
                                class="text-muted-foreground mt-1 text-xs"
                              >
                                {{
                                  $t(
                                    'form-manager.generateDocument.positionHint',
                                  )
                                }}
                              </div>
                              <div
                                v-else-if="
                                  element.actionType === 'print_template'
                                "
                                class="text-muted-foreground mt-1 text-xs"
                              >
                                {{
                                  $t(
                                    'form-manager.listDesign.printTemplatePositionHint',
                                  )
                                }}
                              </div>
                            </ElFormItem>

                            <!-- 图标和显示 -->
                            <div class="border-border rounded border p-2">
                              <div
                                class="text-muted-foreground mb-2 text-xs font-medium"
                              >
                                {{
                                  $t('form-manager.listDesign.iconAndDisplay')
                                }}
                              </div>
                              <ElFormItem
                                :label="
                                  $t('form-manager.listDesign.buttonIcon')
                                "
                                class="!mb-0"
                              >
                                <ZqIconPicker
                                  v-model="element.icon"
                                  prefix="lucide"
                                  :auto-fetch-api="false"
                                  class="w-full"
                                />
                              </ElFormItem>
                              <div class="mt-2 flex items-center gap-1">
                                <ElSwitch
                                  v-model="element.iconOnly"
                                  size="small"
                                />
                                <span class="text-xs">{{
                                  $t('form-manager.listDesign.iconOnly')
                                }}</span>
                              </div>
                            </div>

                            <!-- 样式属性 -->
                            <div class="border-border rounded border p-2">
                              <div
                                class="text-muted-foreground mb-2 text-xs font-medium"
                              >
                                {{ $t('form-manager.listDesign.styleOptions') }}
                              </div>
                              <div class="grid grid-cols-2 gap-2">
                                <div class="flex items-center gap-1">
                                  <ElSwitch
                                    v-model="element.plain"
                                    size="small"
                                  />
                                  <span class="text-xs">{{
                                    $t('form-manager.listDesign.plain')
                                  }}</span>
                                </div>
                                <div class="flex items-center gap-1">
                                  <ElSwitch
                                    v-model="element.round"
                                    size="small"
                                  />
                                  <span class="text-xs">{{
                                    $t('form-manager.listDesign.round')
                                  }}</span>
                                </div>
                                <div class="flex items-center gap-1">
                                  <ElSwitch
                                    v-model="element.circle"
                                    size="small"
                                  />
                                  <span class="text-xs">{{
                                    $t('form-manager.listDesign.circle')
                                  }}</span>
                                </div>
                                <div class="flex items-center gap-1">
                                  <ElSwitch
                                    v-model="element.text"
                                    size="small"
                                  />
                                  <span class="text-xs">{{
                                    $t('form-manager.listDesign.textBtn')
                                  }}</span>
                                </div>
                                <div class="flex items-center gap-1">
                                  <ElSwitch
                                    v-model="element.link"
                                    size="small"
                                  />
                                  <span class="text-xs">{{
                                    $t('form-manager.listDesign.linkBtn')
                                  }}</span>
                                </div>
                              </div>
                              <ElFormItem
                                :label="
                                  $t('form-manager.listDesign.buttonSize')
                                "
                                class="!mb-0 mt-2"
                              >
                                <ElSelect
                                  v-model="element.size"
                                  size="small"
                                  class="w-full"
                                >
                                  <ElOption
                                    :label="
                                      $t('form-manager.listDesign.sizeLarge')
                                    "
                                    value="large"
                                  />
                                  <ElOption
                                    :label="
                                      $t('form-manager.listDesign.sizeDefault')
                                    "
                                    value="default"
                                  />
                                  <ElOption
                                    :label="
                                      $t('form-manager.listDesign.sizeSmall')
                                    "
                                    value="small"
                                  />
                                </ElSelect>
                              </ElFormItem>
                            </div>

                            <!-- 状态控制 -->
                            <div class="border-border rounded border p-2">
                              <div
                                class="text-muted-foreground mb-2 text-xs font-medium"
                              >
                                {{ $t('form-manager.listDesign.stateControl') }}
                              </div>
                              <div class="mb-2 flex items-center gap-1">
                                <ElSwitch
                                  v-model="element.disabled"
                                  size="small"
                                />
                                <span class="text-xs">{{
                                  $t('form-manager.listDesign.disabled')
                                }}</span>
                              </div>
                              <ElFormItem
                                :label="
                                  $t(
                                    'form-manager.listDesign.disabledCondition',
                                  )
                                "
                                class="!mb-0"
                              >
                                <ElInput
                                  v-model="element.disabledCondition"
                                  size="small"
                                  :placeholder="
                                    $t(
                                      'form-manager.listDesign.disabledConditionPlaceholder',
                                    )
                                  "
                                />
                              </ElFormItem>
                            </div>

                            <!-- 提示和徽标 -->
                            <ElFormItem
                              :label="$t('form-manager.listDesign.tooltip')"
                              class="!mb-0"
                            >
                              <ElInput
                                v-model="element.tooltip"
                                size="small"
                                :placeholder="
                                  $t(
                                    'form-manager.listDesign.tooltipPlaceholder',
                                  )
                                "
                              />
                            </ElFormItem>

                            <div class="grid grid-cols-2 gap-2">
                              <ElFormItem
                                :label="$t('form-manager.listDesign.badge')"
                                class="!mb-0"
                              >
                                <ElInput
                                  v-model="element.badge"
                                  size="small"
                                  :placeholder="
                                    $t(
                                      'form-manager.listDesign.badgePlaceholder',
                                    )
                                  "
                                />
                              </ElFormItem>
                              <ElFormItem
                                :label="$t('form-manager.listDesign.badgeType')"
                                class="!mb-0"
                              >
                                <ElSelect
                                  v-model="element.badgeType"
                                  size="small"
                                  class="w-full"
                                >
                                  <ElOption label="Primary" value="primary" />
                                  <ElOption label="Success" value="success" />
                                  <ElOption label="Warning" value="warning" />
                                  <ElOption label="Danger" value="danger" />
                                  <ElOption label="Info" value="info" />
                                </ElSelect>
                              </ElFormItem>
                            </div>

                            <ElFormItem
                              :label="$t('form-manager.listDesign.actionType')"
                              class="!mb-0"
                            >
                              <ElSelect
                                v-model="element.actionType"
                                size="small"
                                class="w-full"
                                @change="
                                  (val: string) =>
                                    onCustomButtonActionTypeChange(element, val)
                                "
                              >
                                <ElOption
                                  :label="
                                    $t('form-manager.listDesign.actionLink')
                                  "
                                  value="link"
                                />
                                <ElOption
                                  :label="
                                    $t('form-design.formLifecycle.action.script')
                                  "
                                  value="script"
                                />
                                <ElOption
                                  :label="
                                    $t('form-design.formLifecycle.action.dataSource')
                                  "
                                  value="dataSource"
                                />
                                <ElOption
                                  :label="
                                    $t('form-design.formLifecycle.action.redirect')
                                  "
                                  value="redirect"
                                />
                                <ElOption
                                  :label="
                                    $t('form-design.formLifecycle.action.message')
                                  "
                                  value="message"
                                />
                                <ElOption
                                  :label="
                                    $t('form-design.formLifecycle.action.workflow')
                                  "
                                  value="workflow"
                                />
                                <ElOption
                                  :label="
                                    $t('form-manager.listDesign.actionPage')
                                  "
                                  value="page"
                                />
                                <ElOption
                                  :label="
                                    $t(
                                      'form-manager.listDesign.actionGenerateDocument',
                                    )
                                  "
                                  value="generate_document"
                                />
                                <ElOption
                                  :label="
                                    $t(
                                      'form-manager.listDesign.actionPrintTemplate',
                                    )
                                  "
                                  value="print_template"
                                />
                              </ElSelect>
                              <div
                                v-if="
                                  element.actionType === 'generate_document'
                                "
                                class="text-muted-foreground mt-1 text-xs"
                              >
                                {{
                                  $t(
                                    'form-manager.generateDocument.buttonTooltip',
                                  )
                                }}
                              </div>
                              <div
                                v-else-if="
                                  element.actionType === 'print_template'
                                "
                                class="text-muted-foreground mt-1 text-xs"
                              >
                                {{
                                  $t(
                                    'form-manager.listDesign.bindPrintTemplatesHint',
                                  )
                                }}
                              </div>
                            </ElFormItem>

                            <!-- 生成单据：绑定模板 -->
                            <template
                              v-if="element.actionType === 'generate_document'"
                            >
                              <ElFormItem
                                :label="
                                  $t(
                                    'form-manager.listDesign.bindDocumentTemplates',
                                  )
                                "
                                class="!mb-0"
                              >
                                <ElSelect
                                  v-model="element.actionConfig.templateIds"
                                  multiple
                                  filterable
                                  clearable
                                  collapse-tags
                                  collapse-tags-tooltip
                                  size="small"
                                  class="w-full"
                                  :loading="documentTemplatesLoading"
                                  :placeholder="
                                    $t(
                                      'form-manager.listDesign.bindDocumentTemplatesPlaceholder',
                                    )
                                  "
                                  @visible-change="
                                    (visible: boolean) =>
                                      visible && loadDocumentTemplates()
                                  "
                                >
                                  <ElOption
                                    v-for="tpl in documentTemplates"
                                    :key="tpl.id"
                                    :label="tpl.name"
                                    :value="tpl.id"
                                  />
                                </ElSelect>
                                <div
                                  class="text-muted-foreground mt-1 text-xs"
                                >
                                  {{
                                    $t(
                                      'form-manager.listDesign.bindDocumentTemplatesHint',
                                    )
                                  }}
                                </div>
                                <div
                                  v-if="
                                    !documentTemplatesLoading &&
                                    documentTemplates.length === 0
                                  "
                                  class="text-muted-foreground mt-1 text-xs"
                                >
                                  {{
                                    $t(
                                      'form-manager.generateDocument.noTemplates',
                                    )
                                  }}
                                </div>
                              </ElFormItem>
                              <ElFormItem
                                :label="
                                  $t('form-manager.generateDocument.autoRefresh')
                                "
                                class="!mb-0"
                              >
                                <ElSwitch
                                  :model-value="
                                    element.actionConfig.autoRefresh !== false
                                  "
                                  size="small"
                                  @change="
                                    (val: string | number | boolean) => {
                                      element.actionConfig.autoRefresh = !!val;
                                    }
                                  "
                                />
                                <div
                                  class="text-muted-foreground mt-1 text-xs"
                                >
                                  {{
                                    $t(
                                      'form-manager.generateDocument.autoRefreshHint',
                                    )
                                  }}
                                </div>
                              </ElFormItem>
                            </template>
                            <!-- 打印：绑定打印模板 -->
                            <template
                              v-if="element.actionType === 'print_template'"
                            >
                              <ElFormItem
                                :label="
                                  $t(
                                    'form-manager.listDesign.bindPrintTemplates',
                                  )
                                "
                                class="!mb-0"
                              >
                                <ElSelect
                                  v-model="element.actionConfig.printTemplateIds"
                                  multiple
                                  filterable
                                  clearable
                                  collapse-tags
                                  collapse-tags-tooltip
                                  size="small"
                                  class="w-full"
                                  :loading="printTemplatesLoading"
                                  :placeholder="
                                    $t(
                                      'form-manager.listDesign.bindPrintTemplatesPlaceholder',
                                    )
                                  "
                                  @visible-change="
                                    (visible: boolean) =>
                                      visible && loadPrintTemplates()
                                  "
                                  @change="
                                    () => ensureListButtonPrintParamSchema(element)
                                  "
                                >
                                  <ElOption
                                    v-for="tpl in printTemplates"
                                    :key="tpl.id"
                                    :label="`${tpl.name} (${tpl.code})`"
                                    :value="tpl.id"
                                  />
                                </ElSelect>
                                <div
                                  class="text-muted-foreground mt-1 text-xs"
                                >
                                  {{
                                    $t(
                                      'form-manager.listDesign.bindPrintTemplatesHint',
                                    )
                                  }}
                                </div>
                                <div
                                  v-if="
                                    !printTemplatesLoading &&
                                    printTemplates.length === 0
                                  "
                                  class="text-muted-foreground mt-1 text-xs"
                                >
                                  {{
                                    $t(
                                      'form-design.attribute.buttonPrintTemplateEmpty',
                                    )
                                  }}
                                </div>
                              </ElFormItem>
                              <ElFormItem
                                v-if="
                                  element.actionConfig.printTemplateIds
                                    ?.length &&
                                  (isListButtonPrintParamSchemaLoading(
                                    element,
                                  ) ||
                                    getListButtonPrintParamSchema(element)
                                      .length > 0)
                                "
                                :label="
                                  $t('print-manager.params.buttonDefaultsTitle')
                                "
                                class="!mb-0"
                              >
                                <div
                                  v-loading="
                                    isListButtonPrintParamSchemaLoading(element)
                                  "
                                  class="w-full"
                                >
                                  <PrintParamPresetForm
                                    v-if="
                                      getListButtonPrintParamSchema(element)
                                        .length > 0
                                    "
                                    :model-value="
                                      getListButtonPrintParamsModel(element)
                                    "
                                    :schema="
                                      getListButtonPrintParamSchema(element)
                                    "
                                    :field-options="listPrintParamFieldOptions"
                                    @update:model-value="
                                      (val) =>
                                        setListButtonPrintParams(element, val)
                                    "
                                  />
                                  <div
                                    class="text-muted-foreground mt-1 text-xs"
                                  >
                                    {{
                                      $t(
                                        'print-manager.params.buttonDefaultsHint',
                                      )
                                    }}
                                  </div>
                                </div>
                              </ElFormItem>
                              <div
                                v-else-if="
                                  element.actionConfig.printTemplateIds
                                    ?.length &&
                                  !isListButtonPrintParamSchemaLoading(
                                    element,
                                  ) &&
                                  isListButtonPrintParamSchemaFailed(element)
                                "
                                class="text-xs text-[var(--el-color-warning)]"
                              >
                                {{
                                  $t('print-manager.params.schemaLoadFailed')
                                }}
                              </div>
                              <div
                                v-else-if="
                                  element.actionConfig.printTemplateIds
                                    ?.length &&
                                  !isListButtonPrintParamSchemaLoading(element)
                                "
                                class="text-muted-foreground text-xs"
                              >
                                {{
                                  $t(
                                    'print-manager.params.buttonDefaultsEmpty',
                                  )
                                }}
                              </div>
                            </template>
                            <template v-if="element.actionType === 'link'">
                              <ElFormItem
                                :label="$t('form-manager.listDesign.linkUrl')"
                                class="!mb-0"
                              >
                                <ElInput
                                  v-model="element.actionConfig.url"
                                  size="small"
                                  :placeholder="
                                    $t(
                                      'form-manager.listDesign.linkUrlPlaceholder',
                                    )
                                  "
                                />
                              </ElFormItem>
                              <ElFormItem
                                :label="
                                  $t('form-manager.listDesign.openInNewTab')
                                "
                                class="!mb-0"
                              >
                                <ElSwitch
                                  v-model="element.actionConfig.openInNewTab"
                                  size="small"
                                />
                              </ElFormItem>
                            </template>

                            <ActionHookConfigFields
                              v-if="isCustomButtonHookActionType(element.actionType)"
                              :action-type="element.actionType"
                              :action-config="element.actionConfig"
                              :columns="getMergedListColumns()"
                              :query-fields="queryFields"
                              :pk-field="resolvedPkField"
                              compact
                            />

                            <!-- Page 类型配置 -->
                            <template v-if="element.actionType === 'page'">
                              <ElFormItem
                                :label="$t('form-manager.listDesign.pageCode')"
                                class="!mb-0"
                              >
                                <ElSelect
                                  v-model="element.actionConfig.pageCode"
                                  size="small"
                                  :placeholder="
                                    $t(
                                      'form-manager.listDesign.pageCodePlaceholder',
                                    )
                                  "
                                  :loading="pagesLoading"
                                  filterable
                                  clearable
                                  class="w-full"
                                >
                                  <ElOption
                                    v-for="page in publishedPages"
                                    :key="page.code"
                                    :label="page.name"
                                    :value="page.code"
                                  >
                                    <div
                                      class="flex items-center justify-between"
                                    >
                                      <span>{{ page.name }}</span>
                                      <span
                                        class="ml-2 text-xs text-gray-400"
                                        >{{ page.code }}</span>
                                    </div>
                                  </ElOption>
                                </ElSelect>
                              </ElFormItem>
                              <ElFormItem
                                :label="
                                  $t('form-manager.listDesign.dialogTitle')
                                "
                                class="!mb-0"
                              >
                                <ElInput
                                  v-model="element.actionConfig.dialogTitle"
                                  size="small"
                                  :placeholder="
                                    $t(
                                      'form-manager.listDesign.dialogTitlePlaceholder',
                                    )
                                  "
                                />
                              </ElFormItem>
                              <div class="grid grid-cols-2 gap-2">
                                <ElFormItem
                                  :label="
                                    $t(
                                      'form-manager.listDesign.pageDialogWidth',
                                    )
                                  "
                                  class="!mb-0"
                                >
                                  <ElInput
                                    v-model="element.actionConfig.dialogWidth"
                                    size="small"
                                    placeholder="80%"
                                  />
                                </ElFormItem>
                                <ElFormItem
                                  :label="
                                    $t(
                                      'form-manager.listDesign.pageDialogFullscreen',
                                    )
                                  "
                                  class="!mb-0"
                                >
                                  <ElSwitch
                                    v-model="
                                      element.actionConfig.dialogFullscreen
                                    "
                                    size="small"
                                  />
                                </ElFormItem>
                              </div>
                            </template>

                            <ElFormItem
                              :label="
                                $t('form-manager.listDesign.showCondition')
                              "
                              class="!mb-0"
                            >
                              <ElInput
                                v-model="element.showCondition"
                                size="small"
                                :placeholder="
                                  $t(
                                    'form-manager.listDesign.showConditionPlaceholder',
                                  )
                                "
                              />
                            </ElFormItem>

                            <ElFormItem
                              :label="
                                $t('form-manager.listDesign.permissionCode')
                              "
                              class="!mb-0"
                            >
                              <ElInput
                                v-model="element.permissionCode"
                                size="small"
                                :placeholder="
                                  $t(
                                    'form-manager.listDesign.permissionCodePlaceholder',
                                  )
                                "
                              />
                            </ElFormItem>
                          </div>
                        </div>
                      </template>
                    </draggable>
                  </div>

                  <div
                    v-else
                    class="text-muted-foreground py-4 text-center text-xs"
                  >
                    {{ $t('form-manager.listDesign.noCustomButtons') }}
                  </div>
                </ZqCollapsePanel>
                </div>
              </ElForm>
            </div>
          </ElScrollbar>
        </div>
      </div>
    </div>
    <!-- 中间主要配置区 -->
    <div class="min-h-0 flex-1 overflow-hidden">
      <ElScrollbar class="h-full">
        <div class="px-3">
          <!-- 查询字段配置（Table/Card 模式） -->
          <div
            v-if="listSettings.listType !== 'split'"
            class="bg-card mb-4 min-h-[350px] rounded-lg shadow-sm"
          >
            <div class="border-border border-b px-4 py-3">
              <h3 class="font-medium">
                {{ $t('form-manager.listDesign.queryConfigTitle') }}
              </h3>
            </div>
            <div class="p-4">
              <div v-if="queryFields.length > 0" class="flex flex-col gap-2">
                <!-- 表头 -->
                <div
                  class="text-muted-foreground flex items-center px-2 text-xs"
                >
                  <div class="w-8 text-center">
                    {{ $t('form-manager.listDesign.sort') }}
                  </div>
                  <div class="w-36 px-2">
                    {{ $t('form-manager.listDesign.displayName') }}
                  </div>
                  <div class="w-28 px-2">
                    {{ $t('form-manager.listDesign.fieldKey') }}
                  </div>
                  <div class="flex-1"></div>
                  <div class="w-28 px-2">
                    {{ $t('form-manager.listDesign.queryType') }}
                  </div>
                  <div class="w-24 px-2">
                    {{ $t('form-manager.listDesign.componentType') }}
                  </div>
                  <div class="w-24 px-2">
                    {{ $t('form-manager.listDesign.width') }}
                  </div>
                  <div class="w-14 px-1 text-center">
                    {{ $t('form-manager.listDesign.hidden') }}
                  </div>
                  <div class="w-14 px-1 text-center">
                    {{ $t('form-manager.listDesign.showTime') }}
                  </div>
                  <div class="w-14 px-1 text-center">
                    {{ $t('form-manager.listDesign.multiple') }}
                  </div>
                  <div class="w-20 px-1 text-center">
                    {{ $t('form-manager.listDesign.caseSensitive') }}
                  </div>
                  <div class="w-10 text-center">
                    {{ $t('form-manager.listDesign.actions') }}
                  </div>
                </div>

                <!-- 列表项 -->
                <draggable
                  v-model="queryFields"
                  item-key="field"
                  handle=".drag-handle"
                  animation="200"
                  class="flex flex-col gap-2"
                >
                  <template #item="{ element, index }">
                    <div
                      class="border-border bg-background hover:border-primary group flex items-center rounded-md border p-2 transition-colors hover:shadow-sm"
                    >
                      <!-- 拖拽手柄 -->
                      <div
                        class="drag-handle text-muted-foreground hover:text-foreground flex w-8 cursor-move items-center justify-center"
                      >
                        <GripVertical class="h-4 w-4" />
                      </div>

                      <!-- 显示名称 (可编辑) -->
                      <div class="w-36 px-2">
                        <ElInput v-model="element.label" size="small" />
                      </div>

                      <!-- 字段键值 (不可编辑) -->
                      <div class="w-28 px-2">
                        <span
                          class="text-muted-foreground truncate text-xs"
                          :title="element.field"
                          >{{ element.field }}</span
                        >
                      </div>

                      <!-- 占位符，把后面的推到右边 -->
                      <div class="flex-1"></div>

                      <!-- 查询类型 -->
                      <div class="w-28 px-2">
                        <ElSelect
                          v-model="element.type"
                          size="small"
                          class="w-full"
                          :disabled="
                            isSelectorComponent(element.originalComponent)
                          "
                        >
                          <!-- 日期组件不显示模糊匹配选项 -->
                          <ElOption
                            v-if="!isDateComponent(element.originalComponent)"
                            :label="$t('form-manager.listDesign.matchLike')"
                            value="like"
                          />
                          <ElOption
                            :label="$t('form-manager.listDesign.matchEq')"
                            value="eq"
                          />
                          <ElOption
                            :label="$t('form-manager.listDesign.matchRange')"
                            value="range"
                          />
                          <ElOption
                            v-if="
                              isSelectorComponent(element.originalComponent)
                            "
                            :label="$t('form-manager.listDesign.matchIn')"
                            value="in"
                          />
                          <!-- 文本输入组件显示空格模糊搜索选项 -->
                          <ElOption
                            v-if="!isDateComponent(element.originalComponent) && !isSelectorComponent(element.originalComponent)"
                            :label="$t('form-manager.listDesign.matchSpaceLikeAnd')"
                            value="space_like_and"
                          />
                          <ElOption
                            v-if="!isDateComponent(element.originalComponent) && !isSelectorComponent(element.originalComponent)"
                            :label="$t('form-manager.listDesign.matchSpaceLikeOr')"
                            value="space_like_or"
                          />
                          <!-- 文本输入组件显示空格精确搜索选项 -->
                          <ElOption
                            v-if="!isDateComponent(element.originalComponent) && !isSelectorComponent(element.originalComponent)"
                            :label="$t('form-manager.listDesign.matchSpaceEqAnd')"
                            value="space_eq_and"
                          />
                          <ElOption
                            v-if="!isDateComponent(element.originalComponent) && !isSelectorComponent(element.originalComponent)"
                            :label="$t('form-manager.listDesign.matchSpaceEqOr')"
                            value="space_eq_or"
                          />
                        </ElSelect>
                      </div>

                      <!-- 组件类型（只读显示，自动继承表单设计） -->
                      <div class="w-24 px-2">
                        <span
                          class="text-muted-foreground text-xs"
                          :title="
                            element.originalComponent || element.component
                          "
                        >
                          {{ getComponentLabel(element.component) }}
                        </span>
                      </div>

                      <!-- 宽度 -->
                      <div class="w-24 px-2">
                        <ElSelect
                          v-model="element.width"
                          size="small"
                          class="w-full"
                        >
                          <ElOption
                            :label="$t('form-manager.listDesign.width18')"
                            :value="3"
                          />
                          <ElOption
                            :label="$t('form-manager.listDesign.width16')"
                            :value="4"
                          />
                          <ElOption
                            :label="$t('form-manager.listDesign.width14')"
                            :value="6"
                          />
                          <ElOption
                            :label="$t('form-manager.listDesign.width13')"
                            :value="8"
                          />
                          <ElOption
                            :label="$t('form-manager.listDesign.width12')"
                            :value="12"
                          />
                          <ElOption
                            :label="$t('form-manager.listDesign.widthFull')"
                            :value="24"
                          />
                        </ElSelect>
                      </div>

                      <!-- 是否隐藏 -->
                      <div class="flex w-14 items-center justify-center px-1">
                        <ElSwitch v-model="element.hidden" size="small" />
                      </div>

                      <!-- 显示时间 (仅日期时间类型字段可用) -->
                      <div class="flex w-14 items-center justify-center px-1">
                        <ElSwitch
                          v-model="element.showTime"
                          size="small"
                          :disabled="
                            !isDateComponent(element.originalComponent) ||
                            !element.dbType?.toLowerCase().includes('timestamp')
                          "
                        />
                      </div>

                      <!-- 是否多选 (下拉框可切换，选择器组件默认开启且不可修改) -->
                      <div class="flex w-14 items-center justify-center px-1">
                        <ElSwitch
                          v-model="element.multiple"
                          size="small"
                          :disabled="element.component !== 'select'"
                        />
                      </div>

                      <!-- 大小写敏感 (仅文本类查询类型有效，如 like/space_and/space_or) -->
                      <div class="flex w-20 items-center justify-center px-1">
                        <ElSwitch
                          v-model="element.caseSensitive"
                          size="small"
                        />
                      </div>

                      <!-- 操作 -->
                      <div class="flex w-10 items-center justify-center">
                        <ElButton
                          link
                          type="danger"
                          :icon="Trash2"
                          @click="removeQueryField(index)"
                        />
                      </div>
                    </div>
                  </template>
                </draggable>
              </div>

              <div
                v-else
                class="text-muted-foreground flex min-h-[270px] flex-col items-center justify-center py-8"
              >
                <div class="bg-muted mb-2 rounded-full p-4">
                  <Search class="h-8 w-8 opacity-50" />
                </div>
                <span class="text-sm">{{
                  $t('form-manager.listDesign.noQueryFields')
                }}</span>
                <span class="text-xs opacity-70">{{
                  $t('form-manager.listDesign.selectQueryTip')
                }}</span>
              </div>
            </div>
          </div>

          <!-- 查询字段配置（分栏模式：侧栏与顶部统一配置，互斥） -->
          <div
            v-if="listSettings.listType === 'split'"
            class="bg-card mb-4 min-h-[350px] rounded-lg shadow-sm"
          >
            <div class="border-border border-b px-4 py-3">
              <h3 class="font-medium">
                {{ $t('form-manager.listDesign.splitQueryConfigTitle') }}
              </h3>
            </div>
            <div class="p-4">
              <div
                v-if="splitFilterUnifiedList.length > 0"
                class="flex flex-col gap-2 overflow-x-auto"
              >
                <div
                  class="text-muted-foreground flex w-full min-w-max items-center px-2 text-xs"
                >
                  <div class="w-8 shrink-0 text-center">
                    {{ $t('form-manager.listDesign.sort') }}
                  </div>
                  <div class="w-28 shrink-0 px-2">
                    {{ $t('form-manager.listDesign.displayName') }}
                  </div>
                  <div class="w-28 shrink-0 px-2">
                    {{ $t('form-manager.listDesign.fieldKey') }}
                  </div>
                  <div class="min-w-4 flex-1"></div>
                  <div class="w-28 shrink-0 px-2">
                    {{ $t('form-manager.listDesign.filterPlacement') }}
                  </div>
                  <div class="w-28 shrink-0 px-2">
                    {{ $t('form-manager.listDesign.queryType') }}
                  </div>
                  <div class="w-24 shrink-0 px-2">
                    {{ $t('form-manager.listDesign.componentType') }}
                  </div>
                  <div class="w-24 shrink-0 px-2">
                    {{ $t('form-manager.listDesign.sidebarDisplayStyle') }}
                  </div>
                  <div class="w-14 shrink-0 px-1 text-center">
                    {{ $t('form-manager.listDesign.sidebarFacetShowSearch') }}
                  </div>
                  <div class="w-28 shrink-0 px-2 text-center whitespace-nowrap">
                    {{ $t('form-manager.listDesign.sidebarFacetShowCheckbox') }}
                  </div>
                  <div class="w-28 shrink-0 px-2 text-center whitespace-nowrap">
                    {{ $t('form-manager.listDesign.sidebarFacetHeightMode') }}
                  </div>
                  <div class="w-28 shrink-0 px-2 text-center whitespace-nowrap">
                    {{ $t('form-manager.listDesign.widthOrHeight') }}
                  </div>
                  <div class="w-14 shrink-0 px-1 text-center">
                    {{ $t('form-manager.listDesign.hidden') }}
                  </div>
                  <div class="w-14 shrink-0 px-1 text-center">
                    {{ $t('form-manager.listDesign.showTime') }}
                  </div>
                  <div class="w-14 shrink-0 px-1 text-center">
                    {{ $t('form-manager.listDesign.multiple') }}
                  </div>
                  <div class="w-20 shrink-0 px-1 text-center">
                    {{ $t('form-manager.listDesign.caseSensitive') }}
                  </div>
                  <div class="w-10 shrink-0 text-center">
                    {{ $t('form-manager.listDesign.actions') }}
                  </div>
                </div>
                <draggable
                  v-model="splitFilterUnifiedList"
                  item-key="field"
                  handle=".drag-handle"
                  animation="200"
                  class="flex w-full min-w-max flex-col gap-2"
                  @end="applySplitFilterStoresFromUnified"
                >
                  <template #item="{ element }">
                    <div
                      class="border-border bg-background hover:border-primary group flex w-full min-w-max items-center rounded-md border p-2 transition-colors hover:shadow-sm"
                    >
                      <div
                        class="drag-handle text-muted-foreground hover:text-foreground flex w-8 shrink-0 cursor-move items-center justify-center"
                      >
                        <GripVertical class="h-4 w-4" />
                      </div>
                      <div class="w-28 shrink-0 px-2">
                        <ElInput v-model="element.label" size="small" />
                      </div>
                      <div class="w-28 shrink-0 px-2">
                        <span
                          class="text-muted-foreground truncate text-xs"
                          :title="element.field"
                          >{{ element.field }}</span
                        >
                      </div>
                      <div class="min-w-4 flex-1"></div>
                      <div class="w-28 shrink-0 px-2">
                        <ElSelect
                          :model-value="element._placement"
                          size="small"
                          class="w-full"
                          @update:model-value="
                            onSplitFilterPlacementChange(element, $event)
                          "
                        >
                          <ElOption
                            :label="
                              $t('form-manager.listDesign.filterPlacementSidebar')
                            "
                            value="sidebar"
                          />
                          <ElOption
                            v-if="listSettings.split.showRightSearch"
                            :label="
                              $t('form-manager.listDesign.filterPlacementTop')
                            "
                            value="top"
                          />
                        </ElSelect>
                      </div>
                      <div class="w-28 shrink-0 px-2">
                        <!-- 顶部查询：与 Table 模式查询类型完全一致 -->
                        <ElSelect
                          v-if="element._placement === 'top'"
                          v-model="element.type"
                          size="small"
                          class="w-full"
                          :disabled="
                            isSelectorComponent(element.originalComponent)
                          "
                        >
                          <ElOption
                            v-if="!isDateComponent(element.originalComponent)"
                            :label="$t('form-manager.listDesign.matchLike')"
                            value="like"
                          />
                          <ElOption
                            :label="$t('form-manager.listDesign.matchEq')"
                            value="eq"
                          />
                          <ElOption
                            :label="$t('form-manager.listDesign.matchRange')"
                            value="range"
                          />
                          <ElOption
                            v-if="
                              isSelectorComponent(element.originalComponent)
                            "
                            :label="$t('form-manager.listDesign.matchIn')"
                            value="in"
                          />
                          <ElOption
                            v-if="
                              !isDateComponent(element.originalComponent) &&
                              !isSelectorComponent(element.originalComponent)
                            "
                            :label="
                              $t('form-manager.listDesign.matchSpaceLikeAnd')
                            "
                            value="space_like_and"
                          />
                          <ElOption
                            v-if="
                              !isDateComponent(element.originalComponent) &&
                              !isSelectorComponent(element.originalComponent)
                            "
                            :label="
                              $t('form-manager.listDesign.matchSpaceLikeOr')
                            "
                            value="space_like_or"
                          />
                          <ElOption
                            v-if="
                              !isDateComponent(element.originalComponent) &&
                              !isSelectorComponent(element.originalComponent)
                            "
                            :label="
                              $t('form-manager.listDesign.matchSpaceEqAnd')
                            "
                            value="space_eq_and"
                          />
                          <ElOption
                            v-if="
                              !isDateComponent(element.originalComponent) &&
                              !isSelectorComponent(element.originalComponent)
                            "
                            :label="$t('form-manager.listDesign.matchSpaceEqOr')"
                            value="space_eq_or"
                          />
                        </ElSelect>
                        <!-- 侧栏筛选：保留精简查询类型 -->
                        <ElSelect
                          v-else
                          v-model="element.type"
                          size="small"
                          class="w-full"
                          :disabled="
                            isSelectorComponent(element.originalComponent)
                          "
                        >
                          <ElOption
                            v-if="!isDateComponent(element.originalComponent)"
                            :label="$t('form-manager.listDesign.matchLike')"
                            value="like"
                          />
                          <ElOption
                            :label="$t('form-manager.listDesign.matchEq')"
                            value="eq"
                          />
                          <ElOption
                            :label="$t('form-manager.listDesign.matchRange')"
                            value="range"
                          />
                          <ElOption
                            v-if="isSelectorComponent(element.originalComponent)"
                            :label="$t('form-manager.listDesign.matchIn')"
                            value="in"
                          />
                        </ElSelect>
                      </div>
                      <div class="w-24 shrink-0 px-2">
                        <span
                          class="text-muted-foreground truncate text-xs"
                          :title="
                            element.originalComponent || element.component
                          "
                          >{{
                            getComponentLabel(element.originalComponent)
                          }}</span
                        >
                      </div>
                      <div class="w-24 shrink-0 px-2">
                        <ElSelect
                          v-if="element._placement === 'sidebar'"
                          :model-value="
                            element.sidebarDisplayStyle ||
                            inferDefaultSidebarDisplayStyle(element)
                          "
                          size="small"
                          class="w-full"
                          @update:model-value="
                            onSidebarDisplayStyleChange(element, $event)
                          "
                        >
                          <ElOption
                            :label="
                              $t('form-manager.listDesign.sidebarDisplayForm')
                            "
                            value="form"
                          />
                          <ElOption
                            :label="
                              $t('form-manager.listDesign.sidebarDisplayFacet')
                            "
                            value="facet"
                          />
                          <ElOption
                            :label="
                              $t('form-manager.listDesign.sidebarDisplayTree')
                            "
                            value="tree"
                            :disabled="!canUseSidebarTreeStyle(element)"
                          />
                        </ElSelect>
                        <span v-else class="text-muted-foreground text-xs">-</span>
                      </div>
                      <div
                        class="flex w-14 shrink-0 items-center justify-center px-1"
                      >
                        <ElSwitch
                          v-if="
                            element._placement === 'sidebar' &&
                            isSidebarOptionsTreeStyle(
                              element.sidebarDisplayStyle ||
                                inferDefaultSidebarDisplayStyle(element),
                            )
                          "
                          v-model="element.facetShowSearch"
                          size="small"
                        />
                        <span v-else class="text-muted-foreground text-xs">-</span>
                      </div>
                      <div
                        class="flex w-28 shrink-0 items-center justify-center px-2"
                      >
                        <ElSwitch
                          v-if="
                            element._placement === 'sidebar' &&
                            isSidebarOptionsTreeStyle(
                              element.sidebarDisplayStyle ||
                                inferDefaultSidebarDisplayStyle(element),
                            )
                          "
                          v-model="element.facetShowCheckbox"
                          size="small"
                        />
                        <span v-else class="text-muted-foreground text-xs">-</span>
                      </div>
                      <div class="w-28 shrink-0 px-2">
                        <ElSelect
                          v-if="
                            element._placement === 'sidebar' &&
                            isSidebarOptionsTreeStyle(
                              element.sidebarDisplayStyle ||
                                inferDefaultSidebarDisplayStyle(element),
                            )
                          "
                          :model-value="
                            element.facetHeightMode === 'fill' ? 'fill' : 'fixed'
                          "
                          size="small"
                          class="w-full"
                          @update:model-value="element.facetHeightMode = $event"
                        >
                          <ElOption
                            :label="
                              $t(
                                'form-manager.listDesign.sidebarFacetHeightFixed',
                              )
                            "
                            value="fixed"
                          />
                          <ElOption
                            :label="
                              $t(
                                'form-manager.listDesign.sidebarFacetHeightFill',
                              )
                            "
                            value="fill"
                          />
                        </ElSelect>
                        <span v-else class="text-muted-foreground text-xs">-</span>
                      </div>
                      <div class="w-28 shrink-0 px-2">
                        <ElSelect
                          v-if="
                            element._placement === 'top' &&
                            listSettings.split.showRightSearch
                          "
                          v-model="element.width"
                          size="small"
                          class="w-full"
                        >
                          <ElOption
                            :label="$t('form-manager.listDesign.width18')"
                            :value="3"
                          />
                          <ElOption
                            :label="$t('form-manager.listDesign.width16')"
                            :value="4"
                          />
                          <ElOption
                            :label="$t('form-manager.listDesign.width14')"
                            :value="6"
                          />
                          <ElOption
                            :label="$t('form-manager.listDesign.width13')"
                            :value="8"
                          />
                          <ElOption
                            :label="$t('form-manager.listDesign.width12')"
                            :value="12"
                          />
                          <ElOption
                            :label="$t('form-manager.listDesign.widthFull')"
                            :value="24"
                          />
                        </ElSelect>
                        <ElInputNumber
                          v-else-if="
                            element._placement === 'sidebar' &&
                            isSidebarOptionsTreeStyle(
                              element.sidebarDisplayStyle ||
                                inferDefaultSidebarDisplayStyle(element),
                            ) &&
                            element.facetHeightMode !== 'fill'
                          "
                          v-model="element.facetMaxHeight"
                          size="small"
                          class="!w-[76px]"
                          :min="80"
                          :max="800"
                          :step="10"
                          controls-position="right"
                        />
                        <span v-else class="text-muted-foreground text-xs">-</span>
                      </div>
                      <div
                        class="flex w-14 shrink-0 items-center justify-center px-1"
                      >
                        <ElSwitch
                          v-if="element._placement === 'top'"
                          v-model="element.hidden"
                          size="small"
                        />
                        <span v-else class="text-muted-foreground text-xs">-</span>
                      </div>
                      <div
                        class="flex w-14 shrink-0 items-center justify-center px-1"
                      >
                        <ElSwitch
                          v-if="element._placement === 'top'"
                          v-model="element.showTime"
                          size="small"
                          :disabled="
                            !isDateComponent(element.originalComponent) ||
                            !element.dbType?.toLowerCase().includes('timestamp')
                          "
                        />
                        <span v-else class="text-muted-foreground text-xs">-</span>
                      </div>
                      <div
                        class="flex w-14 shrink-0 items-center justify-center px-1"
                      >
                        <ElSwitch
                          v-model="element.multiple"
                          size="small"
                          :disabled="element.component !== 'select'"
                        />
                      </div>
                      <div
                        class="flex w-20 shrink-0 items-center justify-center px-1"
                      >
                        <ElSwitch
                          v-model="element.caseSensitive"
                          size="small"
                        />
                      </div>
                      <div class="flex w-10 shrink-0 items-center justify-center">
                        <ElButton
                          link
                          type="danger"
                          :icon="Trash2"
                          @click="removeUnifiedSplitFilterField(element)"
                        />
                      </div>
                    </div>
                  </template>
                </draggable>
              </div>
              <div
                v-else
                class="text-muted-foreground flex min-h-[270px] flex-col items-center justify-center py-8"
              >
                <div class="bg-muted mb-2 rounded-full p-4">
                  <Search class="h-8 w-8 opacity-50" />
                </div>
                <span class="text-sm">{{
                  $t('form-manager.listDesign.noQueryFields')
                }}</span>
                <span class="text-xs opacity-70">{{
                  $t('form-manager.listDesign.splitFilterSelectionTip')
                }}</span>
              </div>
            </div>
          </div>

          <!-- 列表字段配置（Table 或 Split+Table 右侧） -->
          <div
            v-if="isTableListMode"
            class="bg-card min-h-[350px] rounded-lg shadow-sm"
          >
            <div class="border-border border-b px-4 py-3">
              <h3 class="font-medium">
                {{ $t('form-manager.listDesign.listConfigTitle') }}
              </h3>
            </div>
            <div class="p-4">
              <div v-if="listLeafConfigs.length > 0" class="flex flex-col gap-3">
                <ZqTabs
                  v-model="listFieldConfigTab"
                  :items="listFieldTabItems"
                  width="fit-content"
                  :item-width="120"
                />

                <div v-show="listFieldConfigTab === 'list'">
                  <draggable
                    v-model="listLeafConfigs"
                    item-key="field"
                    handle=".drag-handle"
                    group="list-leaf-configs"
                    :animation="200"
                    class="flex flex-col gap-3"
                    @end="syncHeaderTreeWithLeafConfigs"
                  >
                    <template #item="{ element }">
                      <div
                        class="border-border bg-background hover:border-primary rounded-lg border transition-colors"
                      >
                      <!-- 第一行：基础信息 -->
                      <div
                        class="border-border flex items-center gap-2 border-b p-3"
                      >
                        <!-- 拖拽手柄 -->
                        <div
                          class="drag-handle text-muted-foreground hover:text-foreground flex cursor-move items-center justify-center"
                        >
                          <GripVertical class="h-4 w-4" />
                        </div>

                        <!-- 列名 -->
                        <div class="w-32">
                          <ElInput
                            v-model="element.label"
                            size="small"
                            :placeholder="
                              $t('form-manager.listDesign.columnName')
                            "
                            clearable
                          />
                        </div>

                        <!-- 字段 -->
                        <div
                          class="text-muted-foreground w-28 truncate text-xs"
                          :title="element.field"
                        >
                          {{ element.field }}
                        </div>

                        <div class="flex-1"></div>

                        <!-- 宽度 -->
                        <div class="flex items-center gap-1">
                          <span class="text-muted-foreground text-xs">{{
                            $t('form-manager.listDesign.width')
                          }}</span>
                          <ElInput
                            v-model="element.width"
                            size="small"
                            class="!w-16"
                            placeholder="auto"
                            clearable
                          />
                        </div>

                        <!-- 最小宽度 -->
                        <div class="flex items-center gap-1">
                          <span class="text-muted-foreground text-xs">{{
                            $t('form-manager.listDesign.min')
                          }}</span>
                          <ElInput
                            v-model="element.minWidth"
                            size="small"
                            class="!w-16"
                            placeholder="--"
                            clearable
                          />
                        </div>

                        <!-- 对齐 -->
                        <ElRadioGroup v-model="element.align" size="small">
                          <ElRadio label="left">
                            {{ $t('form-manager.listDesign.left') }}
                          </ElRadio>
                          <ElRadio label="center">
                            {{ $t('form-manager.listDesign.center') }}
                          </ElRadio>
                          <ElRadio label="right">
                            {{ $t('form-manager.listDesign.right') }}
                          </ElRadio>
                        </ElRadioGroup>

                        <!-- 冻结 -->
                        <ElSelect
                          v-model="element.fixed"
                          size="small"
                          class="!w-20"
                          clearable
                        >
                          <ElOption
                            :label="$t('form-manager.listDesign.noFixed')"
                            :value="false"
                          />
                          <ElOption
                            :label="$t('form-manager.listDesign.fixedLeft')"
                            value="left"
                          />
                          <ElOption
                            :label="$t('form-manager.listDesign.fixedRight')"
                            value="right"
                          />
                        </ElSelect>

                        <!-- 删除 -->
                        <ElButton
                          link
                          type="danger"
                          :icon="Trash2"
                          @click="removeListColumnByField(element.field)"
                        />
                      </div>

                      <!-- 第二行：更多配置 -->
                      <div
                        class="flex flex-wrap items-center gap-x-4 gap-y-2 p-3"
                      >
                        <!-- 开关选项 -->
                        <div class="flex items-center gap-1">
                          <ElSwitch v-model="element.resizable" size="small" />
                          <span class="text-xs">{{
                            $t('form-manager.listDesign.resizable')
                          }}</span>
                        </div>
                        <template
                          v-if="
                            !isFileImageComponent(element.originalComponent)
                          "
                        >
                          <div class="flex items-center gap-1">
                            <ElSwitch
                              v-model="element.showOverflowTooltip"
                              size="small"
                            />
                            <span class="text-xs">{{
                              $t('form-manager.listDesign.overflowTooltip')
                            }}</span>
                          </div>
                          <div class="flex items-center gap-1">
                            <ElSwitch v-model="element.ellipsis" size="small" />
                            <span class="text-xs">{{
                              $t('form-manager.listDesign.ellipsis')
                            }}</span>
                          </div>
                          <div class="flex items-center gap-1">
                            <ElSwitch v-model="element.copyable" size="small" />
                            <span class="text-xs">{{
                              $t('form-manager.listDesign.copyable')
                            }}</span>
                          </div>
                        </template>
                        <div
                          v-if="isOptionComponent(element.originalComponent)"
                          class="flex items-center gap-1"
                        >
                          <ElSwitch v-model="element.showAsTag" size="small" />
                          <span class="text-xs">{{
                            $t('form-manager.listDesign.showAsTag')
                          }}</span>
                        </div>

                        <template v-if="element.showAsTag">
                          <div class="flex items-center gap-1">
                            <span class="text-muted-foreground text-xs">{{
                              $t('form-manager.listDesign.tagEffect')
                            }}</span>
                            <ElSelect
                              v-model="element.tagEffect"
                              size="small"
                              class="!w-20"
                            >
                              <ElOption
                                :label="$t('form-manager.listDesign.tagEffectLight')"
                                value="light"
                              />
                              <ElOption
                                :label="$t('form-manager.listDesign.tagEffectDark')"
                                value="dark"
                              />
                              <ElOption
                                :label="$t('form-manager.listDesign.tagEffectPlain')"
                                value="plain"
                              />
                            </ElSelect>
                          </div>
                          <div class="flex items-center gap-1">
                            <ElSwitch v-model="element.tagRound" size="small" />
                            <span class="text-xs">{{
                              $t('form-manager.listDesign.tagRound')
                            }}</span>
                          </div>
                        </template>

                        <!-- Tag 类型配置（静态 / 字典 / 开关） -->
                        <template
                          v-if="
                            element.showAsTag &&
                            supportsPerOptionTagConfig(element) &&
                            element.options?.length
                          "
                        >
                          <div class="bg-border mx-2 h-4 w-px"></div>
                          <div class="flex flex-wrap items-center gap-2">
                            <span class="text-muted-foreground text-xs">{{
                              $t('form-manager.listDesign.tagType')
                            }}</span>
                            <div
                              v-for="(opt, optIdx) in element.options"
                              :key="optIdx"
                              class="flex items-center gap-1"
                            >
                              <ElTag
                                :type="element.options[optIdx].tagType || undefined"
                                :effect="element.tagEffect || 'light'"
                                :round="!!element.tagRound"
                                size="small"
                                class="cursor-default"
                              >
                                {{ opt.label }}
                              </ElTag>
                              <ElSelect
                                v-model="element.options[optIdx].tagType"
                                size="small"
                                class="!w-20"
                                :placeholder="
                                  $t('form-manager.listDesign.tagDefault')
                                "
                                clearable
                              >
                                <ElOption
                                  :label="
                                    $t('form-manager.listDesign.tagDefault')
                                  "
                                  value=""
                                />
                                <ElOption
                                  :label="
                                    $t('form-manager.listDesign.tagSuccess')
                                  "
                                  value="success"
                                />
                                <ElOption
                                  :label="
                                    $t('form-manager.listDesign.tagWarning')
                                  "
                                  value="warning"
                                />
                                <ElOption
                                  :label="$t('form-manager.listDesign.tagInfo')"
                                  value="info"
                                />
                                <ElOption
                                  :label="
                                    $t('form-manager.listDesign.tagDanger')
                                  "
                                  value="danger"
                                />
                              </ElSelect>
                            </div>
                          </div>
                        </template>

                        <div class="bg-border mx-2 h-4 w-px"></div>

                        <!-- 关联字段显示名称开关 -->
                        <div
                          v-if="element.isRelation"
                          class="flex items-center gap-1"
                        >
                          <ElSwitch
                            v-model="element.showDisplayName"
                            size="small"
                          />
                          <span class="text-xs">{{
                            $t('form-manager.listDesign.showDisplayName')
                          }}</span>
                        </div>

                        <!-- 表单数据选择器显示关联字段 -->
                        <div
                          v-if="element.isFormDataSelector"
                          class="flex items-center gap-2"
                        >
                          <div class="flex items-center gap-1">
                            <ElSwitch
                              v-model="element.showDisplayName"
                              size="small"
                              @change="
                                (val: boolean) => {
                                  if (val && element.formCode)
                                    loadFormDataDisplayFieldOptions(element);
                                }
                              "
                            />
                            <span class="text-xs">{{
                              $t('form-manager.listDesign.showRelationField')
                            }}</span>
                          </div>
                          <ElSelect
                            v-if="element.showDisplayName"
                            v-model="element.displayFieldName"
                            size="small"
                            class="!w-32"
                            :placeholder="
                              $t(
                                'form-manager.listDesign.selectDisplayFieldPlaceholder',
                              )
                            "
                            :loading="element.displayFieldOptionsLoading"
                            @focus="loadFormDataDisplayFieldOptions(element)"
                          >
                            <ElOption
                              v-for="opt in element.displayFieldOptions"
                              :key="opt.value"
                              :label="opt.label"
                              :value="opt.value"
                            />
                          </ElSelect>
                        </div>

                        <!-- 用户选择器显示头像开关 -->
                        <div
                          v-if="element.isUserSelector"
                          class="flex items-center gap-1"
                        >
                          <ElSwitch
                            v-model="element.showAsAvatar"
                            size="small"
                          />
                          <span class="text-xs">{{
                            $t('form-manager.listDesign.showAvatar')
                          }}</span>
                        </div>

                        <!-- 虚拟字段显示关联值开关 -->
                        <div
                          v-if="element.isVirtualField"
                          class="flex items-center gap-1"
                        >
                          <ElSwitch
                            v-model="element.showVirtualValue"
                            size="small"
                          />
                          <span class="text-xs">{{
                            $t('form-manager.listDesign.showVirtualValue')
                          }}</span>
                        </div>

                        <!-- 图片/签名：自动缩略图，无需文本类配置 -->
                        <span
                          v-if="
                            isFileImageComponent(element.originalComponent)
                          "
                          class="text-muted-foreground text-xs"
                        >
                          {{ $t('form-manager.listDesign.fileImageDisplayHint') }}
                        </span>
                        <template
                          v-else
                        >
                          <div class="bg-border mx-2 h-4 w-px"></div>

                          <!-- 格式化 -->
                          <div class="flex items-center gap-1">
                            <span class="text-muted-foreground text-xs">{{
                              $t('form-manager.listDesign.formatter')
                            }}</span>
                            <ElSelect
                              v-model="element.formatter"
                              size="small"
                              class="!w-24"
                              clearable
                            >
                              <ElOption
                                :label="$t('form-manager.listDesign.none')"
                                value="none"
                              />
                              <ElOption
                                :label="$t('form-manager.listDesign.formatDate')"
                                value="date"
                              />
                              <ElOption
                                :label="
                                  $t('form-manager.listDesign.formatDateTime')
                                "
                                value="datetime"
                              />
                              <ElOption
                                :label="$t('form-manager.listDesign.formatMoney')"
                                value="money"
                              />
                              <ElOption
                                :label="
                                  $t('form-manager.listDesign.formatPercent')
                                "
                                value="percent"
                              />
                              <ElOption
                                :label="
                                  $t('form-manager.listDesign.formatNumber')
                                "
                                value="number"
                              />
                            </ElSelect>
                          </div>

                          <!-- 格式模式（日期时显示） -->
                          <div
                            v-if="
                              element.formatter === 'date' ||
                              element.formatter === 'datetime'
                            "
                            class="flex items-center gap-1"
                          >
                            <span class="text-muted-foreground text-xs">{{
                              $t('form-manager.listDesign.formatPattern')
                            }}</span>
                            <ElInput
                              v-model="element.formatPattern"
                              size="small"
                              class="!w-28"
                              placeholder="YYYY-MM-DD"
                              clearable
                            />
                          </div>

                          <!-- 前缀 -->
                          <div class="flex items-center gap-1">
                            <span class="text-muted-foreground text-xs">{{
                              $t('form-manager.listDesign.prefix')
                            }}</span>
                            <ElSelect
                              v-model="element.prefix"
                              size="small"
                              class="!w-16"
                              :placeholder="$t('form-manager.listDesign.custom')"
                              clearable
                              filterable
                              allow-create
                              default-first-option
                            >
                              <ElOption label="￥" value="￥" />
                              <ElOption label="$" value="$" />
                              <ElOption label="€" value="€" />
                            </ElSelect>
                          </div>

                          <!-- 后缀 -->
                          <div class="flex items-center gap-1">
                            <span class="text-muted-foreground text-xs">{{
                              $t('form-manager.listDesign.suffix')
                            }}</span>
                            <ElSelect
                              v-model="element.suffix"
                              size="small"
                              class="!w-16"
                              :placeholder="$t('form-manager.listDesign.custom')"
                              clearable
                              filterable
                              allow-create
                              default-first-option
                            >
                              <ElOption label="%" value="%" />
                              <ElOption
                                :label="$t('form-manager.listDesign.unitYuan')"
                                value="元"
                              />
                              <ElOption
                                :label="$t('form-manager.listDesign.unitGe')"
                                value="个"
                              />
                              <ElOption
                                :label="$t('form-manager.listDesign.unitCi')"
                                value="次"
                              />
                              <ElOption
                                :label="$t('form-manager.listDesign.unitDay')"
                                value="天"
                              />
                              <ElOption
                                :label="$t('form-manager.listDesign.unitHour')"
                                value="小时"
                              />
                            </ElSelect>
                          </div>
                        </template>

                        <!-- 分隔线 -->
                        <div
                          v-if="
                            !isNoSortFilterComponent(element.originalComponent)
                          "
                          class="bg-border mx-2 h-4 w-px"
                        ></div>

                        <!-- 排序配置（文件、图片等组件不显示） -->
                        <template
                          v-if="
                            !isNoSortFilterComponent(element.originalComponent)
                          "
                        >
                          <div class="flex items-center gap-1">
                            <ElSwitch v-model="element.sortable" size="small" />
                            <span class="text-xs">{{
                              $t('form-manager.listDesign.sortable')
                            }}</span>
                          </div>
                          <template v-if="element.sortable">
                            <ElSelect
                              v-model="element.sortType"
                              size="small"
                              class="!w-20"
                            >
                              <ElOption
                                :label="
                                  $t('form-manager.listDesign.sortFrontend')
                                "
                                value="frontend"
                              />
                              <ElOption
                                :label="
                                  $t('form-manager.listDesign.sortBackend')
                                "
                                value="backend"
                              />
                            </ElSelect>
                          </template>

                          <!-- 过滤配置 -->
                          <div class="flex items-center gap-1">
                            <ElSwitch
                              v-model="element.filterable"
                              size="small"
                            />
                            <span class="text-xs">{{
                              $t('form-manager.listDesign.filterable')
                            }}</span>
                          </div>
                          <!-- 弹窗过滤类型提示 -->
                          <span
                            v-if="
                              element.filterable &&
                              isDialogFilterComponent(element.originalComponent)
                            "
                            class="text-muted-foreground text-xs"
                          >
                            ({{ $t('form-manager.listDesign.dialogFilter') }})
                          </span>
                          <!-- 日期过滤配置：查询类型和显示时间 -->
                          <template
                            v-if="
                              element.filterable &&
                              isDateComponent(element.originalComponent)
                            "
                          >
                            <ElSelect
                              v-model="element.filterQueryType"
                              size="small"
                              class="!w-20"
                            >
                              <ElOption
                                :label="$t('form-manager.listDesign.matchEq')"
                                value="eq"
                              />
                              <ElOption
                                :label="
                                  $t('form-manager.listDesign.matchRange')
                                "
                                value="range"
                              />
                            </ElSelect>
                            <div class="flex items-center gap-1">
                              <ElSwitch
                                v-model="element.filterShowTime"
                                size="small"
                                :disabled="
                                  !element.dbType
                                    ?.toLowerCase()
                                    .includes('timestamp')
                                "
                              />
                              <span class="text-xs">{{
                                $t('form-manager.listDesign.showTime')
                              }}</span>
                            </div>
                          </template>
                        </template>

                        <!-- 单元格数据源 Popover -->
                        <div class="w-full basis-full pt-1">
                          <ListColumnCellPopoverConfig
                            v-model="element.cellPopover"
                            :available-fields="availableFields"
                          />
                        </div>

                        <!-- 表尾统计配置（仅数值类型字段显示） -->
                        <template
                          v-if="
                            listSettings.table.showSummary && element.isNumeric
                          "
                        >
                          <div class="bg-border mx-2 h-4 w-px"></div>
                          <div class="flex items-center gap-1">
                            <ElSwitch
                              v-model="element.summaryEnabled"
                              size="small"
                            />
                            <span class="text-xs">{{
                              $t('form-manager.listDesign.enableSummary')
                            }}</span>
                          </div>
                        </template>
                      </div>
                    </div>
                  </template>
                  </draggable>
                </div>

                <div v-show="listFieldConfigTab === 'header'">
                  <ListHeaderDesignPanel
                    v-model="headerColumnTree"
                    :leaf-configs="listLeafConfigs"
                  />
                </div>
              </div>

              <div
                v-else
                class="text-muted-foreground flex min-h-[270px] flex-col items-center justify-center py-8"
              >
                <div class="bg-muted mb-2 rounded-full p-4">
                  <TableProperties class="h-8 w-8 opacity-50" />
                </div>
                <span class="text-sm">{{
                  $t('form-manager.listDesign.noListFields')
                }}</span>
                <span class="text-xs opacity-70">{{
                  $t('form-manager.listDesign.selectListTip')
                }}</span>
              </div>
            </div>
          </div>

          <!-- 卡片字段配置（Card 或 Split+Card 右侧） -->
          <div
            v-if="isCardListMode"
            class="bg-card min-h-[350px] rounded-lg shadow-sm"
          >
            <div class="border-border border-b px-4 py-3">
              <h3 class="font-medium">
                {{ $t('form-manager.listDesign.cardFieldsConfig') }}
              </h3>
            </div>
            <div class="p-4">
              <SharedCardBlocksDesigner
                v-model:card-blocks="listSettings.cardBlocks"
                v-model:title-field="listSettings.cardTitleField"
                :available-fields="cardAvailableFields"
                preview-class="w-full xl:w-[420px]"
                @select-field="onCardSelectField"
                @assign-field="onCardAssignField"
              >
                <template #side>
                  <div v-if="selectedCardField" class="mb-4">
                    <div
                      class="text-muted-foreground mb-2 flex items-center justify-between text-xs"
                    >
                      <span>{{ $t('form-manager.listDesign.fieldProperties') }}</span>
                      <span class="text-primary"
                        >{{ selectedCardField.label }} ({{
                          selectedCardField.field
                        }})</span
                      >
                    </div>
                    <div class="border-border bg-background rounded-lg border p-3">
                      <div class="flex flex-wrap items-center gap-x-4 gap-y-2">
                        <div
                          v-if="selectedCardField.isRelation"
                          class="flex items-center gap-1"
                        >
                          <ElSwitch
                            v-model="selectedCardField.showDisplayName"
                            size="small"
                          />
                          <span class="text-xs">{{
                            $t('form-manager.listDesign.showDisplayName')
                          }}</span>
                        </div>
                        <div
                          v-if="selectedCardField.isUserSelector"
                          class="flex items-center gap-1"
                        >
                          <ElSwitch
                            v-model="selectedCardField.showAsAvatar"
                            size="small"
                          />
                          <span class="text-xs">{{
                            $t('form-manager.listDesign.showAvatar')
                          }}</span>
                        </div>
                        <div
                          v-if="isOptionComponent(selectedCardField.component)"
                          class="flex items-center gap-1"
                        >
                          <ElSwitch
                            v-model="selectedCardField.showAsTag"
                            size="small"
                          />
                          <span class="text-xs">{{
                            $t('form-manager.listDesign.showAsTag')
                          }}</span>
                        </div>
                        <template v-if="selectedCardField.showAsTag">
                          <div class="flex items-center gap-1">
                            <span class="text-muted-foreground text-xs">{{
                              $t('form-manager.listDesign.tagEffect')
                            }}</span>
                            <ElSelect
                              v-model="selectedCardField.tagEffect"
                              size="small"
                              class="!w-20"
                            >
                              <ElOption
                                :label="$t('form-manager.listDesign.tagEffectLight')"
                                value="light"
                              />
                              <ElOption
                                :label="$t('form-manager.listDesign.tagEffectDark')"
                                value="dark"
                              />
                              <ElOption
                                :label="$t('form-manager.listDesign.tagEffectPlain')"
                                value="plain"
                              />
                            </ElSelect>
                          </div>
                          <div class="flex items-center gap-1">
                            <ElSwitch
                              v-model="selectedCardField.tagRound"
                              size="small"
                            />
                            <span class="text-xs">{{
                              $t('form-manager.listDesign.tagRound')
                            }}</span>
                          </div>
                        </template>
                        <div class="bg-border mx-1 h-4 w-px" />
                        <div class="flex items-center gap-1">
                          <span class="text-muted-foreground text-xs">{{
                            $t('form-manager.listDesign.formatter')
                          }}</span>
                          <ElSelect
                            v-model="selectedCardField.formatter"
                            size="small"
                            class="!w-24"
                            clearable
                          >
                            <ElOption
                              :label="$t('form-manager.listDesign.none')"
                              value="none"
                            />
                            <ElOption
                              :label="$t('form-manager.listDesign.formatDate')"
                              value="date"
                            />
                            <ElOption
                              :label="$t('form-manager.listDesign.formatDateTime')"
                              value="datetime"
                            />
                            <ElOption
                              :label="$t('form-manager.listDesign.formatMoney')"
                              value="money"
                            />
                            <ElOption
                              :label="$t('form-manager.listDesign.formatNumber')"
                              value="number"
                            />
                            <ElOption
                              :label="$t('form-manager.listDesign.formatPercent')"
                              value="percent"
                            />
                          </ElSelect>
                        </div>
                        <div class="flex items-center gap-1">
                          <span class="text-muted-foreground text-xs">{{
                            $t('form-manager.listDesign.prefix')
                          }}</span>
                          <ElInput
                            v-model="selectedCardField.prefix"
                            size="small"
                            class="!w-20"
                          />
                        </div>
                        <div class="flex items-center gap-1">
                          <span class="text-muted-foreground text-xs">{{
                            $t('form-manager.listDesign.suffix')
                          }}</span>
                          <ElInput
                            v-model="selectedCardField.suffix"
                            size="small"
                            class="!w-20"
                          />
                        </div>
                      </div>
                    </div>
                  </div>
                  <div
                    v-else
                    class="text-muted-foreground mb-4 rounded-lg border border-dashed px-3 py-4 text-center text-xs"
                  >
                    {{ $t('form-manager.listDesign.selectCardFieldTip') }}
                  </div>
                </template>
              </SharedCardBlocksDesigner>
            </div>
          </div>

        </div>
      </ElScrollbar>
    </div>

  </div>
</template>

<style scoped>
:deep(.el-tabs__content) {
  height: calc(100% - 40px);
  overflow: hidden;
}

:deep(.el-tabs__header) {
  margin-bottom: 0;
}

:deep(.el-tabs__nav-scroll) {
  display: flex;
  justify-content: center;
}

:deep(.el-tabs__nav) {
  float: none;
}

/* 卡片区域选中状态 */
.card-drop-area.selected {
  border-color: var(--el-color-primary) !important;
  background-color: var(--el-color-primary-light-9) !important;
}

/* 拖拽悬停高亮状态 */
.card-drop-area.drag-over {
  border-color: var(--el-color-success) !important;
  background-color: var(--el-color-success-light-9) !important;
  box-shadow: 0 0 0 2px var(--el-color-success-light-7) !important;
  transform: scale(1.02);
}

/* 拖拽时的样式 */
.card-drop-area {
  position: relative;
}

.card-drop-area:hover::after {
  content: '';
  position: absolute;
  inset: 0;
  border-radius: inherit;
  pointer-events: none;
}

/* 字段列表拖拽样式 */
[draggable='true'] {
  user-select: none;
}

[draggable='true']:active {
  opacity: 0.5;
  cursor: grabbing !important;
}

.list-button-switch-item {
  margin-bottom: 4px;
}

.list-button-switch-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  min-height: 32px;
  padding: 4px 0;
  font-size: 12px;
  color: var(--el-text-color-regular);
}

.list-button-hook-panel {
  margin: 4px 0 12px 8px;
  padding: 8px 0 4px 12px;
  /* border-left: 2px solid var(--el-border-color-lighter); */
}
</style>
