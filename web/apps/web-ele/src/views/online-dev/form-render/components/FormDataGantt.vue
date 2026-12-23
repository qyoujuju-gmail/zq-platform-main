<script lang="ts" setup>
import type { FormDataListResponse, FormPermissions } from '#/api/online-dev/form-data-api';
import type { FormMeta } from '#/api/online-dev/form-manager';
import type {
  ZqGanttDateChangePayload,
  ZqGanttProgressChangePayload,
  ZqGanttTask,
  ZqGanttViewMode,
} from '#/components/zq-gantt/types';
import type {
  FormViewGanttConfig,
  FormViewGanttSearchField,
  GanttZoomMode,
} from '#/views/online-dev/form-manager/views/types';

import { computed, onBeforeUnmount, ref, watch } from 'vue';
import { getRowPk, resolveFormPkField } from '#/views/online-dev/form-render/utils/form-pk';
import { useRoute, useRouter } from 'vue-router';

import { Page } from '@vben/common-ui';
import { CirclePlus, RefreshCw, RotateCcw, Search } from '@vben/icons';
import { $t, useI18n } from '@vben/locales';
import { useUserStore } from '@vben/stores';

import {
  ElButton,
  ElDatePicker,
  ElEmpty,
  ElInput,
  ElMessage,
  ElOption,
  ElSelect,
  ElTag,
  ElTooltip,
} from 'element-plus';

import {
  getFormDataListApi,
  getFormPermissionsApi,
  updateFormDataApi,
} from '#/api/online-dev/form-data-api';
import { getFormByCodeApi } from '#/api/online-dev/form-manager';
import { DeptSelector } from '#/components/zq-form/dept-selector';
import { FormSelector } from '#/components/zq-form/form-selector';
import { PostSelector } from '#/components/zq-form/post-selector';
import { TableSelector } from '#/components/zq-form/table-selector';
import { UserSelector } from '#/components/zq-form/user-selector';
import ZqFrappeGantt from '#/components/zq-gantt/ZqFrappeGantt.vue';
import ZqGanttViewModeTabs from '#/components/zq-gantt/ZqGanttViewModeTabs.vue';
import { buildFilterQueryParamsFromValues } from '#/views/online-dev/form-manager/utils/list-query-field-design';
import { normalizeDataQuerySettings } from '#/views/online-dev/form-manager/utils/list-data-query-settings';
import {
  createDefaultGanttViewConfig,
  normalizeGanttViewConfig,
} from '#/views/online-dev/form-manager/views/types';
import {
  getGanttLeftPanelColumnLabel,
  resolveGanttLeftPanelFieldProps,
} from '#/views/online-dev/form-manager/utils/gantt-left-panel-field-props';
import { resolveGanttLeftPanelDisplayColumns } from '#/views/online-dev/form-manager/utils/gantt-left-panel-columns';
import { buildGanttStatusColorCss, resolveGanttStatusColor } from '#/views/online-dev/form-manager/utils/gantt-status-options';
import { resolveProgressColor, mergeProgressLevels } from '#/views/online-dev/form-manager/utils/gantt-progress-options';
import { extractFormDesignFields } from '#/views/online-dev/form-manager/utils/extractFormDesignFields';
import {
  enrichFilterFieldFromFormConfig,
  isQuerySelectFilterable,
  normalizeSwitchQueryField,
} from '#/views/online-dev/form-render/utils/list-filter-fields';
import { buildDefaultFormRouteQuery } from '#/views/online-dev/form-render/utils/route-default-form-data';
import {
  buildDefaultFiltersQueryParam,
  getDefaultFilterContext,
} from '#/views/online-dev/form-render/utils/default-filter-helpers';
import {
  formatDateForFormField,
  mapRecordsToGanttTasks,
  clampProgress,
} from '#/views/online-dev/form-render/utils/gantt-record-mapper';

import FormDataDialog from './FormDataDialog.vue';
import GanttLeftPanelFieldCell from './GanttLeftPanelFieldCell.vue';

const props = withDefaults(
  defineProps<{
    formCode: string;
    viewId?: string;
    viewConfig?: Record<string, any> | null;
    /** Page auto-content-height 额外扣减（如宿主顶部 Tab） */
    heightOffset?: number;
  }>(),
  {
    heightOffset: 24,
  },
);

const route = useRoute();
const router = useRouter();
const userStore = useUserStore();
const { locale } = useI18n();

interface RuntimeFieldMeta {
  field: string;
  label: string;
  component?: string;
  options?: any[];
}

