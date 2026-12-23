<script lang="ts" setup>
import type { FormViewKanbanCardFieldProps } from '#/views/online-dev/form-manager/views/types';

import { computed, watch } from 'vue';

import { GripVertical } from '@vben/icons';
import { $t } from '@vben/locales';

import { ElInput, ElSwitch } from 'element-plus';
import draggable from 'vuedraggable';

import { getDictItemByCodeApi } from '#/api/core/dict';

import ListFieldDisplayPropsPanel from './ListFieldDisplayPropsPanel.vue';
import {
  supportsPerOptionTagConfig,
  type FormFieldLike,
} from '../utils/list-column-field-props';
import {
  ensureGanttLeftPanelFieldPropsMap,
  getGanttLeftPanelColumnLabel,
  resolveGanttLeftPanelFieldProps,
} from '../utils/gantt-left-panel-field-props';
import {
  getGanttLeftPanelBuiltinFieldKeyLabel,
  isGanttLeftPanelBuiltinColumn,
  type GanttLeftPanelBuiltinColumn,
  type GanttLeftPanelBuiltinId,
} from '../utils/gantt-left-panel-columns';

interface FieldDisplayItem {
  enabled: boolean;
  field: string;
}

const props = defineProps<{
  availableFields: FormFieldLike[];
  builtinColumns?: GanttLeftPanelBuiltinColumn[];
  fieldOrder?: string[];
  fieldProps?: Record<string, FormViewKanbanCardFieldProps>;
  fields: string[];
  reservedFields?: string[];
}>();

const emit = defineEmits<{
  change: [
    value: {
      fieldOrder: string[];
      fieldProps: Record<string, FormViewKanbanCardFieldProps>;
      fields: string[];
    },
  ];
}>();

function emitPanelState(partial?: {
  fieldOrder?: string[];
  fieldProps?: Record<string, FormViewKanbanCardFieldProps>;
  fields?: string[];
}) {
  emit('change', {
    fields: partial?.fields ?? props.fields,
    fieldOrder: partial?.fieldOrder ?? resolveFieldOrder(),
    fieldProps: partial?.fieldProps ?? props.fieldProps ?? {},
  });
}

const reservedFieldSet = computed(
  () => new Set((props.reservedFields || []).filter(Boolean)),
);

const candidateFields = computed(() =>
  props.availableFields.filter(
    (item) => item.field && !reservedFieldSet.value.has(item.field),
  ),
);

const builtinColumnMap = computed(
  () =>
    new Map<GanttLeftPanelBuiltinId, GanttLeftPanelBuiltinColumn>(
      (props.builtinColumns || []).map((item) => [item.field, item] as const),
    ),
);

const candidateFieldKeys = computed(() => [
  ...(props.builtinColumns || []).map((item) => item.field),
  ...candidateFields.value.map((item) => item.field),
]);

const hasPanelItems = computed(() => candidateFieldKeys.value.length > 0);

function resolveFieldOrder(): string[] {
  const candidates = candidateFieldKeys.value;
  const stored = (props.fieldOrder || []).filter((field) => candidates.includes(field));
  const order: string[] = [...stored];

  if (order.length === 0) {
    const enabled = props.fields.filter((field) => candidates.includes(field));
    const disabled = candidates.filter((field) => !enabled.includes(field));
    return [...enabled, ...disabled];
  }

  for (const field of candidates) {
    if (!order.includes(field)) order.push(field);
  }
  return order;
}

const displayItems = computed<FieldDisplayItem[]>({
  get() {
    const enabledSet = new Set(props.fields);
    return resolveFieldOrder().map((field) => ({
      field,
      enabled: enabledSet.has(field),
    }));
  },
  set(items) {
    const order = items.map((item) => item.field);
    const enabledFields = items.filter((item) => item.enabled).map((item) => item.field);
    emitPanelState({
      fieldOrder: order,
      fields: enabledFields,
    });
  },
});

