<script lang="ts" setup>
import type { FormViewDataSourceConfig } from '#/views/online-dev/form-manager/views/types';
import type { FormMeta } from '#/api/online-dev/form-manager';

import { computed, nextTick, onMounted, reactive, ref, watch } from 'vue';
import { getRowPk, resolveFormPkField } from '#/views/online-dev/form-render/utils/form-pk';
import { useRouter } from 'vue-router';

import {
  Download,
  Edit,
  Eye,
  Plus,
  RefreshCw,
  Trash2,
  Upload,
} from '@vben/icons';
import { $t } from '@vben/locales';
import { useUserStore } from '@vben/stores';

import {
  ElButton,
  ElCard,
  ElEmpty,
  ElMessage,
  ElMessageBox,
  ElPagination,
} from 'element-plus';

import {
  batchDeleteFormDataApi,
  deleteFormDataApi,
  getFormPermissionsApi,
  type FormPermissions,
} from '#/api/online-dev/form-data-api';
import { getFormByCodeApi } from '#/api/online-dev/form-manager';
import { useZqTable } from '#/components/zq-table';
import { copyTextToClipboard } from '#/utils/copy-to-clipboard';
import {
  getDataSourceListLeafColumns,
  normalizeDataSourceViewConfig,
} from '#/views/online-dev/form-manager/views/types';
import { normalizeListCardBlocks } from '#/views/online-dev/form-manager/utils/card-blocks';
import type { FormViewCardFieldProps } from '#/views/online-dev/form-manager/utils/card-blocks';
import {
  isUserSelectorComponent,
  listColumnToKanbanFieldProps,
} from '#/views/online-dev/form-manager/utils/list-column-field-props';
import SharedCardBlocksRenderer from './card-blocks/SharedCardBlocksRenderer.vue';
import {
  buildClientTree,
  loadDataSourceViewList,
} from '#/views/online-dev/form-render/utils/data-source-view-loader';
import { getDefaultFilterContext } from '#/views/online-dev/form-render/utils/default-filter-helpers';
import {
  buildDataSourceGridColumns,
  buildDataSourceSearchFormSchema,
  getDataSourceSearchFormOptions,
} from '#/views/online-dev/form-render/utils/data-source-list-grid';

import DataSourceQueryFieldsBar from './DataSourceQueryFieldsBar.vue';
import FormDataDialog from './FormDataDialog.vue';
import FormDataListCardShell from './FormDataListCardShell.vue';
import FormDataListTableShell from './FormDataListTableShell.vue';

defineOptions({ name: 'FormDataDataSourceList' });

const props = withDefaults(
  defineProps<{
    formCode?: string;
    viewId?: string;
    viewConfig?: Record<string, any> | null;
    /** Page auto-content-height 额外扣减（如宿主顶部 Tab） */
    heightOffset?: number;
  }>(),
  {
    heightOffset: 26,
  },
);

const pageHeightOffset = computed(() => props.heightOffset ?? 26);
const cardHeightOffset = computed(() =>
  Math.max(24, (props.heightOffset ?? 26) - 2),
);

const router = useRouter();
const userStore = useUserStore();
const loading = ref(false);
const tableData = ref<Record<string, any>[]>([]);
const selectedRows = ref<Record<string, any>[]>([]);
const filterForm = reactive<Record<string, any>>({});
const columnFilters = reactive<Record<string, any>>({});
const sortState = reactive<{ field: string; order: 'asc' | 'desc' | '' }>({
  field: '',
  order: '',
});

const pagination = reactive({
  page: 1,
  pageSize: 20,
  total: 0,
});

const pkField = computed(() => resolveFormPkField(formMeta.value));
const formMeta = ref<FormMeta | null>(null);
const userPermissions = ref<FormPermissions>({
  add: false,
  edit: false,
  delete: false,
  view: true,
  export: false,
  import: false,
});

const dialogVisible = ref(false);
const dialogMode = ref<'add' | 'edit' | 'view'>('view');
const currentRecordId = ref<string>('');

