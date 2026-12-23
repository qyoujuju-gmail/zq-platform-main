<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue';

import { BookOpen, PanelLeft, PanelRight } from '@vben/icons';
import { $t } from '@vben/locales';

import { ReadingLamp, RefreshRight } from '@element-plus/icons-vue';
import {
  ElButton,
  ElDialog,
  ElIcon,
  ElTooltip,
} from 'element-plus';

import { CodeEditor, CodeEditorToolbar } from '../../zq-form/code-editor';
import type { CodeEditorExpose } from '../../zq-form/code-editor/types';
import ScriptEditorThreeColumnLayout from './ScriptEditorThreeColumnLayout.vue';
import './js-script-editor-shell.css';

export interface JsScriptToolbarFeatures {
  fdFieldDocs?: boolean;
  formPreview?: boolean;
  pagePreview?: boolean;
  refreshPreview?: boolean;
}

const props = withDefaults(
  defineProps<{
    title: string;
    modelValue: string;
    language?: 'html' | 'javascript';
    placeholder?: string;
    toolbarFeatures?: JsScriptToolbarFeatures;
    canOpenFormPreview?: boolean;
    copyEmptyKey?: string;
    copySuccessKey?: string;
    copyFailedKey?: string;
    clearConfirmKey?: string;
    lineNumbers?: boolean;
    lineWrapping?: boolean;
    foldGutter?: boolean;
    highlightActiveLine?: boolean;
  }>(),
  {
    language: 'javascript',
    toolbarFeatures: () => ({}),
    canOpenFormPreview: false,
    copyEmptyKey: 'form-design.jsScriptEditor.copyEmpty',
    copySuccessKey: 'form-design.jsScriptEditor.copySuccess',
    copyFailedKey: 'form-design.jsScriptEditor.copyFailed',
    clearConfirmKey: 'form-design.jsScriptEditor.clearConfirm',
    lineNumbers: undefined,
    lineWrapping: undefined,
    foldGutter: undefined,
    highlightActiveLine: undefined,
  },
);

const emit = defineEmits<{
  'update:modelValue': [value: string];
  confirm: [];
  cancel: [];
  opened: [];
  closed: [];
  resize: [];
  'fd-field-docs': [];
  'form-preview': [];
  'page-preview': [];
  'refresh-preview': [];
}>();

const visible = ref(false);
const localCode = ref('');
const openedCode = ref('');
const leftCollapsed = ref(false);
const rightCollapsed = ref(false);
const leftWidth = ref(320);
const rightWidth = ref(360);
const codeEditorRef = ref<CodeEditorExpose | null>(null);
const codeEditorToolbarRef = ref<InstanceType<typeof CodeEditorToolbar> | null>(
  null,
);

const showFdFieldDocs = computed(() => !!props.toolbarFeatures.fdFieldDocs);
const showFormPreview = computed(() => !!props.toolbarFeatures.formPreview);
const showPagePreview = computed(() => !!props.toolbarFeatures.pagePreview);
const showRefreshPreview = computed(() => !!props.toolbarFeatures.refreshPreview);

const editorLineNumbers = computed(() =>
  props.lineNumbers ?? props.language !== 'javascript',
);
const editorLineWrapping = computed(() =>
  props.lineWrapping ?? props.language === 'javascript',
);
const editorFoldGutter = computed(() =>
  props.foldGutter ?? props.language !== 'javascript',
);
const editorHighlightActiveLine = computed(() =>
  props.highlightActiveLine ?? props.language !== 'javascript',
);

watch(
  () => props.modelValue,
  (val) => {
    if (visible.value) {
      localCode.value = val ?? '';
    }
  },
);

watch(localCode, (val) => {
  emit('update:modelValue', val);
});

function open(initialCode?: string) {
  const code = initialCode ?? props.modelValue ?? '';
  openedCode.value = code;
  localCode.value = code;
  leftCollapsed.value = false;
  rightCollapsed.value = false;
  codeEditorToolbarRef.value?.resetHistoryState();
  visible.value = true;
  nextTick(() => {
    codeEditorRef.value?.refreshLayout();
  });
}

function handleConfirm() {
  emit('update:modelValue', localCode.value);
  emit('confirm');
  visible.value = false;
}

function handleCancel() {
  localCode.value = openedCode.value;
  emit('cancel');
  visible.value = false;
}

function handleDialogClosed() {
  emit('closed');
}

function handleDialogOpened() {
  nextTick(() => {
    codeEditorRef.value?.refreshLayout();
  });
  emit('opened');
}

function handleHistoryChange(state: { canRedo: boolean; canUndo: boolean }) {
  codeEditorToolbarRef.value?.handleHistoryChange(state);
}

function handleClearCode() {
  localCode.value = '';
}

function handleEditorResize() {
  codeEditorRef.value?.refreshLayout();
  emit('resize');
}

function setCode(code: string) {
  localCode.value = code;
}

defineExpose({
  open,
  setCode,
  codeEditorRef,
  leftCollapsed,
  rightCollapsed,
});
</script>