const loading = ref(false);
const updating = ref(false);
const pkField = computed(() => resolveFormPkField(formMeta.value));
const formMeta = ref<FormMeta | null>(null);
const listItems = ref<Record<string, any>[]>([]);
const fieldMeta = ref<RuntimeFieldMeta[]>([]);
const formPermissions = ref<FormPermissions>({
  add: false,
  delete: false,
  edit: false,
  export: false,
  import: false,
  view: false,
});
const formDialogVisible = ref(false);
const formDialogMode = ref<'add' | 'edit' | 'view'>('add');
const editingId = ref<string | null>(null);
const addDefaultFormData = ref<Record<string, any>>({});
const searchForm = ref<Record<string, any>>({});
const searchFieldDynamicOptions = ref<Record<string, any[]>>({});
const activeViewMode = ref<GanttZoomMode>('Day');
/** 拖拽改期/进度后短暂忽略点击，避免误开表单 */
const ignoreTaskClickUntil = ref(0);

/** 主流分栏布局：左侧表格宽度 / 与 frappe 行高对齐 */
const GANTT_PADDING = 18;
const GANTT_UPPER_HEADER = 40;
const GANTT_LOWER_HEADER = 28;
const leftPanelWidth = ref(340);
const leftBodyRef = ref<HTMLElement | null>(null);
const ganttRef = ref<InstanceType<typeof ZqFrappeGantt> | null>(null);
const hoveredTaskId = ref<string | null>(null);
let scrollSyncing = false;
let resizing = false;

const ganttConfig = computed<FormViewGanttConfig>(() =>
  normalizeGanttViewConfig({
    ...createDefaultGanttViewConfig(),
    ...(props.viewConfig || {}),
    dataQuery: normalizeDataQuerySettings(props.viewConfig?.dataQuery),
  }),
);

const ganttStatusColorCss = computed(() =>
  buildGanttStatusColorCss(ganttConfig.value.statusOptions),
);

const barHeight = computed(() => Number(ganttConfig.value.barHeight) || 28);
const rowHeight = computed(() => barHeight.value + GANTT_PADDING);
/** frappe 表头区域高度 = upper + lower + 10 */
const headerHeight = computed(
  () => GANTT_UPPER_HEADER + GANTT_LOWER_HEADER + 10,
);

const hasRequiredConfig = computed(
  () =>
    !!ganttConfig.value.titleField &&
    !!ganttConfig.value.startField &&
    !!ganttConfig.value.endField,
);

const fieldMetaByField = computed(() => {
  const map: Record<string, RuntimeFieldMeta> = {};
  for (const item of fieldMeta.value) {
    map[item.field] = item;
  }
  return map;
});

const mapped = computed(() =>
  mapRecordsToGanttTasks(listItems.value, ganttConfig.value, pkField.value),
);

const ganttTasks = computed(() => mapped.value.tasks);
const noDateCount = computed(() => mapped.value.noDateCount);

const emptyDescription = computed(() => {
  if (noDateCount.value > 0) {
    return $t('form-manager.views.ganttRuntime.noDateCount', {
      count: noDateCount.value,
    });
  }
  return $t('form-manager.views.ganttRuntime.noTasks');
});

/** frappe-gantt 使用 ISO 639-1；繁体暂回退 zh */
const ganttLanguage = computed(() => {
  const code = String(locale.value || 'en').toLowerCase();
  if (code.startsWith('zh')) return 'zh';
  if (code.startsWith('en')) return 'en';
  return code.split('-')[0] || 'en';
});

const canEditDates = computed(
  () =>
    formPermissions.value.edit &&
    ganttConfig.value.enableDragMove !== false,
);

const canEditProgress = computed(
  () =>
    formPermissions.value.edit &&
    ganttConfig.value.enableDragProgress !== false &&
    !!ganttConfig.value.progressField,
);

const usesDialogContainer = computed(
  () =>
    ganttConfig.value.containerType === 'dialog' ||
    ganttConfig.value.containerType === 'drawer',
);

const dialogContainerType = computed<'dialog' | 'drawer'>(() =>
  ganttConfig.value.containerType === 'dialog' ? 'dialog' : 'drawer',
);

const searchFields = computed<FormViewGanttSearchField[]>(() =>
  Array.isArray(ganttConfig.value.searchFields)
    ? ganttConfig.value.searchFields
    : [],
);

const runtimeSearchFields = computed(() => {
  const items = formMeta.value?.form_config?.items || [];
  return searchFields.value
    .filter((field) => !field.hidden)
    .map((field) => {
      let normalized = enrichFilterFieldFromFormConfig(
        {
          ...field,
          type: field.type || field.queryType || 'like',
        },
        items,
      );
      normalized = normalizeSwitchQueryField(normalized);
      const dynamicOpts = searchFieldDynamicOptions.value[normalized.field];
      if (dynamicOpts?.length) {
        normalized = { ...normalized, options: dynamicOpts };
      }
      return normalized;
    });
});