const config = computed<FormViewDataSourceConfig>(() =>
  normalizeDataSourceViewConfig(props.viewConfig),
);

const isSplit = computed(() => config.value.listType === 'split');
const showRightSearch = computed(
  () => !!config.value.split?.showRightSearch,
);
const useTableGrid = computed(
  () =>
    config.value.listType === 'table' ||
    (isSplit.value && config.value.split.rightListType === 'table'),
);
const useCardView = computed(
  () =>
    config.value.listType === 'card' ||
    (isSplit.value && config.value.split.rightListType === 'card'),
);

/** 与列表视图一致：Table 模式或分栏+右侧顶部搜索时使用 Grid 查询区 */
const shouldShowTableTopSearch = computed(
  () => !isSplit.value || showRightSearch.value,
);

const tableSearchQueryFields = computed(() => {
  const fields = (config.value.queryFields || []).filter(
    (item) => item.field && !item.hidden,
  );
  if (!isSplit.value) return fields;
  if (!showRightSearch.value) return [];
  return fields.filter((f) => f.filterPlacement !== 'sidebar');
});

const topQueryFields = computed(() => tableSearchQueryFields.value);

/** 分栏侧栏：数据源字段默认用表单输入，避免 facet 误调表单 distinct API */
function mapDataSourceSidebarField(field: Record<string, any>) {
  const hasOptions = Array.isArray(field.options) && field.options.length > 0;
  const style = field.sidebarDisplayStyle;
  let sidebarDisplayStyle = style;
  if (!style || style === 'facet') {
    sidebarDisplayStyle = hasOptions ? 'facet' : 'form';
  }
  return {
    ...field,
    component: field.component || 'input',
    originalComponent: field.originalComponent || field.component || 'input',
    sidebarDisplayStyle,
  };
}

const sidebarFields = computed(() => {
  if (!isSplit.value) return [];
  const explicit = (config.value.sidebarFilterFields || []).filter(
    (f) => f.field && !f.hidden,
  );
  if (explicit.length > 0) {
    return explicit.map((f) => mapDataSourceSidebarField(f));
  }

  const marked = (config.value.queryFields || []).filter(
    (f) => f.field && !f.hidden && f.filterPlacement === 'sidebar',
  );
  if (marked.length > 0) {
    return marked.map((f) => mapDataSourceSidebarField(f));
  }

  if (!showRightSearch.value) {
    return (config.value.queryFields || [])
      .filter((f) => f.field && !f.hidden)
      .map((f) => mapDataSourceSidebarField(f));
  }
  return [];
});

const leafColumns = computed(() => getDataSourceListLeafColumns(config.value));
const tableProps = computed(() => config.value.table);
const cardProps = computed(() => config.value.card);
const buttons = computed(() => config.value.buttons);

const normalizedCard = computed(() => normalizeListCardBlocks(config.value));

function resolveDsCardFieldProps(field: string): FormViewCardFieldProps {
  const col = leafColumns.value.find((c: any) => c.field === field);
  if (col) return listColumnToKanbanFieldProps(col);

  const cf = normalizedCard.value.cardFields || {};
  const slots = [
    cf.icon,
    cf.title,
    cf.subtitle,
    cf.description,
    cf.footerLeft,
    cf.footerRight,
    ...(Array.isArray(cf.tags) ? cf.tags : []),
  ];
  const legacy = slots.find((item: any) => item?.field === field);
  if (legacy) return listColumnToKanbanFieldProps(legacy as any);
  return {};
}

