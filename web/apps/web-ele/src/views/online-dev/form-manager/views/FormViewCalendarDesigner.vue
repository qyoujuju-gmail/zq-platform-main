<script lang="ts" setup>
import type {
  FormViewCalendarConfig,
  FormViewCalendarStatusOption,
} from './types';

import { computed, ref } from 'vue';

import { $t } from '@vben/locales';

import {
  ElCheckbox,
  ElCheckboxGroup,
  ElForm,
  ElInputNumber,
  ElOption,
  ElRadio,
  ElRadioGroup,
  ElScrollbar,
  ElSelect,
  ElSwitch,
} from 'element-plus';

import { ZqColorPicker } from '#/components/zq-color-picker';
import { ZqTabs, type ZqTabItem } from '@zq/ui';

import ListQueryFieldsConfigPanel from '../modules/ListQueryFieldsConfigPanel.vue';
import GanttStatusFieldConfigPanel from '../modules/GanttStatusFieldConfigPanel.vue';
import ViewFormSettingsPanel from '../modules/ViewFormSettingsPanel.vue';
import {
  createListFilterFieldFromFormField,
  mapFilterFieldsFromData,
} from '../utils/list-query-field-design';
import {
  extractViewFormSettingsFromCalendarConfig,
  mergeCalendarConfigWithViewFormSettings,
} from '../utils/view-form-settings';
import {
  filterCalendarAllDayFields,
  filterCalendarDateFields,
  filterCalendarStatusFields,
  type CalendarFieldOption,
} from '../utils/calendar-field-options';
import {
  createDefaultCalendarViewConfig,
  normalizeCalendarViewConfig,
  type CalendarViewMode,
} from './types';

const props = withDefaults(
  defineProps<{
    embedded?: boolean;
    formFields?: Array<Record<string, any>>;
    modelValue?: FormViewCalendarConfig;
  }>(),
  {
    embedded: false,
    formFields: () => [],
    modelValue: () => createDefaultCalendarViewConfig(),
  },
);

const emit = defineEmits<{
  'update:modelValue': [value: FormViewCalendarConfig];
}>();

const activeLeftTab = ref('query');

const leftTabItems = computed<ZqTabItem[]>(() => [
  { key: 'query', label: $t('form-manager.listDesign.queryTab') },
  {
    key: 'formSettings',
    label: $t('form-manager.views.calendarDesigner.formSettingsTab'),
  },
]);

function patchConfig(patch: Partial<FormViewCalendarConfig>) {
  emit('update:modelValue', {
    ...config.value,
    ...patch,
  });
}

