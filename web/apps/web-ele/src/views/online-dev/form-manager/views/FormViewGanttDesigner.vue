<script lang="ts" setup>
import type { FormViewGanttConfig, FormViewKanbanCardFieldProps, FormViewGanttProgressLevel, FormViewGanttStatusOption, GanttZoomMode } from './types';

import { computed, ref } from 'vue';

import { $t } from '@vben/locales';

import {
  ElCheckbox,
  ElCheckboxGroup,
  ElForm,
  ElInputNumber,
  ElOption,
  ElScrollbar,
  ElSelect,
  ElSwitch,
} from 'element-plus';

import { ZqTabs, type ZqTabItem } from '@zq/ui';

import ListQueryFieldsConfigPanel from '../modules/ListQueryFieldsConfigPanel.vue';
import GanttLeftPanelFieldsConfigPanel from '../modules/GanttLeftPanelFieldsConfigPanel.vue';
import GanttProgressFieldConfigPanel from '../modules/GanttProgressFieldConfigPanel.vue';
import GanttStatusFieldConfigPanel from '../modules/GanttStatusFieldConfigPanel.vue';
import ViewFormSettingsPanel from '../modules/ViewFormSettingsPanel.vue';
import {
  createListFilterFieldFromFormField,
  mapFilterFieldsFromData,
} from '../utils/list-query-field-design';
import { buildGanttLeftPanelBuiltinColumns } from '../utils/gantt-left-panel-columns';
import {
  filterGanttDateFields,
  filterGanttMilestoneFields,
  filterGanttProgressFields,
  filterGanttStatusFields,
  type GanttFieldOption,
} from '../utils/gantt-field-options';
import {
  extractViewFormSettingsFromGanttConfig,
  mergeGanttConfigWithViewFormSettings,
} from '../utils/view-form-settings';
import {
  createDefaultGanttViewConfig,
  normalizeGanttViewConfig,
} from './types';

const props = withDefaults(
  defineProps<{
    embedded?: boolean;
    formFields?: Array<Record<string, any>>;
    modelValue?: FormViewGanttConfig;
  }>(),
  {
    embedded: false,
    formFields: () => [],
    modelValue: () => createDefaultGanttViewConfig(),
  },
);

const emit = defineEmits<{
  'update:modelValue': [value: FormViewGanttConfig];
}>();

const activeLeftTab = ref('query');

const leftTabItems = computed<ZqTabItem[]>(() => [
  {
    key: 'query',
    label: $t('form-manager.listDesign.queryTab'),
  },
  {
    key: 'formSettings',
    label: $t('form-manager.views.ganttDesigner.formSettingsTab'),
  },
]);

function patchConfig(patch: Partial<FormViewGanttConfig>) {
  emit('update:modelValue', {
    ...config.value,
    ...patch,
  });
}

const availableFields = computed<GanttFieldOption[]>(() =>
  (props.formFields || [])
    .filter((item) => item?.field)
    .map((item) => ({
      component: item.component,
      field: item.field,
      label: item.label || item.field,
      options: item.options,
      dbType: item.dbType,
      props: item.props,
      dataSourceType: item.dataSourceType,
      dictCode: item.dictCode,
      dataSourceCode: item.dataSourceCode,
      formCode: item.formCode,
      valueField: item.valueField,
      labelField: item.labelField,
      columns: item.columns,
      searchFields: item.searchFields,
    })),
);

const config = computed<FormViewGanttConfig>({
  get: () => {
    const normalized = normalizeGanttViewConfig(props.modelValue);
    return {
      ...normalized,
      searchFields: mapFilterFieldsFromData(
        normalized.searchFields || [],
        availableFields.value,
      ),
    };
  },
  set: (value) => emit('update:modelValue', value),
});

const viewFormSettings = computed({
  get: () => extractViewFormSettingsFromGanttConfig(config.value),
  set: (value) =>
    patchConfig(mergeGanttConfigWithViewFormSettings(config.value, value)),
});

