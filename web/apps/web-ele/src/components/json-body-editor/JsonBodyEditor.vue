<script lang="ts" setup>
import type {
  JsonBodyEditorEmits,
  JsonBodyEditorProps,
  JsonBodyItem,
  JsonBodyValueType,
} from './types';

import { computed, ref, watch } from 'vue';

import { Code, List, CirclePlus, Trash } from '@vben/icons';
import { $t } from '@vben/locales';

import { ElButton, ElInput, ElOption, ElSelect, ElSwitch } from 'element-plus';

import { JsonCodeEditor } from '#/components/json-code-editor';

defineOptions({
  name: 'JsonBodyEditor',
});

const props = withDefaults(defineProps<JsonBodyEditorProps>(), {
  modelValue: () => ({}),
  height: '200px',
  minHeight: '160px',
  placeholder: '{}',
});

const emit = defineEmits<JsonBodyEditorEmits>();

const editMode = ref<'json' | 'visual'>('visual');
const jsonContent = ref('{}');
const visualItems = ref<JsonBodyItem[]>([]);
const nestedWarning = ref('');

const valueTypeOptions = computed(() => [
  { label: $t('data-source.jsonBodyTypeString'), value: 'string' as const },
  { label: $t('data-source.jsonBodyTypeNumber'), value: 'number' as const },
  { label: $t('data-source.jsonBodyTypeBoolean'), value: 'boolean' as const },
]);

const booleanOptions = computed(() => [
  { label: 'true', value: 'true' },
  { label: 'false', value: 'false' },
]);

function isFlatObject(value: Record<string, any>): boolean {
  if (!value || typeof value !== 'object' || Array.isArray(value)) {
    return false;
  }
  return Object.values(value).every(
    (item) =>
      item === null ||
      ['string', 'number', 'boolean'].includes(typeof item),
  );
}

function objectToItems(value: Record<string, any>): JsonBodyItem[] {
  return Object.entries(value).map(([key, itemValue]) => {
    if (typeof itemValue === 'boolean') {
      return {
        key,
        value: String(itemValue),
        type: 'boolean',
        enabled: true,
      };
    }
    if (typeof itemValue === 'number') {
      return {
        key,
        value: String(itemValue),
        type: 'number',
        enabled: true,
      };
    }
    return {
      key,
      value: itemValue === null ? '' : String(itemValue ?? ''),
      type: 'string',
      enabled: true,
    };
  });
}

function itemsToObject(items: JsonBodyItem[]): Record<string, any> {
  const result: Record<string, any> = {};
  for (const item of items) {
    if (!item.enabled || !item.key.trim()) {
      continue;
    }
    const key = item.key.trim();
    if (item.type === 'number') {
      const parsed = Number(item.value);
      result[key] = Number.isNaN(parsed) ? item.value : parsed;
      continue;
    }
    if (item.type === 'boolean') {
      result[key] = item.value === 'true';
      continue;
    }
    result[key] = item.value;
  }
  return result;
}

function emitObject(value: Record<string, any>) {
  emit('update:modelValue', value);
  emit('change', value);
}

function isSameObject(
  left: Record<string, any>,
  right: Record<string, any>,
): boolean {
  return JSON.stringify(left) === JSON.stringify(right);
}

function normalizeObject(value: Record<string, any> | undefined) {
  return value && typeof value === 'object' && !Array.isArray(value) ? value : {};
}

function syncJsonFromObject(value: Record<string, any>) {
  jsonContent.value = JSON.stringify(value || {}, null, 2);
}

function syncVisualFromObject(value: Record<string, any>) {
  if (!value || typeof value !== 'object' || Array.isArray(value)) {
    visualItems.value = [];
    nestedWarning.value = '';
    return;
  }
  if (!isFlatObject(value)) {
    visualItems.value = [];
    nestedWarning.value = $t('data-source.bodyJsonNestedHint');
    editMode.value = 'json';
    return;
  }
  nestedWarning.value = '';
  visualItems.value = objectToItems(value);
  if (visualItems.value.length === 0 && editMode.value === 'visual') {
    visualItems.value = [];
  }
}