<template>
  <ElDialog
    v-model="visible"
    fullscreen
    :show-close="false"
    :close-on-click-modal="false"
    destroy-on-close
    append-to-body
    class="js-script-editor-dialog"
    header-class="!hidden"
    body-class="js-script-editor-dialog__body"
    @closed="handleDialogClosed"
    @opened="handleDialogOpened"
  >
    <div
      class="js-script-editor-dialog__shell bg-background-deep flex min-h-0 flex-1 flex-col gap-3 overflow-hidden p-3"
    >
      <div
        class="bg-background flex h-14 shrink-0 items-center justify-between rounded-lg px-6 shadow-sm"
      >
        <span
          class="truncate text-base font-medium text-[var(--el-text-color-primary)]"
        >
          {{ title }}
        </span>
        <div class="flex shrink-0 items-center gap-2">
          <ElButton @click="handleCancel">
            {{ $t('common.cancel') }}
          </ElButton>
          <ElButton type="primary" @click="handleConfirm">
            {{ $t('common.confirm') }}
          </ElButton>
        </div>
      </div>

      <div class="js-script-editor-dialog__content min-h-0 flex-1 overflow-hidden">
        <ScriptEditorThreeColumnLayout
          v-model:left-collapsed="leftCollapsed"
          v-model:right-collapsed="rightCollapsed"
          v-model:left-width="leftWidth"
          v-model:right-width="rightWidth"
          class="h-full min-h-0 w-full"
          @resize="handleEditorResize"
        >
          <template #left>
            <slot name="left" />
          </template>

          <template #center>
            <div class="flex h-full min-h-0 flex-col overflow-hidden">
              <div
                class="bg-background mx-2 flex flex-shrink-0 items-center gap-1 rounded-lg px-2 py-1"
              >
                <ElTooltip
                  :content="
                    leftCollapsed
                      ? $t('form-design.jsScriptEditor.expandHelpPanel')
                      : $t('form-design.jsScriptEditor.collapseHelpPanel')
                  "
                  placement="bottom"
                >
                  <ElButton
                    size="small"
                    link
                    @click="leftCollapsed = !leftCollapsed"
                  >
                    <PanelLeft
                      class="h-4 w-4 transition-transform duration-300"
                      :class="leftCollapsed ? 'rotate-180' : ''"
                    />
                  </ElButton>
                </ElTooltip>

                <ElTooltip
                  v-if="showFdFieldDocs"
                  :content="$t('form-design.customBlock.unifiedEditor.fdFieldDocs.openDrawer')"
                  placement="bottom"
                >
                  <ElButton size="small" link @click="emit('fd-field-docs')">
                    <BookOpen class="h-4 w-4" />
                  </ElButton>
                </ElTooltip>

                <slot name="toolbar-extra" />

                <CodeEditorToolbar
                  ref="codeEditorToolbarRef"
                  :editor-ref="codeEditorRef"
                  :code="localCode"
                  :copy-empty-key="copyEmptyKey"
                  :copy-success-key="copySuccessKey"
                  :copy-failed-key="copyFailedKey"
                  :clear-confirm-key="clearConfirmKey"
                  @clear="handleClearCode"
                />

                <div class="min-w-0 flex-1" />

                <ElTooltip
                  v-if="showPagePreview"
                  :content="$t('page-manager.customPage.openPreview')"
                  placement="bottom"
                >
                  <ElButton
                    size="small"
                    link
                    :disabled="!canOpenFormPreview"
                    @click="emit('page-preview')"
                  >
                    <ElIcon :size="16"><ReadingLamp /></ElIcon>
                  </ElButton>
                </ElTooltip>

                <ElTooltip
                  v-if="showFormPreview"
                  :content="$t('form-design.customBlock.unifiedEditor.openFormPreview')"
                  placement="bottom"
                >
                  <ElButton
                    size="small"
                    link
                    :disabled="!canOpenFormPreview"
                    @click="emit('form-preview')"
                  >
                    <ElIcon :size="16"><ReadingLamp /></ElIcon>
                  </ElButton>
                </ElTooltip>

                <ElTooltip
                  v-if="showRefreshPreview"
                  :content="$t('form-design.customBlock.unifiedEditor.refreshPreview')"
                  placement="bottom"
                >
                  <ElButton
                    size="small"
                    link
                    :disabled="!canOpenFormPreview"
                    @click="emit('refresh-preview')"
                  >
                    <ElIcon :size="16"><RefreshRight /></ElIcon>
                  </ElButton>
                </ElTooltip>

                <ElTooltip
                  :content="
                    rightCollapsed
                      ? $t('form-design.jsScriptEditor.expandAiPanel')
                      : $t('form-design.jsScriptEditor.collapseAiPanel')
                  "
                  placement="bottom"
                >
                  <ElButton
                    size="small"
                    link
                    @click="rightCollapsed = !rightCollapsed"
                  >
                    <PanelRight
                      class="h-4 w-4 transition-transform duration-300"
                      :class="rightCollapsed ? '' : 'rotate-180'"
                    />
                  </ElButton>
                </ElTooltip>
              </div>

              <div class="min-h-0 flex-1 overflow-hidden px-2 pt-2">
                <CodeEditor
                  ref="codeEditorRef"
                  v-model="localCode"
                  :language="language"
                  height="100%"
                  class="h-full min-h-0"
                  :placeholder="placeholder"
                  :line-numbers="editorLineNumbers"
                  :line-wrapping="editorLineWrapping"
                  :fold-gutter="editorFoldGutter"
                  :highlight-active-line="editorHighlightActiveLine"
                  @history-change="handleHistoryChange"
                />
              </div>
            </div>
          </template>

          <template #right>
            <slot name="right" />
          </template>
        </ScriptEditorThreeColumnLayout>
      </div>
    </div>
  </ElDialog>
</template>
