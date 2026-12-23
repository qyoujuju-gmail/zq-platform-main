<script lang="ts" setup>
import type { FormDataListResponse, FormPermissions } from '#/api/online-dev/form-data-api';
import type { FormMeta } from '#/api/online-dev/form-manager';
import type { ZqCalendarEvent } from '#/components/zq-schedule-x-calendar/types';
import type {
  FormViewCalendarConfig,
  FormViewKanbanSearchField,
} from '#/views/online-dev/form-manager/views/types';

import { computed, ref, watch } from 'vue';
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
import dayjs from 'dayjs';

import {
  getFormDataListApi,
  getFormPermissionsApi,
  updateFormDataApi,
} from '#/api/online-dev/form-data-api';
import { getFormByCodeApi } from '#/api/online-dev/form-manager';
import ZqScheduleXCalendar from '#/components/zq-schedule-x-calendar/ZqScheduleXCalendar.vue';
import { DeptSelector } from '#/components/zq-form/dept-selector';
import { FormSelector } from '#/components/zq-form/form-selector';
import { PostSelector } from '#/components/zq-form/post-selector';
import { TableSelector } from '#/components/zq-form/table-selector';
import { UserSelector } from '#/components/zq-form/user-selector';
import { extractFormDesignFields } from '#/views/online-dev/form-manager/utils/extractFormDesignFields';
import { buildFilterQueryParamsFromValues } from '#/views/online-dev/form-manager/utils/list-query-field-design';
import { normalizeDataQuerySettings } from '#/views/online-dev/form-manager/utils/list-data-query-settings';
import {
  createDefaultCalendarViewConfig,
  normalizeCalendarViewConfig,
} from '#/views/online-dev/form-manager/views/types';
import {
  buildRescheduleFormPayload,
  formatCalendarFieldValue,
  mapRecordsToCalendarEvents,
} from '#/views/online-dev/form-render/utils/calendar-record-mapper';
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

import FormDataDialog from './FormDataDialog.vue';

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

const calendarConfig = computed<FormViewCalendarConfig>(() =>
  normalizeCalendarViewConfig({
    ...createDefaultCalendarViewConfig(),
    ...(props.viewConfig || {}),
    dataQuery: normalizeDataQuerySettings(props.viewConfig?.dataQuery),
  }),
);

const hasRequiredConfig = computed(
  () => !!calendarConfig.value.titleField && !!calendarConfig.value.startField,
);

const fieldMetaByField = computed(() => {
  const map: Record<string, RuntimeFieldMeta> = {};
  for (const item of fieldMeta.value) {
    map[item.field] = item;
  }
  return map;
});

const mapped = computed(() =>
  mapRecordsToCalendarEvents(listItems.value, calendarConfig.value, pkField.value),
);

const calendarEvents = computed<ZqCalendarEvent[]>(() => mapped.value.events);
const noDateCount = computed(() => mapped.value.noDateCount);

const scheduleLocale = computed(() => {
  const code = String(locale.value || 'zh-CN');
  if (code.startsWith('en')) return 'en-US';
  if (code.startsWith('zh')) return 'zh-CN';
  return code;
});

const usesDialogContainer = computed(
  () =>
    calendarConfig.value.containerType === 'dialog' ||
    calendarConfig.value.containerType === 'drawer',
);

const dialogContainerType = computed<'dialog' | 'drawer'>(() =>
  calendarConfig.value.containerType === 'dialog' ? 'dialog' : 'drawer',
);