const headerSearchFields = computed(() => runtimeSearchFields.value.slice(0, 3));

const showLeftPanel = computed(
  () => ganttConfig.value.showLeftPanel !== false,
);

const leftPanelColumns = computed(() =>
  resolveGanttLeftPanelDisplayColumns(ganttConfig.value),
);

const leftPanelFieldProps = computed(
  () => ganttConfig.value.leftPanelFieldProps || {},
);

function getLeftPanelFieldProps(field: string) {
  const meta = fieldMetaByField.value[field];
  return resolveGanttLeftPanelFieldProps(
    field,
    meta
      ? {
          field: meta.field,
          label: meta.label,
          component: meta.component,
          options: meta.options,
        }
      : undefined,
    leftPanelFieldProps.value[field],
    $t,
  );
}

function getLeftPanelColumnLabel(field: string): string {
  return getGanttLeftPanelColumnLabel(
    field,
    fieldMetaByField.value[field]
      ? {
          field: fieldMetaByField.value[field]!.field,
          label: fieldMetaByField.value[field]!.label,
          component: fieldMetaByField.value[field]!.component,
        }
      : undefined,
    getLeftPanelFieldProps(field),
    $t,
  );
}

function getTaskRecord(taskId: string) {
  return listItems.value.find(
    (item) => String(getRowPk(item, pkField.value)) === String(taskId),
  );
}

function getTaskProgress(task: ZqGanttTask) {
  if (typeof task.progress === 'number') return task.progress;
  const field = ganttConfig.value.progressField;
  if (!field) return null;
  const raw = getTaskRecord(task.id)?.[field];
  if (raw === null || raw === undefined || raw === '') return null;
  return clampProgress(raw);
}

function getTaskProgressDisplayColor(task: ZqGanttTask): string | undefined {
  if (task.color_progress) return task.color_progress;
  const progress = getTaskProgress(task);
  if (
    ganttConfig.value.progressField &&
    ganttConfig.value.progressColorByLevel !== false
  ) {
    const levels = mergeProgressLevels(ganttConfig.value.progressLevels, $t);
    const levelColor = resolveProgressColor(progress, levels);
    if (levelColor) return levelColor;
  }
  const statusField = ganttConfig.value.statusField;
  if (!statusField) return undefined;
  const record = getTaskRecord(task.id);
  if (!record) return undefined;
  return resolveGanttStatusColor(record[statusField], ganttConfig.value.statusOptions);
}

function syncScrollFromLeft() {
  if (scrollSyncing || !leftBodyRef.value) return;
  scrollSyncing = true;
  ganttRef.value?.setScrollTop(leftBodyRef.value.scrollTop);
  requestAnimationFrame(() => {
    scrollSyncing = false;
  });
}

function syncScrollFromGantt() {
  if (scrollSyncing || !leftBodyRef.value) return;
  scrollSyncing = true;
  leftBodyRef.value.scrollTop = ganttRef.value?.getScrollTop() ?? 0;
  requestAnimationFrame(() => {
    scrollSyncing = false;
  });
}

function startResize(event: MouseEvent) {
  event.preventDefault();
  resizing = true;
  const startX = event.clientX;
  const startWidth = leftPanelWidth.value;

  const onMove = (e: MouseEvent) => {
    if (!resizing) return;
    const next = startWidth + (e.clientX - startX);
    leftPanelWidth.value = Math.max(260, Math.min(560, next));
  };
  const onUp = () => {
    resizing = false;
    window.removeEventListener('mousemove', onMove);
    window.removeEventListener('mouseup', onUp);
  };
  window.addEventListener('mousemove', onMove);
  window.addEventListener('mouseup', onUp);
}

onBeforeUnmount(() => {
  resizing = false;
});

function getSearchFieldWrapClass(field: FormViewGanttSearchField): string {
  const component = String(
    field.component || field.originalComponent || 'input',
  ).toLowerCase();
  if (
    component === 'dept-selector' ||
    component === 'dept-select' ||
    component === 'department-selector' ||
    component === 'post-selector' ||
    component === 'post-select' ||
    component === 'position-selector'
  ) {
    return 'w-48';
  }
  if (!field.component || component === 'input') {
    return 'w-40';
  }
  return 'w-56';
}

function collectFieldMeta(form: FormMeta | null): RuntimeFieldMeta[] {
  const items = Array.isArray(form?.form_config?.items)
    ? form.form_config.items
    : [];
  const descriptors = extractFormDesignFields(items, {
    tableConfigs: form?.form_config?.tableConfigs,
    includeSystemFields: true,
  });
  return descriptors.map((item) => ({
    field: item.field,
    label: item.label || item.field,
    component: item.component,
    options: Array.isArray(item.options) ? item.options : undefined,
  }));
}