function resolveDsCardFieldMeta(field: string) {
  const col = leafColumns.value.find((c: any) => c.field === field);
  const catalog = (config.value.fieldCatalog || []).find(
    (item: any) => item.field === field,
  );
  if (col || catalog) {
    return {
      label: col?.label || catalog?.label || field,
      component: col?.component || col?.originalComponent || 'input',
      options: Array.isArray(col?.options) ? col.options : undefined,
    };
  }
  const cf = normalizedCard.value.cardFields || {};
  const slots = [
    cf.icon,
    cf.title,
    cf.subtitle,
    cf.description,
    cf.footerLeft,
    cf.footerRight,
    ...(Array.isArray(cf.tags) ? cf.tags : []),
  ];
  const legacy = slots.find((item: any) => item?.field === field);
  if (legacy) {
    return {
      label: legacy.label || field,
      component: legacy.component || 'input',
    };
  }
  return { label: field, component: 'input' };
}

const searchFormSchema = computed(() =>
  buildDataSourceSearchFormSchema(tableSearchQueryFields.value),
);

const summaryColumns = computed(() =>
  leafColumns.value
    .filter((col) => col.summaryEnabled)
    .map((col) => ({ field: col.field, enabled: col.summaryEnabled })),
);

const gridColumns = computed(() => {
  const cols = buildDataSourceGridColumns(
    config.value.columns || [],
    (text) => void handleCopy(text),
  );
  const showActions =
    buttons.value.showView ||
    buttons.value.showEdit ||
    buttons.value.showDelete;
  if (showActions) {
    let actionBtnCount = 0;
    if (buttons.value.showView) actionBtnCount++;
    if (buttons.value.showEdit) actionBtnCount++;
    if (buttons.value.showDelete) actionBtnCount++;
    cols.push({
      key: 'actions',
      dataKey: 'actions',
      title: $t('common.operation'),
      width: Math.max(120, actionBtnCount * 70 + 16),
      minWidth: Math.max(120, actionBtnCount * 70 + 16),
      fixed: 'right',
      align: 'center',
      slots: { default: 'cell-actions' },
    });
  }
  return cols;
});

const cardGridStyle = computed(() => ({
  gridTemplateColumns: `repeat(${cardProps.value.columns || 4}, minmax(0, 1fr))`,
  gap: `${cardProps.value.gap ?? 16}px`,
}));

function initFilterForm() {
  const all = [
    ...(config.value.queryFields || []),
    ...(config.value.sidebarFilterFields || []),
  ];
  const next: Record<string, any> = {};
  for (const field of all) {
    if (!field.field) continue;
    next[field.field] =
      filterForm[field.field] !== undefined
        ? filterForm[field.field]
        : field.defaultValue !== undefined
          ? field.defaultValue
          : undefined;
  }
  Object.keys(filterForm).forEach((key) => delete filterForm[key]);
  Object.assign(filterForm, next);
}

async function getTableFilterValues(
  formFromGrid?: Record<string, any>,
): Promise<Record<string, any>> {
  if (!isSplit.value) return formFromGrid || {};
  const sidebar = { ...filterForm };
  if (!showRightSearch.value) return sidebar;
  let topQuery: Record<string, any> = {};
  if (useTableGrid.value) {
    try {
      topQuery =
        gridApi.formApi && typeof gridApi.formApi.getValues === 'function'
          ? await gridApi.formApi.getValues()
          : formFromGrid || {};
    } catch {
      topQuery = formFromGrid || {};
    }
  }
  return { ...sidebar, ...topQuery };
}

async function queryData(params: { form: any; page: any }) {
  if (!config.value.dataSourceCode) {
    return { items: [], total: 0 };
  }

  try {
    const filterValues = isSplit.value
      ? await getTableFilterValues(params.form)
      : params.form || {};

    const result = await loadDataSourceViewList(config.value, {
      page: params.page.currentPage,
      pageSize: params.page.pageSize,
      filterValues,
      columnFilters: { ...columnFilters },
      sortField: sortState.field || undefined,
      sortOrder: sortState.order || undefined,
      filterContext: getDefaultFilterContext(userStore),
    });

    let items = result.items || [];
    if (config.value.tree?.enabled) {
      items = buildClientTree(
        items,
        config.value.tree.parentField || 'parent_id',
        pkField.value,
      );
    }

    return {
      items,
      total: result.total || 0,
    };
  } catch (error: any) {
    console.error(error);
    ElMessage.error(
      error?.message || $t('form-manager.views.dataSourceRuntime.loadFailed'),
    );
    return { items: [], total: 0 };
  }
}