function syncFromModel(value: Record<string, any> | undefined) {
  const objectValue =
    value && typeof value === 'object' && !Array.isArray(value) ? value : {};
  syncJsonFromObject(objectValue);
  syncVisualFromObject(objectValue);
}

function syncJsonToObject(): Record<string, any> | null {
  try {
    const parsed = JSON.parse(jsonContent.value || '{}');
    if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
      return null;
    }
    return parsed as Record<string, any>;
  } catch {
    return null;
  }
}

function switchEditMode(mode: 'json' | 'visual') {
  if (mode === editMode.value) {
    return;
  }

  if (mode === 'json') {
    if (editMode.value === 'visual') {
      emitObject(itemsToObject(visualItems.value));
      syncJsonFromObject(itemsToObject(visualItems.value));
    }
    editMode.value = 'json';
    return;
  }

  const parsed = syncJsonToObject();
  if (!parsed) {
    nestedWarning.value = $t('data-source.bodyJsonInvalidHint');
    return;
  }
  if (!isFlatObject(parsed)) {
    nestedWarning.value = $t('data-source.bodyJsonNestedHint');
    return;
  }

  nestedWarning.value = '';
  visualItems.value = objectToItems(parsed);
  emitObject(parsed);
  editMode.value = 'visual';
}

function addVisualItem() {
  visualItems.value.push({
    key: '',
    value: '',
    type: 'string',
    enabled: true,
  });
}

function removeVisualItem(index: number) {
  visualItems.value.splice(index, 1);
  emitObject(itemsToObject(visualItems.value));
}

function handleVisualItemTypeChange(item: JsonBodyItem, type: JsonBodyValueType) {
  item.type = type;
  if (type === 'boolean' && !['true', 'false'].includes(item.value)) {
    item.value = 'true';
  }
  if (type === 'number' && item.value && Number.isNaN(Number(item.value))) {
    item.value = '0';
  }
  emitObject(itemsToObject(visualItems.value));
}

watch(
  () => props.modelValue,
  (value) => {
    const normalized = normalizeObject(value);
    if (
      editMode.value === 'visual' &&
      isSameObject(itemsToObject(visualItems.value), normalized)
    ) {
      return;
    }
    if (editMode.value === 'json') {
      const parsed = syncJsonToObject();
      if (parsed && isSameObject(parsed, normalized)) {
        return;
      }
    }
    syncFromModel(normalized);
  },
  { deep: true, immediate: true },
);

watch(
  visualItems,
  () => {
    if (editMode.value !== 'visual') {
      return;
    }
    emitObject(itemsToObject(visualItems.value));
  },
  { deep: true },
);

watch(jsonContent, () => {
  if (editMode.value !== 'json') {
    return;
  }
  const parsed = syncJsonToObject();
  if (parsed) {
    nestedWarning.value = '';
    emitObject(parsed);
  }
});
</script>