function buildSearchParams() {
  return buildFilterQueryParamsFromValues(searchForm.value, searchFields.value);
}

function buildListQueryParams() {
  const params: Record<string, any> = {
    page: 1,
    pageSize: Number(ganttConfig.value.pageSize || 500),
    ...buildSearchParams(),
    ...buildDefaultFiltersQueryParam(
      ganttConfig.value.dataQuery,
      getDefaultFilterContext(userStore),
    ),
  };

  const defaultSort = ganttConfig.value.dataQuery.defaultSort;
  if (Array.isArray(defaultSort) && defaultSort.length > 0) {
    const validSorts = defaultSort.filter((item) => item.field);
    if (validSorts.length > 0) {
      params.sortFields = validSorts.map((item) => item.field).join(',');
      params.sortOrders = validSorts.map((item) => item.order).join(',');
    }
  }

  return params;
}

function handleSearch() {
  void loadData();
}

function handleResetSearch() {
  searchForm.value = {};
  void loadData();
}

async function loadData() {
  if (!props.formCode) return;
  loading.value = true;
  try {
    const [form, listRes, permissions] = await Promise.all([
      getFormByCodeApi(props.formCode),
      getFormDataListApi(
        props.formCode,
        buildListQueryParams(),
      ) as Promise<FormDataListResponse>,
      getFormPermissionsApi(props.formCode),
    ]);
    formMeta.value = form;
    fieldMeta.value = collectFieldMeta(form);
    listItems.value = Array.isArray(listRes?.items) ? listRes.items : [];
    formPermissions.value = permissions;
  } finally {
    loading.value = false;
  }
}

function buildFormPath(action: string, id?: string, useLayout = false) {
  const match = route.path.match(/^\/app\/([^/]+)/);
  const devMatch = route.path.match(/^\/app-dev\/([^/]+)/);
  const pathType = useLayout ? 'form-layout' : 'form-render';

  let basePath: string;
  if (match?.[1]) {
    basePath = `/app/${match[1]}/${pathType}/${props.formCode}`;
  } else if (devMatch?.[1]) {
    basePath = `/app-dev/${devMatch[1]}/${pathType}/${props.formCode}`;
  } else {
    basePath = `/${pathType}/${props.formCode}`;
  }
  return id ? `${basePath}/${action}/${id}` : `${basePath}/${action}`;
}

function buildViewReturnPath() {
  if (!props.viewId) return '';
  const match = route.path.match(/^\/app\/([^/]+)/);
  const devMatch = route.path.match(/^\/app-dev\/([^/]+)/);
  if (match?.[1]) {
    return `/app/${match[1]}/form-render/${props.formCode}/v/${props.viewId}`;
  }
  if (devMatch?.[1]) {
    return `/app-dev/${devMatch[1]}/form-render/${props.formCode}/v/${props.viewId}`;
  }
  return `/form-render/${props.formCode}/v/${props.viewId}`;
}

function buildAddNavigationQuery(defaultData: Record<string, any>) {
  const query = buildDefaultFormRouteQuery(defaultData);
  const returnPath = buildViewReturnPath();
  if (returnPath) query.returnPath = returnPath;
  return query;
}

function buildRecordNavigationQuery() {
  const returnPath = buildViewReturnPath();
  return returnPath ? { returnPath } : {};
}

function openAddDialog() {
  const containerType = ganttConfig.value.containerType;
  const query = buildAddNavigationQuery({});

  if (containerType === 'page') {
    const path = buildFormPath('add');
    if (ganttConfig.value.page.openInNewTab) {
      const url = new URL(path, window.location.origin);
      Object.entries(query).forEach(([key, val]) => {
        url.searchParams.set(key, val);
      });
      window.open(url.toString(), '_blank');
    } else {
      void router.push({ path, query });
    }
    return;
  }

  if (containerType === 'layout') {
    void router.push({
      path: buildFormPath('add', undefined, true),
      query,
    });
    return;
  }

  addDefaultFormData.value = {};
  formDialogMode.value = 'add';
  editingId.value = null;
  formDialogVisible.value = true;
}