const [Grid, gridApi] = useZqTable({
  gridOptions: {
    columns: [],
    border: true,
    stripe: true,
    size: 'default',
    showSelection: true,
    showIndex: true,
    proxyConfig: {
      enabled: true,
      autoLoad: false,
      ajax: { query: queryData },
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
    submitOnChange: false,
  },
});

function syncTableSearchToolbar() {
  const showTopSearch = shouldShowTableTopSearch.value;
  const schema = searchFormSchema.value;
  gridApi.setState((prev) => ({
    showSearchForm: showTopSearch && schema.length > 0,
    formOptions: showTopSearch && schema.length > 0
      ? getDataSourceSearchFormOptions(schema)
      : undefined,
    gridOptions: {
      ...prev.gridOptions,
      toolbarConfig: {
        ...prev.gridOptions?.toolbarConfig,
        search: showTopSearch && schema.length > 0,
        refresh: true,
        zoom: true,
        custom: true,
      },
    },
  }));
  if (!showTopSearch) {
    gridApi.toggleSearchForm(false);
  }
}

function syncGridState() {
  if (!useTableGrid.value) return;
  const table = tableProps.value;
  gridApi.setState({
    gridOptions: {
      columns: gridColumns.value,
      border: table.border,
      stripe: table.stripe,
      size: table.size,
      showSelection: table.showSelection,
      showIndex: table.showIndex,
      showSummary: table.showSummary,
      summaryType: table.summaryType,
      summaryPrecision: table.summaryPrecision,
      summaryColumns: summaryColumns.value,
      rowKey: pkField.value,
      ...(config.value.tree?.enabled
        ? {
            treeProps: {
              children: 'children',
              hasChildren: 'hasChildren',
            },
            defaultExpandAll: config.value.tree.defaultExpandAll,
            indent: config.value.tree.indent || 16,
          }
        : {}),
      pagerConfig: {
        enabled: config.value.tree?.enabled ? false : table.showPagination,
        pageSize: table.pageSize || 20,
      },
    },
  });
  syncTableSearchToolbar();
}

function reloadListData() {
  if (useCardView.value) {
    void loadData();
    return;
  }
  if (useTableGrid.value) {
    gridApi.reload();
  }
}

async function loadFormMetaAndPermissions() {
  if (!props.formCode) return;
  try {
    formMeta.value = await getFormByCodeApi(props.formCode);
    const perms = await getFormPermissionsApi(props.formCode);
    if (perms) {
      userPermissions.value = {
        add: !!perms.add,
        edit: !!perms.edit,
        delete: !!perms.delete,
        view: perms.view !== false,
        export: !!perms.export,
        import: !!perms.import,
      };
    }
  } catch (error) {
    console.warn(error);
  }
}

async function loadData() {
  if (!config.value.dataSourceCode) {
    tableData.value = [];
    pagination.total = 0;
    return;
  }

  loading.value = true;
  try {
    const pageSize = cardProps.value.pageSize || 12;
    const result = await loadDataSourceViewList(config.value, {
      page: pagination.page,
      pageSize: pagination.pageSize || pageSize,
      filterValues: { ...filterForm },
      columnFilters: { ...columnFilters },
      sortField: sortState.field || undefined,
      sortOrder: sortState.order || undefined,
      filterContext: getDefaultFilterContext(userStore),
    });
    tableData.value = result.items || [];
    pagination.total = result.total || 0;
  } catch (error: any) {
    console.error(error);
    tableData.value = [];
    pagination.total = 0;
    ElMessage.error(
      error?.message || $t('form-manager.views.dataSourceRuntime.loadFailed'),
    );
  } finally {
    loading.value = false;
  }
}

function handleSearch() {
  if (useTableGrid.value) {
    gridApi.reload();
    return;
  }
  pagination.page = 1;
  void loadData();
}

function handleReset() {
  Object.keys(filterForm).forEach((key) => {
    filterForm[key] = undefined;
  });
  if (useTableGrid.value) {
    gridApi.reload();
    return;
  }
  pagination.page = 1;
  void loadData();
}

function handlePageChange(page: number) {
  pagination.page = page;
  void loadData();
}

function handleSizeChange(size: number) {
  pagination.pageSize = size;
  pagination.page = 1;
  void loadData();
}

function handleGridSortChange(data: {
  prop: string;
  order: 'ascending' | 'descending' | null;
}) {
  const col = leafColumns.value.find((item) => item.field === data.prop);
  if (col?.sortType !== 'backend') return;
  sortState.field = data.order ? data.prop : '';
  sortState.order =
    data.order === 'ascending'
      ? 'asc'
      : data.order === 'descending'
        ? 'desc'
        : '';
  gridApi.reload();
}

function handleSelectionChange(rows: Record<string, any>[]) {
  selectedRows.value = rows;
}

function openDialog(mode: 'add' | 'edit' | 'view', row?: Record<string, any>) {
  if (!props.formCode) {
    ElMessage.warning(
      $t('form-manager.views.dataSourceRuntime.needFormCode'),
    );
    return;
  }
  if (mode !== 'add' && getRowPk(row, pkField.value) == null) {
    ElMessage.warning(
      $t('form-manager.views.dataSourceRuntime.needRowId'),
    );
    return;
  }

  const containerType = config.value.containerType || 'drawer';
  if (containerType === 'page') {
    const action = mode === 'add' ? 'add' : mode === 'edit' ? 'edit' : 'view';
    const rowPk = getRowPk(row, pkField.value);
    const path =
      mode === 'add'
        ? `/form-render/${props.formCode}/add`
        : `/form-render/${props.formCode}/${action}/${rowPk}`;
    if (config.value.page?.openInNewTab) {
      window.open(path, '_blank');
    } else {
      void router.push(path);
    }
    return;
  }

  dialogMode.value = mode;
  currentRecordId.value =
    getRowPk(row, pkField.value) != null
      ? String(getRowPk(row, pkField.value))
      : '';
  dialogVisible.value = true;
}

async function handleDelete(row: Record<string, any>) {
  if (!props.formCode || getRowPk(row, pkField.value) == null) return;
  try {
    await ElMessageBox.confirm(
      $t('ui.actionMessage.deleteConfirm', ['']),
      $t('common.confirm'),
      { type: 'warning' },
    );
    await deleteFormDataApi(props.formCode, String(getRowPk(row, pkField.value)));
    ElMessage.success($t('ui.actionMessage.deleteSuccess'));
    reloadListData();
  } catch {
    // cancel
  }
}

async function handleBatchDelete() {
  if (!props.formCode || selectedRows.value.length === 0) return;
  const ids = selectedRows.value
    .map((r) => getRowPk(r, pkField.value))
    .filter((id) => id !== undefined && id !== null && id !== '');
  if (!ids.length) {
    ElMessage.warning(
      $t('form-manager.views.dataSourceRuntime.needRowId'),
    );
    return;
  }
  try {
    await ElMessageBox.confirm(
      $t('ui.actionMessage.deleteConfirm', ['']),
      $t('common.confirm'),
      { type: 'warning' },
    );
    await batchDeleteFormDataApi(props.formCode, ids.map(String));
    ElMessage.success($t('ui.actionMessage.deleteSuccess'));
    reloadListData();
  } catch {
    // cancel
  }
}

async function handleCopy(text: string) {
  const ok = await copyTextToClipboard(String(text ?? ''));
  if (ok) ElMessage.success($t('form-manager.copySuccess'));
}

watch(
  () => props.viewConfig,
  () => {
    const size = useCardView.value
      ? config.value.card.pageSize || 12
      : config.value.table.pageSize || 20;
    pagination.pageSize = size;
    pagination.page = 1;
    initFilterForm();
    syncGridState();
    reloadListData();
  },
  { deep: true },
);

watch(showRightSearch, () => {
  syncTableSearchToolbar();
});

watch(useTableGrid, (enabled) => {
  if (enabled) {
    void nextTick(() => {
      syncGridState();
    });
  }
});

/** 查询 schema 变化后刷新 Grid 顶部查询表单（对齐列表视图） */
watch(
  [searchFormSchema, shouldShowTableTopSearch],
  () => {
    if (!useTableGrid.value) return;
    if (!shouldShowTableTopSearch.value) return;
    if (!searchFormSchema.value.length) return;
    gridApi.setState({
      showSearchForm: true,
      formOptions: getDataSourceSearchFormOptions(searchFormSchema.value),
    });
  },
  { deep: true },
);

onMounted(async () => {
  const size = useCardView.value
    ? config.value.card.pageSize || 12
    : config.value.table.pageSize || 20;
  pagination.pageSize = size;
  initFilterForm();
  await loadFormMetaAndPermissions();
  await nextTick();
  syncGridState();
  reloadListData();
});
</script>

<template>
  <div class="h-full">
    <div
      v-if="!config.dataSourceCode"
      class="flex h-full items-center justify-center"
    >
      <ElEmpty
        :description="$t('form-manager.views.dataSourceRuntime.noDataSource')"
      />
    </div>

    <template v-else>
      <FormDataListTableShell
        v-if="useTableGrid"
        :is-split="isSplit"
        :split="config.split"
        :fields="sidebarFields"
        :filter-model="filterForm"
        :form-code="formCode"
        :height-offset="pageHeightOffset"
        @update:filter-model="Object.assign(filterForm, $event)"
        @search="handleSearch"
        @reset="handleReset"
      >
        <Grid
          @selection-change="handleSelectionChange"
          @sort-change="handleGridSortChange"
        >
          <template #toolbar-actions>
            <ElButton
              v-if="buttons.showAdd && userPermissions.add"
              type="primary"
              :icon="Plus"
              @click="openDialog('add')"
            >
              {{ $t('common.add') }}
            </ElButton>
            <ElButton
              v-if="buttons.showBatchDelete && userPermissions.delete"
              type="danger"
              plain
              :disabled="!selectedRows.length"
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
              v-if="buttons.showExport && userPermissions.export"
              type="success"
              plain
              :icon="Download"
              disabled
            >
              {{ $t('common.export') }}
            </ElButton>
            <ElButton
              v-if="buttons.showImport && userPermissions.import"
              type="warning"
              plain
              :icon="Upload"
              disabled
            >
              {{ $t('common.import') }}
            </ElButton>
          </template>

          <template #cell-actions="{ row }">
            <div class="flex items-center gap-1">
              <ElButton
                v-if="buttons.showView && userPermissions.view"
                link
                type="primary"
                :icon="Eye"
                @click="openDialog('view', row)"
              >
                {{ $t('common.view') }}
              </ElButton>
              <ElButton
                v-if="buttons.showEdit && userPermissions.edit"
                link
                type="primary"
                :icon="Edit"
                @click="openDialog('edit', row)"
              >
                {{ $t('common.edit') }}
              </ElButton>
              <ElButton
                v-if="buttons.showDelete && userPermissions.delete"
                link
                type="danger"
                :icon="Trash2"
                @click="handleDelete(row)"
              >
                {{ $t('common.delete') }}
              </ElButton>
            </div>
          </template>
        </Grid>
      </FormDataListTableShell>

      <FormDataListCardShell
        v-else-if="useCardView"
        :is-split="isSplit"
        :split="config.split"
        :fields="sidebarFields"
        :filter-model="filterForm"
        :form-code="formCode"
        :height-offset="cardHeightOffset"
        @update:filter-model="Object.assign(filterForm, $event)"
        @search="handleSearch"
        @reset="handleReset"
      >
        <template #title>
          <div class="flex w-full flex-col gap-3">
            <DataSourceQueryFieldsBar
              v-if="topQueryFields.length > 0"
              :model-value="filterForm"
              :fields="topQueryFields"
              @update:model-value="Object.assign(filterForm, $event)"
              @search="handleSearch"
              @reset="handleReset"
            />
            <div class="flex flex-wrap items-center justify-between gap-2">
              <div class="flex flex-wrap items-center gap-2">
                <ElButton
                  v-if="buttons.showAdd && userPermissions.add"
                  type="primary"
                  :icon="Plus"
                  @click="openDialog('add')"
                >
                  {{ $t('common.add') }}
                </ElButton>
                <ElButton
                  v-if="buttons.showExport && userPermissions.export"
                  :icon="Download"
                  disabled
                >
                  {{ $t('common.export') }}
                </ElButton>
                <ElButton
                  v-if="buttons.showImport && userPermissions.import"
                  :icon="Upload"
                  disabled
                >
                  {{ $t('common.import') }}
                </ElButton>
              </div>
              <ElButton
                size="small"
                :icon="RefreshCw"
                :loading="loading"
                @click="loadData"
              >
                {{ $t('common.refresh') }}
              </ElButton>
            </div>
          </div>
        </template>

        <div v-loading="loading" class="min-h-0 flex-1 overflow-auto p-1">
          <div v-if="tableData.length" :style="cardGridStyle" class="grid">
            <ElCard
              v-for="(row, idx) in tableData"
              :key="getRowPk(row, pkField) || idx"
              :shadow="cardProps.shadow"
              class="cursor-pointer"
              @click="
                buttons.showView ? openDialog('view', row) : undefined
              "
            >
              <SharedCardBlocksRenderer
                :blocks="normalizedCard.cardBlocks"
                :row="row"
                :title-field="normalizedCard.cardTitleField"
                :resolve-field-props="resolveDsCardFieldProps"
                :resolve-field-meta="resolveDsCardFieldMeta"
                :is-user-selector-field="
                  (field) =>
                    isUserSelectorComponent(
                      resolveDsCardFieldMeta(field).component || '',
                    )
                "
              >
                <template #header-extra>
                  <div
                    v-if="buttons.showEdit || buttons.showDelete"
                    class="flex justify-end gap-1"
                    @click.stop
                  >
                    <ElButton
                      v-if="buttons.showEdit && userPermissions.edit"
                      link
                      type="primary"
                      :icon="Edit"
                      @click="openDialog('edit', row)"
                    />
                    <ElButton
                      v-if="buttons.showDelete && userPermissions.delete"
                      link
                      type="danger"
                      :icon="Trash2"
                      @click="handleDelete(row)"
                    />
                  </div>
                </template>
              </SharedCardBlocksRenderer>
            </ElCard>
          </div>
          <ElEmpty v-else :description="$t('common.noData')" />
        </div>

        <template #footer>
          <div
            v-if="cardProps.showPagination"
            class="flex justify-end py-2"
          >
            <ElPagination
              :current-page="pagination.page"
              :page-size="pagination.pageSize"
              :total="pagination.total"
              :page-sizes="[8, 12, 24, 48]"
              layout="total, sizes, prev, pager, next"
              background
              @current-change="handlePageChange"
              @size-change="handleSizeChange"
            />
          </div>
        </template>
      </FormDataListCardShell>
    </template>

    <FormDataDialog
      v-if="formCode && formMeta"
      v-model="dialogVisible"
      :mode="dialogMode"
      :form-code="formCode"
      :form-config="formMeta.form_config"
      :edit-id="currentRecordId || null"
      :pk-field="pkField"
      :container-type="
        config.containerType === 'dialog' ? 'dialog' : 'drawer'
      "
      :dialog-config="config.dialog"
      :drawer-config="config.drawer"
      :show-confirm-button="config.showConfirmButton"
      :after-save-action="config.afterSaveAction"
      :form-type="formMeta.form_type"
      @saved="reloadListData"
    />
  </div>
</template>