<template>
  <div class="json-body-editor">
    <div class="json-body-editor__toolbar">
      <div class="flex items-center gap-2">
        <button
          type="button"
          class="json-body-editor__mode-btn"
          :class="{ 'is-active': editMode === 'visual' }"
          @click="switchEditMode('visual')"
        >
          <List class="size-4" />
          {{ $t('data-source.bodyJsonVisual') }}
        </button>
        <button
          type="button"
          class="json-body-editor__mode-btn"
          :class="{ 'is-active': editMode === 'json' }"
          @click="switchEditMode('json')"
        >
          <Code class="size-4" />
          JSON
        </button>
      </div>
      <ElButton
        v-if="editMode === 'visual'"
        type="primary"
        link
        :icon="CirclePlus"
        @click="addVisualItem"
      >
        {{ $t('data-source.addFormField') }}
      </ElButton>
    </div>

    <div v-if="nestedWarning" class="json-body-editor__warning">
      {{ nestedWarning }}
    </div>

    <div v-if="editMode === 'json'" class="json-body-editor__panel">
      <JsonCodeEditor
        v-model="jsonContent"
        mode="json"
        :height="height"
        :min-height="minHeight"
        :placeholder="placeholder"
      />
    </div>

    <div v-else class="json-body-editor__panel">
      <div class="kv-list">
        <div class="kv-list__header">
          <span class="kv-list__col kv-list__col--switch"></span>
          <span class="kv-list__col kv-list__col--key">{{
            $t('data-source.paramName')
          }}</span>
          <span class="kv-list__col kv-list__col--type">{{
            $t('data-source.jsonBodyValueType')
          }}</span>
          <span class="kv-list__col kv-list__col--value">{{
            $t('data-source.paramValue')
          }}</span>
          <span class="kv-list__col kv-list__col--action"></span>
        </div>
        <div
          v-for="(item, index) in visualItems"
          :key="index"
          class="kv-list__row"
          :class="{ 'kv-list__row--disabled': !item.enabled }"
        >
          <span class="kv-list__col kv-list__col--switch">
            <ElSwitch v-model="item.enabled" size="small" />
          </span>
          <span class="kv-list__col kv-list__col--key">
            <ElInput v-model="item.key" placeholder="key" size="small" />
          </span>
          <span class="kv-list__col kv-list__col--type">
            <ElSelect
              :model-value="item.type"
              size="small"
              @change="(val: JsonBodyValueType) => handleVisualItemTypeChange(item, val)"
            >
              <ElOption
                v-for="opt in valueTypeOptions"
                :key="opt.value"
                :label="opt.label"
                :value="opt.value"
              />
            </ElSelect>
          </span>
          <span class="kv-list__col kv-list__col--value">
            <ElSelect
              v-if="item.type === 'boolean'"
              v-model="item.value"
              size="small"
            >
              <ElOption
                v-for="opt in booleanOptions"
                :key="opt.value"
                :label="opt.label"
                :value="opt.value"
              />
            </ElSelect>
            <ElInput
              v-else
              v-model="item.value"
              :placeholder="item.type === 'number' ? '0' : 'value'"
              size="small"
            />
          </span>
          <span class="kv-list__col kv-list__col--action">
            <ElButton
              type="danger"
              :icon="Trash"
              size="small"
              circle
              @click="removeVisualItem(index)"
            />
          </span>
        </div>
        <div v-if="visualItems.length === 0" class="kv-list__empty">
          {{ $t('data-source.noFormFields') }}
        </div>
      </div>
    </div>

    <div v-if="hint" class="text-muted-foreground mt-1 text-xs">
      {{ hint }}
    </div>
  </div>
</template>

<style scoped>
.json-body-editor {
  width: 100%;
}

.json-body-editor__toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
}

.json-body-editor__mode-btn {
  display: inline-flex;
  gap: 4px;
  align-items: center;
  padding: 4px 8px;
  font-size: 13px;
  color: hsl(var(--muted-foreground));
  border-radius: 4px;
}

.json-body-editor__mode-btn:hover {
  background: hsl(var(--muted) / 50%);
}

.json-body-editor__mode-btn.is-active {
  color: hsl(var(--primary));
  background: hsl(var(--primary) / 10%);
}

.json-body-editor__warning {
  margin-bottom: 8px;
  font-size: 12px;
  color: hsl(var(--destructive));
}

.kv-list {
  overflow: hidden;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 6px;
}

.kv-list__header {
  display: flex;
  gap: 8px;
  align-items: center;
  padding: 6px 12px;
  font-size: 12px;
  font-weight: 500;
  color: var(--el-text-color-secondary);
  background-color: var(--el-fill-color-lighter);
  border-bottom: 1px solid var(--el-border-color-lighter);
}

.kv-list__row {
  display: flex;
  gap: 8px;
  align-items: center;
  padding: 6px 12px;
}

.kv-list__row:not(:last-child) {
  border-bottom: 1px solid var(--el-border-color-extra-light);
}

.kv-list__row--disabled {
  opacity: 0.5;
}

.kv-list__col {
  display: flex;
  align-items: center;
}

.kv-list__col--switch {
  flex: 0 0 40px;
  justify-content: center;
}

.kv-list__col--key {
  flex: 1;
  min-width: 0;
}

.kv-list__col--type {
  flex: 0 0 100px;
}

.kv-list__col--value {
  flex: 1.2;
  min-width: 0;
}

.kv-list__col--action {
  flex: 0 0 32px;
  justify-content: center;
}

.kv-list__empty {
  padding: 16px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
  text-align: center;
}
</style>