const availableFields = computed<CalendarFieldOption[]>(() =>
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

const config = computed<FormViewCalendarConfig>({
  get: () => {
    const normalized = normalizeCalendarViewConfig(props.modelValue);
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
  get: () => extractViewFormSettingsFromCalendarConfig(config.value),
  set: (value) =>
    patchConfig(mergeCalendarConfigWithViewFormSettings(config.value, value)),
});

const dateFields = computed(() => filterCalendarDateFields(availableFields.value));
const dateFieldOptions = computed(() =>
  dateFields.value.length > 0 ? dateFields.value : availableFields.value,
);
const allDayFields = computed(() =>
  filterCalendarAllDayFields(availableFields.value),
);
const statusFields = computed(() =>
  filterCalendarStatusFields(availableFields.value),
);

const queryFields = computed<any[]>({
  get: () => config.value.searchFields || [],
  set: (value) => patchConfig({ searchFields: value }),
});

function addQueryField(field: CalendarFieldOption) {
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

const isQueryIndeterminate = computed(
  () =>
    selectedQueryFieldKeys.value.length > 0 &&
    selectedQueryFieldKeys.value.length < availableFields.value.length,
);

const viewModeOptions = computed(() => [
  {
    value: 'month' as CalendarViewMode,
    label: $t('form-manager.views.calendarDesigner.modeMonth'),
  },
  {
    value: 'week' as CalendarViewMode,
    label: $t('form-manager.views.calendarDesigner.modeWeek'),
  },
  {
    value: 'day' as CalendarViewMode,
    label: $t('form-manager.views.calendarDesigner.modeDay'),
  },
]);

function patchStatusFieldConfig(update: {
  statusField: string;
  statusOptions: FormViewCalendarStatusOption[];
}) {
  patchConfig({
    statusField: update.statusField,
    statusOptions: update.statusOptions,
  });
}
</script>

<template>
  <div class="dark:bg-background-deep flex h-full min-h-0 w-full overflow-hidden">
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
                :layout-route-only-tip="
                  $t('form-manager.views.calendarDesigner.layoutRouteOnlyTip')
                "
              />
            </div>
          </ElScrollbar>
        </div>
      </div>
    </div>

    <div class="min-h-0 flex-1 overflow-hidden">
      <ElScrollbar class="h-full">
        <div class="px-3">
          <ListQueryFieldsConfigPanel v-model:query-fields="queryFields" />

          <div class="bg-card mt-4 min-h-[420px] rounded-lg shadow-sm">
            <div class="border-border border-b px-4 py-3">
              <h3 class="font-medium">
                {{ $t('form-manager.views.calendarDesigner.configTitle') }}
              </h3>
              <p class="text-muted-foreground mt-1 text-xs">
                {{ $t('form-manager.views.calendarDesigner.tipDesc') }}
              </p>
            </div>

            <div class="p-4">
              <ElForm label-position="top" size="small">
                <section class="bg-muted/30 border-border mb-4 rounded-xl border p-4">
                  <h4 class="mb-3 text-sm font-semibold">
                    {{ $t('form-manager.views.calendarDesigner.fieldMappingTitle') }}
                  </h4>
                  <div class="grid grid-cols-1 gap-4 xl:grid-cols-2">
                    <ElFormItem
                      :label="$t('form-manager.views.calendarDesigner.titleField')"
                      required
                    >
                      <ElSelect
                        :model-value="config.titleField"
                        filterable
                        clearable
                        class="w-full"
                        @update:model-value="
                          patchConfig({ titleField: String($event || '') })
                        "
                      >
                        <ElOption
                          v-for="item in availableFields"
                          :key="item.field"
                          :label="item.label"
                          :value="item.field"
                        />
                      </ElSelect>
                    </ElFormItem>

                    <ElFormItem
                      :label="$t('form-manager.views.calendarDesigner.startField')"
                      required
                    >
                      <ElSelect
                        :model-value="config.startField"
                        filterable
                        clearable
                        class="w-full"
                        @update:model-value="
                          patchConfig({ startField: String($event || '') })
                        "
                      >
                        <ElOption
                          v-for="item in dateFieldOptions"
                          :key="item.field"
                          :label="item.label"
                          :value="item.field"
                        />
                      </ElSelect>
                    </ElFormItem>

                    <ElFormItem
                      :label="$t('form-manager.views.calendarDesigner.endField')"
                    >
                      <ElSelect
                        :model-value="config.endField"
                        filterable
                        clearable
                        class="w-full"
                        @update:model-value="
                          patchConfig({ endField: String($event || '') })
                        "
                      >
                        <ElOption
                          v-for="item in dateFieldOptions"
                          :key="item.field"
                          :label="item.label"
                          :value="item.field"
                        />
                      </ElSelect>
                    </ElFormItem>

                    <ElFormItem
                      :label="$t('form-manager.views.calendarDesigner.allDayField')"
                    >
                      <ElSelect
                        :model-value="config.allDayField"
                        filterable
                        clearable
                        class="w-full"
                        @update:model-value="
                          patchConfig({ allDayField: String($event || '') })
                        "
                      >
                        <ElOption
                          v-for="item in allDayFields"
                          :key="item.field"
                          :label="item.label"
                          :value="item.field"
                        />
                      </ElSelect>
                    </ElFormItem>

                    <ElFormItem
                      :label="$t('form-manager.views.calendarDesigner.descriptionField')"
                    >
                      <ElSelect
                        :model-value="config.descriptionField"
                        filterable
                        clearable
                        class="w-full"
                        @update:model-value="
                          patchConfig({ descriptionField: String($event || '') })
                        "
                      >
                        <ElOption
                          v-for="item in availableFields"
                          :key="item.field"
                          :label="item.label"
                          :value="item.field"
                        />
                      </ElSelect>
                    </ElFormItem>
                  </div>

                  <GanttStatusFieldConfigPanel
                    v-if="config.colorSource !== 'fixed'"
                    class="mt-4"
                    :status-field="config.statusField || ''"
                    :status-options="config.statusOptions || []"
                    :available-fields="statusFields.length > 0 ? statusFields : availableFields"
                    @change="patchStatusFieldConfig"
                  />
                </section>

                <section class="bg-muted/30 border-border rounded-xl border p-4">
                  <h4 class="mb-3 text-sm font-semibold">
                    {{ $t('form-manager.views.calendarDesigner.viewSettingsTitle') }}
                  </h4>
                  <div class="grid grid-cols-1 gap-4 xl:grid-cols-2">
                    <ElFormItem
                      :label="$t('form-manager.views.calendarDesigner.defaultViewMode')"
                    >
                      <ElSelect
                        :model-value="config.defaultViewMode"
                        class="w-full"
                        @update:model-value="
                          patchConfig({
                            defaultViewMode: $event as CalendarViewMode,
                          })
                        "
                      >
                        <ElOption
                          v-for="item in viewModeOptions"
                          :key="item.value"
                          :label="item.label"
                          :value="item.value"
                        />
                      </ElSelect>
                    </ElFormItem>

                    <ElFormItem
                      :label="$t('form-manager.views.calendarDesigner.firstDayOfWeek')"
                    >
                      <ElRadioGroup
                        :model-value="config.firstDayOfWeek"
                        @update:model-value="
                          patchConfig({ firstDayOfWeek: Number($event) as 0 | 1 })
                        "
                      >
                        <ElRadio :value="1">
                          {{ $t('form-manager.views.calendarDesigner.weekStartMonday') }}
                        </ElRadio>
                        <ElRadio :value="0">
                          {{ $t('form-manager.views.calendarDesigner.weekStartSunday') }}
                        </ElRadio>
                      </ElRadioGroup>
                    </ElFormItem>

                    <ElFormItem
                      :label="$t('form-manager.views.calendarDesigner.pageSize')"
                    >
                      <ElInputNumber
                        :model-value="config.pageSize"
                        :min="50"
                        :max="2000"
                        :step="50"
                        class="w-full"
                        @update:model-value="
                          patchConfig({ pageSize: Number($event) || 500 })
                        "
                      />
                    </ElFormItem>

                    <ElFormItem
                      :label="$t('form-manager.views.calendarDesigner.colorSource')"
                    >
                      <ElRadioGroup
                        :model-value="config.colorSource"
                        @update:model-value="
                          patchConfig({
                            colorSource: $event as FormViewCalendarConfig['colorSource'],
                          })
                        "
                      >
                        <ElRadio value="statusField">
                          {{ $t('form-manager.views.calendarDesigner.colorByStatus') }}
                        </ElRadio>
                        <ElRadio value="fixed">
                          {{ $t('form-manager.views.calendarDesigner.colorFixed') }}
                        </ElRadio>
                      </ElRadioGroup>
                    </ElFormItem>

                    <ElFormItem
                      v-if="config.colorSource === 'fixed'"
                      :label="$t('form-manager.views.calendarDesigner.fixedColor')"
                    >
                      <ZqColorPicker
                        :model-value="config.fixedColor || '#409EFF'"
                        @update:model-value="
                          patchConfig({ fixedColor: String($event || '') })
                        "
                      />
                    </ElFormItem>
                  </div>

                  <div class="mt-2 flex flex-col gap-3">
                    <div class="flex items-center justify-between">
                      <span class="text-sm">
                        {{ $t('form-manager.views.calendarDesigner.showEventTime') }}
                      </span>
                      <ElSwitch
                        :model-value="config.showEventTime"
                        @update:model-value="patchConfig({ showEventTime: !!$event })"
                      />
                    </div>
                    <div class="flex items-center justify-between">
                      <span class="text-sm">
                        {{ $t('form-manager.views.calendarDesigner.enableSlotCreate') }}
                      </span>
                      <ElSwitch
                        :model-value="config.enableSlotCreate"
                        @update:model-value="
                          patchConfig({ enableSlotCreate: !!$event })
                        "
                      />
                    </div>
                    <div class="flex items-center justify-between">
                      <span class="text-sm">
                        {{
                          $t('form-manager.views.calendarDesigner.slotCreateIncludesTime')
                        }}
                      </span>
                      <ElSwitch
                        :model-value="config.slotCreateIncludesTime"
                        @update:model-value="
                          patchConfig({ slotCreateIncludesTime: !!$event })
                        "
                      />
                    </div>
                    <div class="flex items-center justify-between">
                      <div>
                        <span class="text-sm">
                          {{
                            $t('form-manager.views.calendarDesigner.enableDragReschedule')
                          }}
                        </span>
                        <p class="text-muted-foreground text-xs">
                          {{ $t('form-manager.views.calendarDesigner.dragPremiumTip') }}
                        </p>
                      </div>
                      <ElSwitch
                        :model-value="config.enableDragReschedule"
                        @update:model-value="
                          patchConfig({ enableDragReschedule: !!$event })
                        "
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
:deep(.el-form-item) {
  margin-bottom: 12px;
}
</style>
