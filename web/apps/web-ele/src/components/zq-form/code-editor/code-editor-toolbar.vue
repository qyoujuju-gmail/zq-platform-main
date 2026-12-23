<script setup lang="ts">
import type { CodeEditorExpose } from './types';

import { computed, ref } from 'vue';

import { $t } from '@vben/locales';

import {
  Back,
  CopyDocument,
  Delete,
  Right,
} from '@element-plus/icons-vue';
import {
  ElButton,
  ElDivider,
  ElIcon,
  ElMessage,
  ElMessageBox,
  ElTooltip,
} from 'element-plus';

const props = withDefaults(
  defineProps<{
    editorRef?: CodeEditorExpose | null;
    code?: string;
    showLeadingDivider?: boolean;
    showUndoRedo?: boolean;
    showCopyClear?: boolean;
    copyEmptyKey?: string;
    copySuccessKey?: string;
    copyFailedKey?: string;
    clearConfirmKey?: string;
  }>(),
  {
    editorRef: null,
    code: '',
    showLeadingDivider: true,
    showUndoRedo: true,
    showCopyClear: true,
    copyEmptyKey: 'form-design.jsScriptEditor.copyEmpty',
    copySuccessKey: 'form-design.jsScriptEditor.copySuccess',
    copyFailedKey: 'form-design.jsScriptEditor.copyFailed',
    clearConfirmKey: 'form-design.jsScriptEditor.clearConfirm',
  },
);

const emit = defineEmits<{
  clear: [];
}>();

const canUndo = ref(false);
const canRedo = ref(false);

const hasCode = computed(() => {
  const text = props.code || props.editorRef?.getValue?.() || '';
  return !!text.trim();
});

function handleHistoryChange(state: { canRedo: boolean; canUndo: boolean }) {
  canUndo.value = state.canUndo;
  canRedo.value = state.canRedo;
}

function resetHistoryState() {
  canUndo.value = false;
  canRedo.value = false;
}

function handleUndo() {
  props.editorRef?.undo();
  props.editorRef?.focus();
}

function handleRedo() {
  props.editorRef?.redo();
  props.editorRef?.focus();
}

async function handleCopyAll() {
  const text = props.code || props.editorRef?.getValue?.() || '';
  if (!text.trim()) {
    ElMessage.warning($t(props.copyEmptyKey));
    return;
  }
  try {
    await navigator.clipboard.writeText(text);
    ElMessage.success($t(props.copySuccessKey));
  } catch {
    ElMessage.error($t(props.copyFailedKey));
  }
}

async function handleClear() {
  if (!hasCode.value) return;
  try {
    await ElMessageBox.confirm(
      $t(props.clearConfirmKey),
      $t('common.tips'),
      { type: 'warning' },
    );
    emit('clear');
    props.editorRef?.focus();
  } catch {
    // cancelled
  }
}

defineExpose({
  handleHistoryChange,
  resetHistoryState,
});
</script>

<template>
  <ElDivider
    v-if="showLeadingDivider && (showUndoRedo || showCopyClear)"
    direction="vertical"
    class="!mx-1 !h-4"
  />

  <template v-if="showUndoRedo">
    <ElTooltip :content="$t('form-design.undo')" placement="bottom">
      <ElButton
        size="small"
        link
        :disabled="!canUndo"
        @click="handleUndo"
      >
        <ElIcon :size="16"><Back /></ElIcon>
      </ElButton>
    </ElTooltip>
    <ElTooltip :content="$t('form-design.redo')" placement="bottom">
      <ElButton
        size="small"
        link
        :disabled="!canRedo"
        @click="handleRedo"
      >
        <ElIcon :size="16"><Right /></ElIcon>
      </ElButton>
    </ElTooltip>
  </template>

  <template v-if="showCopyClear">
    <ElDivider
      v-if="showUndoRedo"
      direction="vertical"
      class="!mx-1 !h-4"
    />

    <ElTooltip
      :content="$t('form-design.jsScriptEditor.copyAll')"
      placement="bottom"
    >
      <ElButton
        size="small"
        link
        :disabled="!hasCode"
        @click="handleCopyAll"
      >
        <ElIcon :size="16"><CopyDocument /></ElIcon>
      </ElButton>
    </ElTooltip>
    <ElTooltip
      :content="$t('form-design.jsScriptEditor.clearCode')"
      placement="bottom"
    >
      <ElButton
        size="small"
        link
        :disabled="!hasCode"
        @click="handleClear"
      >
        <ElIcon :size="16"><Delete /></ElIcon>
      </ElButton>
    </ElTooltip>
  </template>
</template>