function getFieldMeta(field: string): FormFieldLike | undefined {
  return candidateFields.value.find((item) => item.field === field);
}

function isBuiltinField(field: string): boolean {
  return isGanttLeftPanelBuiltinColumn(field);
}

function getFieldLabel(field: string): string {
  if (isGanttLeftPanelBuiltinColumn(field)) {
    return builtinColumnMap.value.get(field)?.label || field;
  }
  return getFieldMeta(field)?.label || field;
}

function getFieldKeyLabel(field: string): string {
  if (isGanttLeftPanelBuiltinColumn(field)) {
    return getGanttLeftPanelBuiltinFieldKeyLabel(field, $t);
  }
  return field;
}

function getColumnLabel(field: string): string {
  return getGanttLeftPanelColumnLabel(
    field,
    getFieldMeta(field),
    props.fieldProps?.[field],
    $t,
  );
}

function patchColumnLabel(field: string, label: string) {
  patchFieldProps(field, {
    ...getFieldProps(field),
    columnLabel: label,
  });
}

function getFieldProps(field: string): FormViewKanbanCardFieldProps {
  if (isBuiltinField(field)) {
    return {
      columnLabel: getColumnLabel(field),
      ...(props.fieldProps?.[field] || {}),
    };
  }
  return resolveGanttLeftPanelFieldProps(
    field,
    getFieldMeta(field),
    props.fieldProps?.[field],
    $t,
  );
}

function patchFieldProps(field: string, value: FormViewKanbanCardFieldProps) {
  const meta = getFieldMeta(field);
  let nextValue = value;

  if (
    value.showAsTag &&
    !value.options?.length &&
    meta &&
    !meta.dictCode
  ) {
    const resolved = resolveGanttLeftPanelFieldProps(
      field,
      meta,
      value,
      $t,
    );
    if (resolved.options?.length) {
      nextValue = {
        ...value,
        options: resolved.options,
      };
    }
  }

  emitPanelState({
    fieldProps: {
      ...(props.fieldProps || {}),
      [field]: nextValue,
    },
  });

  if (nextValue.showAsTag) {
    void loadDictOptionsIfNeeded(field);
  }
}

function toggleFieldEnabled(field: string, enabled: boolean) {
  const order = resolveFieldOrder();
  let nextFields = [...props.fields];

  if (enabled) {
    if (!nextFields.includes(field)) {
      const insertIndex = order.indexOf(field);
      const before = order
        .slice(0, insertIndex)
        .filter((item) => nextFields.includes(item));
      const after = order
        .slice(insertIndex + 1)
        .filter((item) => nextFields.includes(item));
      nextFields = [...before, field, ...after];
    }
    emitPanelState({
      fields: nextFields,
      fieldOrder: order,
      fieldProps: ensureGanttLeftPanelFieldPropsMap(
        nextFields,
        props.availableFields,
        props.fieldProps,
        $t,
      ),
    });
    return;
  }

  nextFields = nextFields.filter((item) => item !== field);
  emitPanelState({
    fields: nextFields,
    fieldOrder: order,
  });
}

async function loadDictOptionsIfNeeded(field: string) {
  const meta = getFieldMeta(field);
  if (!meta?.dictCode) return;
  if (
    !supportsPerOptionTagConfig({
      component: meta.component,
      dataSourceType: meta.dataSourceType,
      dictCode: meta.dictCode,
    })
  ) {
    return;
  }
  const current = props.fieldProps?.[field];
  if (current?.options?.length) return;

  try {
    const items = (await getDictItemByCodeApi(meta.dictCode)) || [];
    const existing = current?.options || [];
    const tagByValue = new Map(
      existing.map((opt) => [String(opt.value), opt.tagType || '']),
    );
    const options = items.map((item: any) => ({
      label: item.label ?? '',
      value: item.value,
      tagType: tagByValue.get(String(item.value)) || '',
    }));
    patchFieldProps(field, {
      ...(current || resolveGanttLeftPanelFieldProps(field, meta, undefined, $t)),
      options,
    });
  } catch (error) {
    console.error('加载字典选项失败:', error);
  }
}