function openRecordDialog(row: Record<string, any>, mode: 'edit' | 'view') {
  if (getRowPk(row, pkField.value) == null) return;
  const containerType = ganttConfig.value.containerType;
  const query = buildRecordNavigationQuery();
  const recordId = String(getRowPk(row, pkField.value));

  if (containerType === 'page') {
    const path = buildFormPath(mode, recordId);
    if (ganttConfig.value.page.openInNewTab) {
      const url = new URL(path, window.location.origin);
      Object.entries(query).forEach(([key, val]) => {
        url.searchParams.set(key, val);
      });
      window.open(url.toString(), '_blank');
    } else {
      void router.push({ path, query });
    }
    return;
  }

  if (containerType === 'layout') {
    void router.push({
      path: buildFormPath(mode, recordId, true),
      query,
    });
    return;
  }

  addDefaultFormData.value = {};
  formDialogMode.value = mode;
  editingId.value = recordId;
  formDialogVisible.value = true;
}

function handleTaskClick(task: ZqGanttTask) {
  if (Date.now() < ignoreTaskClickUntil.value) {
    return;
  }
  const row = listItems.value.find(
    (item) => String(getRowPk(item, pkField.value)) === String(task.id),
  );
  if (!row) return;
  if (formPermissions.value.edit) {
    openRecordDialog(row, 'edit');
    return;
  }
  if (formPermissions.value.view) {
    openRecordDialog(row, 'view');
  }
}

function findRecordIndex(taskId: string) {
  return listItems.value.findIndex(
    (item) => String(getRowPk(item, pkField.value)) === String(taskId),
  );
}

/**
 * 拖拽后 frappe-gantt 已就地改了条形图；成功保存后再同步本地缓存。
 * ZqFrappeGantt 会按 fingerprint 去重，避免无意义整表刷新。
 */
function syncListItemAfterSave(recordId: string, patch: Record<string, any>) {
  const index = findRecordIndex(recordId);
  if (index < 0) return;
  Object.assign(listItems.value[index]!, patch);
}

async function handleDateChange(payload: ZqGanttDateChangePayload) {
  if (!canEditDates.value || updating.value) return;
  const recordId = String(payload.task.id || '');
  if (!recordId) return;

  ignoreTaskClickUntil.value = Date.now() + 500;

  const startField = ganttConfig.value.startField;
  const endField = ganttConfig.value.endField;
  const startMeta = fieldMetaByField.value[startField];
  const endMeta = fieldMetaByField.value[endField];
  const startValue = formatDateForFormField(payload.start, startMeta);
  const endValue = formatDateForFormField(payload.end, endMeta);

  const main: Record<string, any> = {
    [startField]: startValue,
  };
  if (endField !== startField) {
    main[endField] = endValue;
  }

  updating.value = true;
  try {
    await updateFormDataApi(props.formCode, recordId, { main });
    syncListItemAfterSave(recordId, main);
    ElMessage.success($t('common.updateSuccess'));
  } catch (error: any) {
    ElMessage.error(
      error?.message || $t('form-manager.views.ganttRuntime.updateFailed'),
    );
    await loadData();
  } finally {
    updating.value = false;
  }
}

async function handleProgressChange(payload: ZqGanttProgressChangePayload) {
  if (!canEditProgress.value || updating.value) return;
  const progressField = ganttConfig.value.progressField;
  if (!progressField) return;
  const recordId = String(payload.task.id || '');
  if (!recordId) return;

  ignoreTaskClickUntil.value = Date.now() + 500;

  const progress = Math.max(0, Math.min(100, Math.round(Number(payload.progress) || 0)));
  const main = { [progressField]: progress };

  updating.value = true;
  try {
    await updateFormDataApi(props.formCode, recordId, { main });
    syncListItemAfterSave(recordId, main);
    ElMessage.success($t('common.updateSuccess'));
  } catch (error: any) {
    ElMessage.error(
      error?.message || $t('form-manager.views.ganttRuntime.updateFailed'),
    );
    await loadData();
  } finally {
    updating.value = false;
  }
}

async function handleDataSaved() {
  await loadData();
}

watch(
  () => ganttConfig.value.defaultViewMode,
  (mode) => {
    activeViewMode.value = mode || 'Day';
  },
  { immediate: true },
);

watch(
  () => [props.formCode, props.viewConfig],
  () => {
    void loadData();
  },
  { deep: true, immediate: true },
);
</script>