const dateFields = computed(() => filterGanttDateFields(availableFields.value));
/** 无法识别日期字段时回退为全部字段，避免下拉为空无法配置 */
const dateFieldOptions = computed(() =>
  dateFields.value.length > 0 ? dateFields.value : availableFields.value,
);
const progressFields = computed(() =>
  filterGanttProgressFields(availableFields.value),
);
const progressFieldOptions = computed(() =>
  progressFields.value.length > 0 ? progressFields.value : availableFields.value,
);
const milestoneFields = computed(() =>
  filterGanttMilestoneFields(availableFields.value),
);
const statusFields = computed(() =>
  filterGanttStatusFields(availableFields.value),
);

const queryFields = computed<any[]>({
  get: () => config.value.searchFields || [],
  set: (value) => patchConfig({ searchFields: value }),
});

function addQueryField(field: GanttFieldOption) {
  if (queryFields.value.find((f) => f.field === field.field)) return;
  queryFields.value = [
    ...queryFields.value,
    createListFilterFieldFromFormField(field as any),
  ];
}

function removeQueryField(index: number) {
  const next = [...queryFields.value];
  next.splice(index, 1);
  queryFields.value = next;
}

const selectedQueryFieldKeys = computed({
  get: () => queryFields.value.map((item) => item.field),
  set: (val) => {
    const currentKeys = queryFields.value.map((item) => item.field);
    val.forEach((key) => {
      if (!currentKeys.includes(key)) {
        const field = availableFields.value.find((f) => f.field === key);
        if (field) addQueryField(field);
      }
    });
    currentKeys.forEach((key) => {
      if (!val.includes(key)) {
        const index = queryFields.value.findIndex((item) => item.field === key);
        if (index !== -1) removeQueryField(index);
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

const viewModeOptions = computed(() => [
  { value: 'Day' as GanttZoomMode, label: $t('form-manager.views.ganttDesigner.viewModeDay') },
  { value: 'Week' as GanttZoomMode, label: $t('form-manager.views.ganttDesigner.viewModeWeek') },
  { value: 'Month' as GanttZoomMode, label: $t('form-manager.views.ganttDesigner.viewModeMonth') },
  { value: 'Year' as GanttZoomMode, label: $t('form-manager.views.ganttDesigner.viewModeYear') },
]);

const leftPanelFieldOptions = computed(() =>
  availableFields.value.filter(
    (item) =>
      item.field !== config.value.titleField &&
      item.field !== config.value.startField &&
      item.field !== config.value.endField &&
      item.field !== config.value.progressField,
  ),
);

const leftPanelBuiltinColumns = computed(() =>
  buildGanttLeftPanelBuiltinColumns(config.value, $t),
);

function patchLeftPanelFields(update: {
  fieldOrder: string[];
  fieldProps: Record<string, FormViewKanbanCardFieldProps>;
  fields: string[];
}) {
  patchConfig({
    leftPanelFields: update.fields,
    leftPanelFieldOrder: update.fieldOrder,
    leftPanelFieldProps: update.fieldProps,
  });
}

function patchStatusFieldConfig(update: {
  statusField: string;
  statusOptions: FormViewGanttStatusOption[];
}) {
  patchConfig({
    statusField: update.statusField,
    statusOptions: update.statusOptions,
  });
}

function patchProgressFieldConfig(update: {
  progressColorByLevel: boolean;
  progressField: string;
  progressLevels: FormViewGanttProgressLevel[];
}) {
  patchConfig({
    progressField: update.progressField,
    progressColorByLevel: update.progressColorByLevel,
    progressLevels: update.progressLevels,
  });
}

const leftPanelReservedFields = computed(() =>
  [
    config.value.titleField,
    config.value.startField,
    config.value.endField,
    config.value.progressField,
  ].filter((field): field is string => !!field),
);
</script>

<template>
  <div class="dark:bg-background-deep flex h-full min-h-0 w-full overflow-hidden">
    <!-- 左侧：查询字段 / 表单设置 -->
    <div
      class="bg-card flex h-[calc(100%-12px)] min-h-0 w-[320px] flex-col rounded-[8px]"
      :class="{ 'ml-4': !embedded }"
    >
      <div class="px-3 py-4 pb-0">
        <ZqTabs v-model="activeLeftTab" :items="leftTabItems" />
      </div>
      <div class="mt-3 min-h-0 flex-1 overflow-hidden">
        <div v-show="activeLeftTab === 'query'" class="h-full">
          <ElScrollbar class="h-full">
            <div class="p-4">
              <div class="border-border mb-4 flex items-center justify-between">
                <span class="text-muted-foreground text-xs">
                  {{ $t('form-manager.listDesign.querySelectionTip') }}
                </span>
                <ElCheckbox
                  v-if="availableFields.length > 0"
                  v-model="isQueryAllSelected"
                  :indeterminate="isQueryIndeterminate"
                  size="small"
                >
                  {{ $t('form-manager.listDesign.selectAll') }}
                </ElCheckbox>
              </div>
              <ElCheckboxGroup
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
                      <span class="text-foreground text-sm font-medium">
                        {{ field.label }}
                      </span>
                      <span class="text-muted-foreground text-xs">
                        {{ field.field }}
                      </span>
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

        <div v-show="activeLeftTab === 'formSettings'" class="h-full">
          <ElScrollbar class="h-full">
            <div class="px-4 pb-4">
              <ViewFormSettingsPanel
                v-model="viewFormSettings"
                :available-fields="availableFields"
                layout-route-only
                :layout-route-only-tip="$t('form-manager.views.ganttDesigner.layoutRouteOnlyTip')"
              />
            </div>
          </ElScrollbar>
        </div>
      </div>
    </div>

    <!-- 右侧：查询配置 + 甘特配置 -->
    <div class="min-h-0 flex-1 overflow-hidden">
      <ElScrollbar class="h-full">
        <div class="px-3">
          <ListQueryFieldsConfigPanel v-model:query-fields="queryFields" />

          <div class="bg-card mt-4 min-h-[420px] rounded-lg shadow-sm">
            <div class="border-border border-b px-4 py-3">
              <h3 class="font-medium">
                {{ $t('form-manager.views.ganttDesigner.ganttConfigTitle') }}
              </h3>
            </div>

            <div class="p-4">
              <ElForm label-position="top" size="small" class="gantt-design-form">
                <section class="bg-muted/30 border-border mb-4 rounded-xl border p-4">
                  <h4 class="mb-3 text-sm font-semibold">
                    {{ $t('form-manager.views.ganttDesigner.fieldMappingTitle') }}
                  </h4>
                  <p
                    v-if="dateFields.length === 0 && availableFields.length > 0"
                    class="text-muted-foreground mb-3 text-xs"
                  >
                    {{ $t('form-manager.views.ganttDesigner.dateFieldFallbackTip') }}
                  </p>
                  <div class="grid grid-cols-1 gap-4 xl:grid-cols-2">
                    <div
                      class="border-border flex items-center justify-between gap-4 rounded-lg border px-3 py-2.5"
                    >
                      <div class="min-w-0">
                        <p class="text-sm font-medium">
                          {{ $t('form-manager.views.ganttDesigner.titleField') }}
                          <span class="text-destructive">*</span>
                        </p>
                        <p class="text-muted-foreground mt-0.5 text-xs">
                          {{ $t('form-manager.views.ganttDesigner.titleFieldHint') }}
                        </p>
                      </div>
                      <ElSelect
                        :model-value="config.titleField"
                        class="gantt-setting-control shrink-0"
                        size="small"
                        filterable
                        clearable
                        :placeholder="$t('form-manager.views.ganttDesigner.fieldPlaceholder')"
                        @update:model-value="patchConfig({ titleField: String($event || '') })"
                      >
                        <ElOption
                          v-for="item in availableFields"
                          :key="item.field"
                          :label="item.label"
                          :value="item.field"
                        />
                      </ElSelect>
                    </div>

                    <div
                      class="border-border flex items-center justify-between gap-4 rounded-lg border px-3 py-2.5"
                    >
                      <div class="min-w-0">
                        <p class="text-sm font-medium">
                          {{ $t('form-manager.views.ganttDesigner.startField') }}
                          <span class="text-destructive">*</span>
                        </p>
                        <p class="text-muted-foreground mt-0.5 text-xs">
                          {{ $t('form-manager.views.ganttDesigner.startFieldHint') }}
                        </p>
                      </div>
                      <ElSelect
                        :model-value="config.startField"
                        class="gantt-setting-control shrink-0"
                        size="small"
                        filterable
                        clearable
                        :placeholder="$t('form-manager.views.ganttDesigner.fieldPlaceholder')"
                        @update:model-value="patchConfig({ startField: String($event || '') })"
                      >
                        <ElOption
                          v-for="item in dateFieldOptions"
                          :key="item.field"
                          :label="item.label"
                          :value="item.field"
                        />
                      </ElSelect>
                    </div>

                    <div
                      class="border-border flex items-center justify-between gap-4 rounded-lg border px-3 py-2.5"
                    >
                      <div class="min-w-0">
                        <p class="text-sm font-medium">
                          {{ $t('form-manager.views.ganttDesigner.endField') }}
                          <span class="text-destructive">*</span>
                        </p>
                        <p class="text-muted-foreground mt-0.5 text-xs">
                          {{ $t('form-manager.views.ganttDesigner.endFieldHint') }}
                        </p>
                      </div>
                      <ElSelect
                        :model-value="config.endField"
                        class="gantt-setting-control shrink-0"
                        size="small"
                        filterable
                        clearable
                        :placeholder="$t('form-manager.views.ganttDesigner.fieldPlaceholder')"
                        @update:model-value="patchConfig({ endField: String($event || '') })"
                      >
                        <ElOption
                          v-for="item in dateFieldOptions"
                          :key="item.field"
                          :label="item.label"
                          :value="item.field"
                        />
                      </ElSelect>
                    </div>

                    <div
                      class="border-border flex items-center justify-between gap-4 rounded-lg border px-3 py-2.5"
                    >
                      <div class="min-w-0">
                        <p class="text-sm font-medium">
                          {{ $t('form-manager.views.ganttDesigner.milestoneField') }}
                        </p>
                        <p class="text-muted-foreground mt-0.5 text-xs">
                          {{ $t('form-manager.views.ganttDesigner.milestoneFieldHint') }}
                        </p>
                      </div>
                      <ElSelect
                        :model-value="config.milestoneField"
                        class="gantt-setting-control shrink-0"
                        size="small"
                        filterable
                        clearable
                        :placeholder="$t('form-manager.views.ganttDesigner.optionalPlaceholder')"
                        @update:model-value="patchConfig({ milestoneField: String($event || '') })"
                      >
                        <ElOption
                          v-for="item in milestoneFields"
                          :key="item.field"
                          :label="item.label"
                          :value="item.field"
                        />
                      </ElSelect>
                    </div>

                    <div class="grid min-w-0 grid-cols-1 items-stretch gap-3 xl:col-span-2 xl:grid-cols-2">
                      <GanttProgressFieldConfigPanel
                        :progress-field="config.progressField"
                        :progress-color-by-level="config.progressColorByLevel"
                        :progress-levels="config.progressLevels || []"
                        :available-fields="progressFieldOptions"
                        @change="patchProgressFieldConfig"
                      />
                      <GanttStatusFieldConfigPanel
                        :status-field="config.statusField"
                        :status-options="config.statusOptions || []"
                        :available-fields="statusFields.length > 0 ? statusFields : availableFields"
                        @change="patchStatusFieldConfig"
                      />
                    </div>
                  </div>
                </section>

                <section class="bg-muted/30 border-border mb-4 rounded-xl border p-4">
                  <h4 class="mb-3 text-sm font-semibold">
                    {{ $t('form-manager.views.ganttDesigner.displayTitle') }}
                  </h4>
                  <div class="grid grid-cols-1 gap-4 xl:grid-cols-2">
                    <div
                      class="border-border flex items-center justify-between gap-4 rounded-lg border px-3 py-2.5"
                    >
                      <span class="text-sm">
                        {{ $t('form-manager.views.ganttDesigner.defaultViewMode') }}
                      </span>
                      <ElSelect
                        :model-value="config.defaultViewMode"
                        class="gantt-setting-control shrink-0"
                        size="small"
                        @update:model-value="
                          patchConfig({ defaultViewMode: $event as GanttZoomMode })
                        "
                      >
                        <ElOption
                          v-for="item in viewModeOptions"
                          :key="item.value"
                          :label="item.label"
                          :value="item.value"
                        />
                      </ElSelect>
                    </div>

                    <div
                      class="border-border flex items-center justify-between gap-4 rounded-lg border px-3 py-2.5"
                    >
                      <span class="text-sm">
                        {{ $t('form-manager.views.ganttDesigner.pageSize') }}
                      </span>
                      <ElInputNumber
                        :model-value="config.pageSize || 500"
                        :min="20"
                        :max="2000"
                        size="small"
                        class="gantt-setting-number shrink-0"
                        controls-position="right"
                        @update:model-value="
                          patchConfig({ pageSize: Number($event || 500) })
                        "
                      />
                    </div>

                    <div
                      class="border-border flex items-center justify-between gap-4 rounded-lg border px-3 py-2.5"
                    >
                      <div class="min-w-0">
                        <p class="text-sm font-medium">
                          {{ $t('form-manager.views.ganttDesigner.enableDragMove') }}
                        </p>
                        <p class="text-muted-foreground mt-0.5 text-xs">
                          {{ $t('form-manager.views.ganttDesigner.enableDragMoveHint') }}
                        </p>
                      </div>
                      <ElSwitch
                        :model-value="config.enableDragMove !== false"
                        @update:model-value="patchConfig({ enableDragMove: !!$event })"
                      />
                    </div>

                    <div
                      class="border-border flex items-center justify-between gap-4 rounded-lg border px-3 py-2.5"
                    >
                      <div class="min-w-0">
                        <p class="text-sm font-medium">
                          {{ $t('form-manager.views.ganttDesigner.enableDragProgress') }}
                        </p>
                        <p class="text-muted-foreground mt-0.5 text-xs">
                          {{ $t('form-manager.views.ganttDesigner.enableDragProgressHint') }}
                        </p>
                      </div>
                      <ElSwitch
                        :model-value="config.enableDragProgress !== false"
                        @update:model-value="patchConfig({ enableDragProgress: !!$event })"
                      />
                    </div>

                    <div
                      class="border-border flex items-center justify-between gap-4 rounded-lg border px-3 py-2.5"
                    >
                      <div class="min-w-0">
                        <p class="text-sm font-medium">
                          {{ $t('form-manager.views.ganttDesigner.showTodayMarker') }}
                        </p>
                        <p class="text-muted-foreground mt-0.5 text-xs">
                          {{ $t('form-manager.views.ganttDesigner.showTodayMarkerHint') }}
                        </p>
                      </div>
                      <ElSwitch
                        :model-value="config.showTodayMarker !== false"
                        @update:model-value="patchConfig({ showTodayMarker: !!$event })"
                      />
                    </div>

                    <div
                      class="border-border flex items-center justify-between gap-4 rounded-lg border px-3 py-2.5"
                    >
                      <div class="min-w-0">
                        <p class="text-sm font-medium">
                          {{ $t('form-manager.views.ganttDesigner.showLeftPanel') }}
                        </p>
                        <p class="text-muted-foreground mt-0.5 text-xs">
                          {{ $t('form-manager.views.ganttDesigner.showLeftPanelHint') }}
                        </p>
                      </div>
                      <ElSwitch
                        :model-value="config.showLeftPanel !== false"
                        @update:model-value="patchConfig({ showLeftPanel: !!$event })"
                      />
                    </div>

                    <div
                      v-if="config.showLeftPanel !== false"
                      class="xl:col-span-2"
                    >
                      <GanttLeftPanelFieldsConfigPanel
                        :fields="config.leftPanelFields || []"
                        :field-order="config.leftPanelFieldOrder || []"
                        :field-props="config.leftPanelFieldProps || {}"
                        :available-fields="leftPanelFieldOptions"
                        :builtin-columns="leftPanelBuiltinColumns"
                        :reserved-fields="leftPanelReservedFields"
                        @change="patchLeftPanelFields"
                      />
                    </div>
                  </div>
                </section>
              </ElForm>
            </div>
          </div>
        </div>
      </ElScrollbar>
    </div>
  </div>
</template>

<style scoped>
.gantt-design-form :deep(.gantt-form-item) {
  margin-bottom: 0;
}

.gantt-design-form :deep(.gantt-form-item .el-form-item__label) {
  padding: 0;
  margin-bottom: 6px;
  line-height: 1.4;
  font-weight: 500;
  color: var(--el-text-color-primary);
}

.gantt-design-form :deep(.gantt-form-item .el-form-item__content) {
  line-height: 1.4;
}

.gantt-setting-control {
  width: 168px;
  flex-shrink: 0;
}

.gantt-setting-number {
  width: 112px;
  flex-shrink: 0;
}
</style>