watch(
  () => props.fields,
  (fields) => {
    for (const field of fields) {
      void loadDictOptionsIfNeeded(field);
    }
  },
  { immediate: true },
);
</script>

<template>
  <div class="border-border rounded-lg border px-3 py-3">
    <div class="mb-3">
      <p class="text-sm font-medium">
        {{ $t('form-manager.views.ganttDesigner.leftPanelFields') }}
      </p>
      <p class="text-muted-foreground mt-0.5 text-xs">
        {{ $t('form-manager.views.ganttDesigner.leftPanelFieldsHint') }}
      </p>
    </div>

    <div
      v-if="hasPanelItems"
      class="text-muted-foreground mb-2 flex items-center gap-2 px-2 text-xs"
    >
      <div class="w-8 shrink-0 text-center">
        {{ $t('form-manager.listDesign.sort') }}
      </div>
      <div class="w-12 shrink-0 px-1 text-center">
        {{ $t('form-manager.views.ganttDesigner.leftPanelFieldShow') }}
      </div>
      <div class="w-36 shrink-0 px-2">
        {{ $t('form-manager.listDesign.displayName') }}
      </div>
      <div class="w-28 shrink-0 px-2">
        {{ $t('form-manager.listDesign.fieldKey') }}
      </div>
      <div class="text-muted-foreground/80 min-w-0 flex-1 text-right">
        {{ $t('form-manager.listDesign.fieldProperties') }}
      </div>
    </div>

    <draggable
      v-if="hasPanelItems"
      v-model="displayItems"
      item-key="field"
      handle=".drag-handle"
      animation="200"
      class="flex max-h-[420px] flex-col gap-2 overflow-y-auto pr-1"
    >
      <template #item="{ element }">
        <div
          class="border-border bg-background hover:border-primary rounded-lg border transition-colors"
          :class="element.enabled ? 'border-primary/40' : ''"
        >
          <div class="flex items-start gap-2 px-2 py-2">
            <div class="flex shrink-0 items-center gap-2">
              <div
                class="drag-handle text-muted-foreground hover:text-foreground flex w-8 cursor-move items-center justify-center"
              >
                <GripVertical class="h-4 w-4" />
              </div>

              <div class="flex w-12 justify-center">
                <ElSwitch
                  :model-value="element.enabled"
                  size="small"
                  @update:model-value="toggleFieldEnabled(element.field, !!$event)"
                />
              </div>

              <div class="w-36 px-1">
                <ElInput
                  :model-value="getColumnLabel(element.field)"
                  size="small"
                  class="!w-full"
                  :placeholder="getFieldLabel(element.field)"
                  @update:model-value="patchColumnLabel(element.field, String($event || ''))"
                />
              </div>

              <div
                class="text-muted-foreground w-28 truncate px-1 text-xs"
                :title="getFieldKeyLabel(element.field)"
              >
                {{ getFieldKeyLabel(element.field) }}
              </div>
            </div>

            <div
              v-if="element.enabled && !isBuiltinField(element.field)"
              class="ml-auto min-w-0 flex-1 pl-2"
            >
              <ListFieldDisplayPropsPanel
                embedded
                inline
                :field-meta="getFieldMeta(element.field) || null"
                :field-props="getFieldProps(element.field)"
                @update:field-props="patchFieldProps(element.field, $event)"
              />
            </div>
          </div>
        </div>
      </template>
    </draggable>

    <div
      v-else
      class="text-muted-foreground border-border rounded-lg border border-dashed px-3 py-8 text-center text-xs"
    >
      {{ $t('form-manager.views.ganttDesigner.leftPanelFieldEmpty') }}
    </div>
  </div>
</template>
