<script lang="ts" setup>
import type {
  FormJsonVisualEditorEmits,
  FormJsonVisualEditorProps,
} from './types';

import { computed, ref } from 'vue';

import { Edit, Eye, FileJson } from '@vben/icons';
import { $t } from '@vben/locales';

import { ElInput } from 'element-plus';

import {
  JsonVisualEditor,
  JsonVisualEditorDialog,
} from '#/components/json-visual-editor';
import { stringifyJson } from '#/components/json-visual-editor/utils';

defineOptions({
  name: 'FormJsonVisualEditor',
});

const props = withDefaults(defineProps<FormJsonVisualEditorProps>(), {
  modelValue: undefined,
  height: 240,
  minHeight: 120,
  defaultMode: 'visual',
  displayMode: 'dialog',
  rootAsObject: true,
  visualMaxHeight: '360px',
  placeholder: '{}',
  readonly: false,
  disabled: false,
  dialogTitle: '',
  dialogWidth: '900px',
});

const emit = defineEmits<FormJsonVisualEditorEmits>();

const dialogVisible = ref(false);

function parseIfString(val: unknown): unknown {
  if (typeof val !== 'string') return val;
  const trimmed = val.trim();
  if (!trimmed) return null;
  try {
    return JSON.parse(trimmed) as unknown;
  } catch {
    return trimmed;
  }
}

/**
 * 仅把空值规范为默认根。
 * 已有数组/原始值原样保留，避免显示成 {} 后一编辑就冲掉真实数据。
 */
function normalizeValue(val: unknown): unknown {
  const parsed = parseIfString(val);
  if (parsed === undefined || parsed === null) {
    return props.rootAsObject ? {} : null;
  }
  return parsed;
}

const innerValue = computed(() => normalizeValue(props.modelValue));

const isDialogMode = computed(() => props.displayMode === 'dialog');

const previewText = computed(() => {
  try {
    return stringifyJson(innerValue.value);
  } catch {
    return String(innerValue.value ?? '');
  }
});

const previewSummary = computed(() => {
  const value = innerValue.value;
  if (value === null) return 'null';
  if (Array.isArray(value)) {
    return $t('form-design.jsonVisualEditor.arrayPreview', [value.length]);
  }
  if (value && typeof value === 'object') {
    return $t('form-design.jsonVisualEditor.objectPreview', [
      Object.keys(value).length,
    ]);
  }
  const text = String(value ?? '');
  return text.length > 48 ? `${text.slice(0, 48)}…` : text;
});

function handleUpdate(value: unknown) {
  emit('update:modelValue', value);
  emit('change', value);
}

function openDialog() {
  if (props.disabled) return;
  dialogVisible.value = true;
}

function handleDialogConfirm(value: unknown) {
  handleUpdate(value);
  emit('blur');
}

function handleDialogCancel() {
  emit('blur');
}
</script>

<template>
  <div class="form-json-visual-editor">
    <!-- 内联模式：直接嵌入编辑器 -->
    <JsonVisualEditor
      v-if="!isDialogMode"
      :model-value="innerValue"
      :height="height"
      :min-height="minHeight"
      :default-mode="defaultMode"
      :root-as-object="rootAsObject"
      :visual-max-height="visualMaxHeight"
      :placeholder="placeholder"
      :readonly="readonly"
      :disabled="disabled"
      @update:model-value="handleUpdate"
      @valid="emit('valid')"
      @invalid="(err) => emit('invalid', err)"
      @blur="emit('blur')"
    />

    <!-- 弹窗模式：输入框样式触发器 -->
    <div
      v-else
      class="form-json-visual-editor__trigger"
      :class="{ 'is-disabled': disabled }"
      @click="openDialog"
    >
      <ElInput
        :model-value="previewSummary"
        :title="previewText"
        :placeholder="$t('form-design.jsonVisualEditor.clickToEdit')"
        :disabled="disabled"
        readonly
        class="form-json-visual-editor__input"
      >
        <template #prefix>
          <FileJson
            class="size-4 text-[var(--el-text-color-secondary)]"
          />
        </template>
        <template #suffix>
          <component
            :is="readonly ? Eye : Edit"
            class="size-4 text-[var(--el-text-color-secondary)]"
          />
        </template>
      </ElInput>
    </div>

    <JsonVisualEditorDialog
      v-if="isDialogMode"
      v-model="dialogVisible"
      :value="innerValue"
      :title="dialogTitle || undefined"
      :width="dialogWidth"
      :height="height"
      :min-height="minHeight"
      :default-mode="defaultMode"
      :readonly="readonly"
      :root-as-object="rootAsObject"
      @confirm="handleDialogConfirm"
      @cancel="handleDialogCancel"
    />
  </div>
</template>

<style scoped>
.form-json-visual-editor {
  width: 100%;
}

.form-json-visual-editor__trigger {
  width: 100%;
  cursor: pointer;
}

.form-json-visual-editor__trigger.is-disabled {
  cursor: not-allowed;
  opacity: 0.65;
  pointer-events: none;
}

.form-json-visual-editor__input :deep(.el-input__wrapper) {
  cursor: pointer;
}

.form-json-visual-editor__input :deep(.el-input__inner) {
  cursor: pointer;
}
</style>