<template>
  <div class="h-full overflow-hidden">
    <div
      v-if="!hasRequiredConfig"
      v-loading="loading"
      class="text-muted-foreground flex h-full items-center justify-center text-sm"
    >
      {{ $t('form-manager.views.ganttRuntime.configRequired') }}
    </div>

    <Page
      v-else
      auto-content-height
      v-loading="loading || updating"
      :height-offset="heightOffset"
      content-class="!overflow-hidden min-h-0 !p-0"
    >
      <component :is="'style'" v-if="ganttStatusColorCss">
        {{ ganttStatusColorCss }}
      </component>
      <div
        class="bg-background-deep flex h-full min-h-0 flex-col overflow-hidden rounded-[8px]"
      >
        <!-- 单行工具栏 -->
        <div
          class="gantt-toolbar bg-background flex h-11 w-full shrink-0 flex-nowrap items-center gap-2 overflow-x-auto mb-3 p-4 h-16"
        >
          <template v-for="field in headerSearchFields" :key="field.field">
            <div
              class="gantt-toolbar-field-wrap shrink-0"
              :class="getSearchFieldWrapClass(field)"
            >
              <ElInput
                v-if="!field.component || field.component === 'input'"
                v-model="searchForm[field.field]"
                :placeholder="field.label"
                clearable
                class="!w-full"
                @keyup.enter="handleSearch"
                @clear="handleSearch"
              />
              <ElSelect
                v-else-if="field.component === 'select'"
                v-model="searchForm[field.field]"
                :placeholder="field.label"
                clearable
                :filterable="isQuerySelectFilterable(field)"
                :multiple="field.multiple"
                collapse-tags
                collapse-tags-tooltip
                class="!w-full"
                @change="handleSearch"
                @clear="handleSearch"
              >
                <ElOption
                  v-for="opt in field.options"
                  :key="opt.value"
                  :label="opt.label"
                  :value="opt.value"
                />
              </ElSelect>
              <ElDatePicker
                v-else-if="
                  field.component === 'date' ||
                  field.component === 'date-picker' ||
                  field.component === 'datetime' ||
                  field.component === 'daterange' ||
                  field.component === 'datetimerange'
                "
                v-model="searchForm[field.field]"
                :type="
                  field.type === 'range'
                    ? field.showTime
                      ? 'datetimerange'
                      : 'daterange'
                    : field.showTime
                      ? 'datetime'
                      : (field.component as any) || 'date'
                "
                :placeholder="field.label"
                :start-placeholder="$t('common.startDate')"
                :end-placeholder="$t('common.endDate')"
                :format="field.showTime ? 'YYYY-MM-DD HH:mm:ss' : 'YYYY-MM-DD'"
                :value-format="
                  field.showTime ? 'YYYY-MM-DD HH:mm:ss' : 'YYYY-MM-DD'
                "
                clearable
                class="!w-full"
                @change="handleSearch"
                @clear="handleSearch"
              />
              <UserSelector
                v-else-if="
                  field.component === 'user-selector' ||
                  field.component === 'user-select'
                "
                v-model="searchForm[field.field]"
                :placeholder="field.label"
                multiple
                clearable
                collapse-tags
                collapse-tags-tooltip
                class="!w-full"
                @change="handleSearch"
              />
              <DeptSelector
                v-else-if="
                  field.component === 'dept-selector' ||
                  field.component === 'dept-select' ||
                  field.component === 'department-selector'
                "
                v-model="searchForm[field.field]"
                :placeholder="field.label"
                multiple
                clearable
                collapse-tags
                collapse-tags-tooltip
                class="!w-full"
                @change="handleSearch"
              />
              <PostSelector
                v-else-if="
                  field.component === 'post-selector' ||
                  field.component === 'post-select' ||
                  field.component === 'position-selector'
                "
                v-model="searchForm[field.field]"
                :placeholder="field.label"
                multiple
                clearable
                collapse-tags
                collapse-tags-tooltip
                class="!w-full"
                @change="handleSearch"
              />
              <FormSelector
                v-else-if="
                  field.component === 'form-selector' ||
                  field.originalComponent === 'form-selector'
                "
                v-model="searchForm[field.field]"
                :form-code="field.formCode"
                :value-field="field.valueField || 'id'"
                :label-field="field.labelField || 'name'"
                :placeholder="field.label"
                multiple
                clearable
                class="!w-full"
                @change="handleSearch"
              />
              <TableSelector
                v-else-if="
                  field.component === 'table-selector' ||
                  field.originalComponent === 'table-selector'
                "
                v-model="searchForm[field.field]"
                :data-source-type="field.dataSourceType || 'static'"
                :form-code="field.formCode"
                :dict-code="field.dictCode"
                :data-source-code="field.dataSourceCode"
                :value-field="field.valueField || 'id'"
                :label-field="field.labelField || 'name'"
                :columns="field.columns"
                :search-fields="field.searchFields"
                :placeholder="field.label"
                multiple
                clearable
                class="!w-full"
                @change="handleSearch"
              />
              <ElInput
                v-else
                v-model="searchForm[field.field]"
                :placeholder="field.label"
                clearable
                size="small"
                class="!w-full"
                @keyup.enter="handleSearch"
                @clear="handleSearch"
              />
            </div>
          </template>

          <ElTag
            v-if="noDateCount > 0"
            type="info"
            effect="plain"
            size="small"
            round
            class="shrink-0"
          >
            {{
              $t('form-manager.views.ganttRuntime.noDateCount', {
                count: noDateCount,
              })
            }}
          </ElTag>

          <div class="ml-auto flex shrink-0 flex-nowrap items-center gap-2">
            <ZqGanttViewModeTabs v-model="activeViewMode" />

            <div class="flex shrink-0 flex-nowrap items-center gap-1">
            <ElTooltip
              v-if="headerSearchFields.length > 0"
              :content="$t('common.search')"
              placement="top"
            >
              <ElButton
                circle
                :icon="Search"
                :title="$t('common.search')"
                @click="handleSearch"
              />
            </ElTooltip>
            <ElTooltip
              v-if="headerSearchFields.length > 0"
              :content="$t('common.reset')"
              placement="top"
            >
              <ElButton
                circle
                :icon="RotateCcw"
                :title="$t('common.reset')"
                @click="handleResetSearch"
              />
            </ElTooltip>
            <ElTooltip :content="$t('common.refresh')" placement="top">
              <ElButton
                circle
                :icon="RefreshCw"
                :title="$t('common.refresh')"
                @click="loadData"
              />
            </ElTooltip>
            <ElTooltip
              v-if="formPermissions.add"
              :content="$t('common.add')"
              placement="top"
            >
              <ElButton
                circle
                type="primary"
                :icon="CirclePlus"
                :title="$t('common.add')"
                @click="openAddDialog()"
              />
            </ElTooltip>
            </div>
          </div>
        </div>

        <!-- 主体：左侧表格 + 右侧时间轴 -->
        <div class="gantt-workspace flex min-h-0 flex-1 bg-background overflow-hidden">
          <ElEmpty
            v-if="!loading && ganttTasks.length === 0"
            class="m-auto"
            :description="emptyDescription"
          >
            <ElButton
              v-if="formPermissions.add"
              type="primary"
              :icon="CirclePlus"
              @click="openAddDialog()"
            >
              {{ $t('form-manager.views.ganttRuntime.addFirstTask') }}
            </ElButton>
          </ElEmpty>

          <template v-else-if="ganttTasks.length > 0">
            <aside
              v-if="showLeftPanel"
              class="gantt-grid-pane border-border flex shrink-0 flex-col overflow-hidden border-r"
              :style="{ width: `${leftPanelWidth}px` }"
            >
              <div
                ref="leftBodyRef"
                class="gantt-grid-body min-h-0 flex-1 overflow-auto"
                @scroll="syncScrollFromLeft"
              >
                <div class="gantt-grid-scroll-content">
                  <div
                    class="gantt-grid-header border-border bg-background text-muted-foreground sticky top-0 z-10 flex shrink-0 items-stretch border-b text-xs font-medium"
                    :style="{ height: `${headerHeight}px` }"
                  >
                    <div
                      v-for="column in leftPanelColumns"
                      :key="column.id"
                      class="gantt-grid-cell flex items-end pb-2"
                      :class="[
                        column.cellClass,
                        column.builtin === 'task' ? 'px-3' : 'px-2',
                      ]"
                    >
                      {{ getLeftPanelColumnLabel(column.id) }}
                      <span
                        v-if="column.builtin === 'task'"
                        class="text-muted-foreground/80 ml-1 font-normal"
                      >
                        ({{ ganttTasks.length }})
                      </span>
                    </div>
                  </div>

                  <button
                    v-for="task in ganttTasks"
                    :key="task.id"
                    type="button"
                    class="gantt-grid-row border-border hover:bg-muted/40 flex w-full items-center border-b text-left transition-colors"
                    :class="{
                      'bg-muted/50': hoveredTaskId === task.id,
                    }"
                    :style="{ height: `${rowHeight}px` }"
                    @click="handleTaskClick(task)"
                    @mouseenter="hoveredTaskId = task.id"
                    @mouseleave="hoveredTaskId = null"
                  >
                    <template v-for="column in leftPanelColumns" :key="column.id">
                      <div
                        v-if="column.builtin === 'task'"
                        class="gantt-grid-cell gantt-grid-cell--name px-3"
                      >
                        <span class="text-foreground truncate text-sm font-medium">
                          {{ task.name }}
                        </span>
                      </div>
                      <div
                        v-else-if="column.builtin === 'start'"
                        class="gantt-grid-cell gantt-grid-cell--date text-muted-foreground px-2 text-xs tabular-nums"
                      >
                        {{ task.start }}
                      </div>
                      <div
                        v-else-if="column.builtin === 'end'"
                        class="gantt-grid-cell gantt-grid-cell--date text-muted-foreground px-2 text-xs tabular-nums"
                      >
                        {{ task.end }}
                      </div>
                      <div
                        v-else-if="column.builtin === 'progress'"
                        class="gantt-grid-cell gantt-grid-cell--progress px-2"
                      >
                        <div class="flex items-center gap-1.5">
                          <div class="bg-muted h-1.5 min-w-0 flex-1 overflow-hidden rounded-full">
                            <div
                              class="h-full rounded-full"
                              :class="getTaskProgressDisplayColor(task) ? '' : 'bg-primary'"
                              :style="{
                                width: `${getTaskProgress(task) ?? 0}%`,
                                ...(getTaskProgressDisplayColor(task)
                                  ? { backgroundColor: getTaskProgressDisplayColor(task) }
                                  : {}),
                              }"
                            />
                          </div>
                          <span class="text-muted-foreground w-7 shrink-0 text-right text-[11px] tabular-nums">
                            {{ getTaskProgress(task) ?? 0 }}%
                          </span>
                        </div>
                      </div>
                      <div
                        v-else
                        class="gantt-grid-cell gantt-grid-cell--extra px-2"
                      >
                        <GanttLeftPanelFieldCell
                          :row="getTaskRecord(task.id) || {}"
                          :field="column.field || column.id"
                          :field-props="getLeftPanelFieldProps(column.field || column.id)"
                          :meta-options="fieldMetaByField[column.field || column.id]?.options"
                          :component="fieldMetaByField[column.field || column.id]?.component"
                        />
                      </div>
                    </template>
                  </button>
                </div>
              </div>
            </aside>

            <div
              v-if="showLeftPanel"
              class="gantt-resize-handle bg-border hover:bg-primary/60 active:bg-primary relative z-10 w-0.5 shrink-0 cursor-col-resize transition-colors"
              @mousedown="startResize"
            />

            <div class="gantt-timeline-pane min-h-0 min-w-0 flex-1 overflow-hidden">
              <ZqFrappeGantt
                ref="ganttRef"
                :tasks="ganttTasks"
                :view-mode="(activeViewMode as ZqGanttViewMode)"
                :readonly="!formPermissions.edit"
                :readonly-dates="!canEditDates"
                :readonly-progress="!canEditProgress"
                :bar-height="barHeight"
                :padding="GANTT_PADDING"
                :upper-header-height="GANTT_UPPER_HEADER"
                :lower-header-height="GANTT_LOWER_HEADER"
                :bar-corner-radius="ganttConfig.barCornerRadius"
                :scroll-to="ganttConfig.showTodayMarker !== false ? 'today' : 'start'"
                :language="ganttLanguage"
                :hide-bar-label="showLeftPanel"
                @date-change="handleDateChange"
                @progress-change="handleProgressChange"
                @task-click="handleTaskClick"
                @scroll="syncScrollFromGantt"
              />
            </div>
          </template>
        </div>
      </div>
    </Page>

    <FormDataDialog
      v-if="formMeta && usesDialogContainer"
      v-model="formDialogVisible"
      :mode="formDialogMode"
      :form-code="formCode"
      :form-config="formMeta.form_config"
      :edit-id="editingId"
      :pk-field="pkField"
      :default-form-data="addDefaultFormData"
      :container-type="dialogContainerType"
      :dialog-config="ganttConfig.dialog"
      :drawer-config="ganttConfig.drawer"
      :show-confirm-button="ganttConfig.showConfirmButton"
      :after-save-action="ganttConfig.afterSaveAction"
      :form-type="formMeta.form_type"
      @saved="handleDataSaved"
    />
  </div>
</template>

<style scoped>
.gantt-toolbar {
  scrollbar-width: thin;
}

.gantt-toolbar-field-wrap {
  flex: 0 0 auto;
}

.gantt-toolbar-field-wrap :deep(.el-input),
.gantt-toolbar-field-wrap :deep(.el-select),
.gantt-toolbar-field-wrap :deep(.el-date-editor),
.gantt-toolbar-field-wrap :deep(.form-selector),
.gantt-toolbar-field-wrap :deep(.w-full) {
  width: 100% !important;
  max-width: 100%;
}

.gantt-grid-scroll-content {
  min-width: 100%;
  width: max-content;
}

.gantt-grid-cell--name {
  width: 0;
  flex: 1 1 auto;
  min-width: 120px;
}

.gantt-grid-cell--date {
  width: 92px;
  flex: 0 0 92px;
}

.gantt-grid-cell--progress {
  width: 88px;
  flex: 0 0 88px;
}

.gantt-grid-cell--extra {
  width: 84px;
  flex: 0 0 84px;
}

.gantt-grid-row:focus-visible {
  outline: 2px solid hsl(var(--ring));
  outline-offset: -2px;
}
</style>