const searchFields = computed<FormViewKanbanSearchField[]>(() =>
  Array.isArray(calendarConfig.value.searchFields)
    ? calendarConfig.value.searchFields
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

function getSearchFieldWrapClass(field: FormViewKanbanSearchField): string {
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
    pageSize: Number(calendarConfig.value.pageSize || 500),
    ...buildSearchParams(),
    ...buildDefaultFiltersQueryParam(
      calendarConfig.value.dataQuery,
      getDefaultFilterContext(userStore),
    ),
  };

  const defaultSort = calendarConfig.value.dataQuery.defaultSort;
  if (Array.isArray(defaultSort) && defaultSort.length > 0) {
    const validSorts = defaultSort.filter((item) => item.field);
    if (validSorts.length > 0) {
      params.sortFields = validSorts.map((item) => item.field).join(',');
      params.sortOrders = validSorts.map((item) => item.order).join(',');
    }
  }

  return params;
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

function handleSearch() {
  void loadData();
}

function handleResetSearch() {
  searchForm.value = {};
  void loadData();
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
  if (returnPath) {
    query.returnPath = returnPath;
  }
  return query;
}

function buildDefaultDataFromSlot(start: Date, allDay: boolean) {
  const config = calendarConfig.value;
  const startMeta = fieldMetaByField.value[config.startField];
  const payload: Record<string, any> = {};
  const startDay = dayjs(start);

  payload[config.startField] = formatCalendarFieldValue(
    startDay,
    startMeta?.component,
    allDay,
  );

  if (config.endField) {
    const endMeta = fieldMetaByField.value[config.endField];
    const endDay = startDay.add(allDay ? 0 : 1, allDay ? 'day' : 'hour');
    payload[config.endField] = formatCalendarFieldValue(
      endDay,
      endMeta?.component,
      allDay,
    );
  }

  if (config.allDayField && allDay) {
    payload[config.allDayField] = true;
  }

  return payload;
}

function openAddDialog(defaultData: Record<string, any> = {}) {
  const containerType = calendarConfig.value.containerType;
  const query = buildAddNavigationQuery(defaultData);

  if (containerType === 'page') {
    const path = buildFormPath('add');
    if (calendarConfig.value.page.openInNewTab) {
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

  addDefaultFormData.value = defaultData;
  formDialogMode.value = 'add';
  editingId.value = null;
  formDialogVisible.value = true;
}

function buildRecordNavigationQuery() {
  const returnPath = buildViewReturnPath();
  return returnPath ? { returnPath } : {};
}

function openRecordDialog(row: Record<string, any>, mode: 'edit' | 'view') {
  if (getRowPk(row, pkField.value) == null) return;
  const containerType = calendarConfig.value.containerType;
  const query = buildRecordNavigationQuery();
  const recordId = String(getRowPk(row, pkField.value));

  if (containerType === 'page') {
    const path = buildFormPath(mode, recordId);
    if (calendarConfig.value.page.openInNewTab) {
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

function handleEventClick(event: ZqCalendarEvent) {
  const row =
    event.record ||
    listItems.value.find(
      (item) => String(getRowPk(item, pkField.value)) === event.id,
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

function handleSlotClick(payload: { start: Date; allDay: boolean }) {
  if (!formPermissions.value.add || !calendarConfig.value.enableSlotCreate) return;
  openAddDialog(buildDefaultDataFromSlot(payload.start, payload.allDay));
}

async function handleEventDrop(payload: {
  event: ZqCalendarEvent;
  newStart: Date;
  newEnd: Date;
}) {
  if (!formPermissions.value.edit || !calendarConfig.value.enableDragReschedule) {
    await loadData();
    return;
  }
  const recordId = payload.event.id;
  updating.value = true;
  try {
    const main = buildRescheduleFormPayload(
      payload.event,
      payload.newStart,
      payload.newEnd,
      calendarConfig.value,
      fieldMetaByField.value,
    );
    await updateFormDataApi(props.formCode, recordId, { main });
    const index = listItems.value.findIndex(
      (item) => String(getRowPk(item, pkField.value)) === String(recordId),
    );
    if (index >= 0) {
      Object.assign(listItems.value[index]!, main);
    }
    ElMessage.success($t('form-manager.views.calendarRuntime.updateSuccess'));
  } catch (error: any) {
    ElMessage.error(
      error?.message || $t('form-manager.views.calendarRuntime.updateFailed'),
    );
    await loadData();
  } finally {
    updating.value = false;
  }
}

function handleDataSaved() {
  formDialogVisible.value = false;
  void loadData();
}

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
      {{ $t('form-manager.views.calendarRuntime.configRequired') }}
    </div>

    <Page
      v-else
      auto-content-height
      v-loading="loading || updating"
      :height-offset="heightOffset"
      content-class="!overflow-hidden min-h-0 !p-0"
    >
      <div
        class="bg-background-deep flex h-full min-h-0 flex-col overflow-hidden rounded-[8px]"
      >
        <div
          class="calendar-toolbar bg-background mb-3 flex h-16 w-full shrink-0 flex-nowrap items-center gap-2 overflow-x-auto p-4"
        >
          <template v-for="field in headerSearchFields" :key="field.field">
            <div
              class="calendar-toolbar-field-wrap shrink-0"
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
              $t('form-manager.views.calendarRuntime.noDateCount', {
                count: noDateCount,
              })
            }}
          </ElTag>

          <div class="ml-auto flex shrink-0 flex-nowrap items-center gap-2">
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

        <div class="bg-background min-h-0 flex-1 overflow-hidden rounded-[8px]">
          <ElEmpty
            v-if="!loading && calendarEvents.length === 0"
            class="m-auto"
            :description="$t('common.noData')"
          >
            <ElButton
              v-if="formPermissions.add"
              type="primary"
              :icon="CirclePlus"
              @click="openAddDialog()"
            >
              {{ $t('common.add') }}
            </ElButton>
          </ElEmpty>

          <div
            v-else
            class="flex h-full min-h-0 flex-col overflow-hidden p-2"
          >
            <div class="min-h-[480px] flex-1 overflow-hidden">
              <ZqScheduleXCalendar
                class="h-full"
                :events="calendarEvents"
                :view-mode="calendarConfig.defaultViewMode"
                :first-day-of-week="calendarConfig.firstDayOfWeek"
                :locale="scheduleLocale"
                :readonly="!formPermissions.view && !formPermissions.edit"
                :enable-drag="
                  formPermissions.edit && calendarConfig.enableDragReschedule
                "
                :enable-slot-create="
                  formPermissions.add && calendarConfig.enableSlotCreate
                "
                :slot-create-includes-time="calendarConfig.slotCreateIncludesTime"
                :show-event-time="calendarConfig.showEventTime"
                @event-click="handleEventClick"
                @slot-click="handleSlotClick"
                @event-drop="handleEventDrop"
              />
            </div>
          </div>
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
      :dialog-config="calendarConfig.dialog"
      :drawer-config="calendarConfig.drawer"
      :show-confirm-button="calendarConfig.showConfirmButton"
      :after-save-action="calendarConfig.afterSaveAction"
      :form-type="formMeta.form_type"
      @saved="handleDataSaved"
    />
  </div>
</template>

<style scoped>
.calendar-toolbar {
  scrollbar-width: thin;
}

.calendar-toolbar-field-wrap {
  flex: 0 0 auto;
}

.calendar-toolbar-field-wrap :deep(.el-input),
.calendar-toolbar-field-wrap :deep(.el-select),
.calendar-toolbar-field-wrap :deep(.el-date-editor),
.calendar-toolbar-field-wrap :deep(.form-selector),
.calendar-toolbar-field-wrap :deep(.w-full) {
  width: 100% !important;
  max-width: 100%;
}
</style>
