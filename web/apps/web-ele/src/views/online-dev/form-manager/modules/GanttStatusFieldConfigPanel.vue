<script lang="ts" setup>
import type {
  FormViewGanttStatusOption,
} from '#/views/online-dev/form-manager/views/types';

import { computed, watch } from 'vue';

import { RefreshCw } from '@vben/icons';
import { $t } from '@vben/locales';

import { ElButton, ElOption, ElSelect, ElTag } from 'element-plus';

import { ZqColorPicker } from '#/components/zq-color-picker';

import { getDictItemByCodeApi } from '#/api/core/dict';

import {
  buildStatusOptionsFromField,
  buildStatusOptionsFromFieldOptions,
  mergeStatusOptions,
} from '../utils/gantt-status-options';
import type { GanttFieldOption } from '../utils/gantt-field-options';
import { supportsPerOptionTagConfig, type FormFieldLike } from '../utils/list-column-field-props';

const props = defineProps<{
  availableFields: GanttFieldOption[];
  statusField?: string;
  statusOptions?: FormViewGanttStatusOption[];
}>();

const emit = defineEmits<{
  change: [
    value: {
      statusField: string;
      statusOptions: FormViewGanttStatusOption[];
    },
  ];
}>();

const selectedFieldMeta = computed(() =>
  props.availableFields.find((item) => item.field === props.statusField),
);

const hasFieldOptions = computed(() => (props.statusOptions || []).length > 0);

function emitChange(partial?: {
  statusField?: string;
  statusOptions?: FormViewGanttStatusOption[];
}) {
  emit('change', {
    statusField: partial?.statusField ?? props.statusField ?? '',
    statusOptions: partial?.statusOptions ?? props.statusOptions ?? [],
  });
}

function handleStatusFieldChange(value: unknown) {
  const statusField = String(value || '');
  if (!statusField) {
    emitChange({ statusField: '', statusOptions: [] });
    return;
  }
  const field = props.availableFields.find((item) => item.field === statusField);
  const statusOptions = buildStatusOptionsFromField(
    field as FormFieldLike,
    [],
    $t,
  );
  emitChange({ statusField, statusOptions });
}

function patchStatusOption(
  index: number,
  partial: Partial<FormViewGanttStatusOption>,
) {
  const next = [...(props.statusOptions || [])];
  const current = next[index];
  if (!current) return;
  next[index] = { ...current, ...partial };
  emitChange({ statusOptions: next });
}

function importOptionsFromField() {
  const field = selectedFieldMeta.value;
  if (!field) return;
  const imported = buildStatusOptionsFromField(
    field as FormFieldLike,
    props.statusOptions || [],
    $t,
  );
  emitChange({
    statusOptions: mergeStatusOptions(imported, props.statusOptions || []),
  });
}

async function loadDictOptionsIfNeeded() {
  const field = selectedFieldMeta.value;
  if (!field?.dictCode || !props.statusField) return;
  if (
    !supportsPerOptionTagConfig({
      component: field.component,
      dataSourceType: field.dataSourceType,
      dictCode: field.dictCode,
    })
  ) {
    return;
  }
  if ((props.statusOptions || []).length > 0) return;
  try {
    const items = (await getDictItemByCodeApi(field.dictCode)) || [];
    const statusOptions = buildStatusOptionsFromFieldOptions(items, []);
    emitChange({ statusOptions });
  } catch (error) {
    console.error('加载字典选项失败:', error);
  }
}

watch(
  () =>
    [
      props.statusField,
      selectedFieldMeta.value,
      (props.statusOptions || []).length,
    ] as const,
  () => {
    if (!props.statusField) return;
    if ((props.statusOptions || []).length > 0) return;
    void loadDictOptionsIfNeeded();
    if (selectedFieldMeta.value?.options?.length) {
      importOptionsFromField();
    }
  },
  { immediate: true },
);

watch(
  () => [props.statusField, selectedFieldMeta.value?.dictCode] as const,
  () => {
    if ((props.statusOptions || []).length > 0) return;
    void loadDictOptionsIfNeeded();
  },
);
</script>

<template>
  <div class="border-border flex h-full min-h-0 min-w-0 flex-col rounded-lg border px-3 py-2.5">
    <div class="space-y-2">
      <div>
        <p class="text-sm font-medium">
          {{ $t('form-manager.views.ganttDesigner.statusField') }}
        </p>
        <p class="text-muted-foreground mt-0.5 text-xs leading-relaxed">
          {{ $t('form-manager.views.ganttDesigner.statusFieldHint') }}
        </p>
      </div>
      <ElSelect
        :model-value="statusField || ''"
        class="w-full max-w-[168px]"
        size="small"
        filterable
        clearable
        :placeholder="$t('form-manager.views.ganttDesigner.optionalPlaceholder')"
        @update:model-value="handleStatusFieldChange($event)"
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
      v-if="statusField && hasFieldOptions"
      class="border-border mt-3 flex min-h-0 flex-1 flex-col border-t pt-3"
    >
      <div class="mb-2 flex flex-wrap items-center justify-between gap-2">
        <span class="text-muted-foreground text-xs">
          {{ $t('form-manager.views.ganttDesigner.statusOptionColors') }}
        </span>
        <ElButton
          size="small"
          :icon="RefreshCw"
          @click="importOptionsFromField"
        >
          {{ $t('form-manager.views.ganttDesigner.resetStatusOptions') }}
        </ElButton>
      </div>

      <div class="flex min-h-56 flex-1 flex-col gap-2 overflow-y-auto pr-1">
        <div
          v-for="(option, index) in statusOptions"
          :key="`${option.value}-${index}`"
          class="border-border bg-background flex min-h-9 items-center gap-2 rounded-md border px-2 py-2"
        >
          <ZqColorPicker
            :model-value="option.color || ''"
            show-alpha
            class="shrink-0"
            @update:model-value="
              patchStatusOption(index, { color: String($event || '') })
            "
          />
          <ElTag size="small" effect="plain" class="max-w-[120px] truncate">
            {{ option.label || option.value }}
          </ElTag>
          <span
            class="text-muted-foreground min-w-0 flex-1 truncate text-xs"
            :title="option.value"
          >
            {{ option.value }}
          </span>
        </div>
      </div>
    </div>

    <div
      v-else-if="statusField"
      class="text-muted-foreground mt-3 border-t border-dashed pt-3 text-xs"
    >
      {{ $t('form-manager.views.ganttDesigner.statusOptionsEmpty') }}
    </div>
  </div>
</template>
