<script setup lang="ts">
import type { CodeEditorExpose } from '#/components/zq-form/code-editor/types';
import type { CodeInputItem } from '../types/codeEditor';

import { computed, nextTick, ref } from 'vue';

import { PanelLeft, PanelRight, Play } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElDivider,
  ElSplitter,
  ElSplitterPanel,
  ElTooltip,
} from 'element-plus';

import ScriptEditorThreeColumnLayout from '#/components/form-design/components/ScriptEditorThreeColumnLayout.vue';
import '#/components/form-design/components/js-script-editor-shell.css';
import { CodeEditor, CodeEditorToolbar } from '#/components/zq-form/code-editor';

import CodeNodeHelpPanel from './CodeNodeHelpPanel.vue';
import CodeScriptAIPanel from './CodeScriptAIPanel.vue';

const props = defineProps<{
  codeContent: string;
  inputs: CodeInputItem[];
  outputVariable: string;
  timeout: number;
  nodeId: string;
  testLoading?: boolean;
}>();

const emit = defineEmits<{
  'update:codeContent': [value: string];
  'quick-test': [];
  'resize-config': [];
}>();

const localCode = computed({
  get: () => props.codeContent,
  set: (value: string) => emit('update:codeContent', value),
});

const leftCollapsed = ref(false);
const rightCollapsed = ref(false);
const leftWidth = ref(280);
const rightWidth = ref(360);
const codeEditorRef = ref<CodeEditorExpose | null>(null);
const codeEditorToolbarRef = ref<InstanceType<typeof CodeEditorToolbar> | null>(
  null,
);
const aiPanelRef = ref<InstanceType<typeof CodeScriptAIPanel> | null>(null);

function handleEditorResize() {
  nextTick(() => {
    codeEditorRef.value?.refreshLayout();
  });
}

function handleConfigResize() {
  handleEditorResize();
  emit('resize-config');
}

function insertAtCursor(text: string) {
  const view = codeEditorRef.value?.getView();
  if (view) {
    const { from, to } = view.state.selection.main;
    view.dispatch({
      changes: { from, to, insert: text },
      selection: { anchor: from + text.length },
    });
    view.focus();
    return;
  }
  localCode.value = `${localCode.value}${localCode.value ? '\n' : ''}${text}`;
}

function handleApplyDemo(code: string, mode: 'append' | 'replace') {
  if (mode === 'replace') {
    localCode.value = code;
  } else {
    insertAtCursor(`${localCode.value ? '\n\n' : ''}${code}`);
  }
  nextTick(() => codeEditorRef.value?.refreshLayout());
}

function handleApplyCode(code: string) {
  localCode.value = code;
  nextTick(() => codeEditorRef.value?.refreshLayout());
}

function handleHistoryChange(state: { canRedo: boolean; canUndo: boolean }) {
  codeEditorToolbarRef.value?.handleHistoryChange(state);
}

function handleClearCode() {
  localCode.value = '';
}

function resetAiChat() {
  aiPanelRef.value?.resetChat();
}

defineExpose({
  resetAiChat,
  refreshEditorLayout: () => codeEditorRef.value?.refreshLayout(),
  insertAtCursor,
});
</script>

<template>
  <div class="flex h-full min-h-0 w-full flex-col overflow-hidden">
    <ScriptEditorThreeColumnLayout
      v-model:left-collapsed="leftCollapsed"
      v-model:right-collapsed="rightCollapsed"
      v-model:left-width="leftWidth"
      v-model:right-width="rightWidth"
      class="h-full min-h-0 w-full"
      @resize="handleEditorResize"
    >
      <template #left>
        <CodeNodeHelpPanel
          class="h-full"
          :node-id="nodeId"
          :inputs="inputs"
          @insert="insertAtCursor"
          @apply-demo="handleApplyDemo"
        />
      </template>

      <template #center>
        <div class="flex h-full min-h-0 flex-col overflow-hidden">
          <div
            class="bg-background mx-2 mb-2 flex flex-shrink-0 items-center gap-1 rounded-lg px-2 py-1"
          >
            <ElTooltip
              :content="
                leftCollapsed
                  ? $t('ai-platform.workflow.panels.code.help.expandHelpPanel')
                  : $t('ai-platform.workflow.panels.code.help.collapseHelpPanel')
              "
              placement="bottom"
            >
              <ElButton size="small" link @click="leftCollapsed = !leftCollapsed">
                <PanelLeft
                  class="h-4 w-4 transition-transform duration-300"
                  :class="leftCollapsed ? 'rotate-180' : ''"
                />
              </ElButton>
            </ElTooltip>

            <ElDivider direction="vertical" class="!mx-1 !h-4" />

            <CodeEditorToolbar
              ref="codeEditorToolbarRef"
              :editor-ref="codeEditorRef"
              :code="localCode"
              :show-leading-divider="false"
              @clear="handleClearCode"
            />

            <ElTooltip
              :content="$t('ai-platform.workflow.panels.code.testRun')"
              placement="bottom"
            >
              <ElButton
                type="primary"
                plain
                size="small"
                :loading="testLoading"
                @click="emit('quick-test')"
              >
                <Play class="h-4 w-4" />
              </ElButton>
            </ElTooltip>

            <div class="min-w-0 flex-1" />

            <ElTooltip
              :content="
                rightCollapsed
                  ? $t('ai-platform.workflow.panels.code.codeScriptAI.expandAiPanel')
                  : $t('ai-platform.workflow.panels.code.codeScriptAI.collapseAiPanel')
              "
              placement="bottom"
            >
              <ElButton size="small" link @click="rightCollapsed = !rightCollapsed">
                <PanelRight
                  class="h-4 w-4 transition-transform duration-300"
                  :class="rightCollapsed ? '' : 'rotate-180'"
                />
              </ElButton>
            </ElTooltip>
          </div>

          <ElSplitter
            layout="vertical"
            class="mx-2 min-h-0 flex-1"
            @resize-end="handleConfigResize"
          >
            <ElSplitterPanel :size="55" :min="25">
              <div
                class="code-workflow-editor bg-background mx-2 h-full overflow-hidden rounded-lg"
              >
                <CodeEditor
                  ref="codeEditorRef"
                  v-model="localCode"
                  language="python"
                  height="100%"
                  :placeholder="$t('ai-platform.workflow.panels.code.codePlaceholder')"
                  :line-numbers="true"
                  :line-wrapping="false"
                  :fold-gutter="true"
                  :highlight-active-line="true"
                  :bracket-matching="true"
                  :autocompletion="true"
                  @history-change="handleHistoryChange"
                />
              </div>
            </ElSplitterPanel>

            <ElSplitterPanel :size="45" :min="20" class="mt-2">
              <div
                class="bg-background mx-2 h-full min-h-0 overflow-hidden rounded-lg"
              >
                <slot name="config-panel" />
              </div>
            </ElSplitterPanel>
          </ElSplitter>
        </div>
      </template>

      <template #right>
        <CodeScriptAIPanel
          ref="aiPanelRef"
          :current-code="localCode"
          :inputs="inputs"
          :output-variable="outputVariable"
          :timeout="timeout"
          :node-id="nodeId"
          @apply-code="handleApplyCode"
        />
      </template>
    </ScriptEditorThreeColumnLayout>
  </div>
</template>

<style scoped>
.code-workflow-editor :deep(.code-editor) {
  border: none;
  border-radius: 0;
}

.code-workflow-editor :deep(.code-editor:focus-within) {
  border-color: transparent;
}

.code-workflow-editor :deep(.cm-gutters) {
  border-right: none;
}

/* 默认隐藏编辑器与配置区之间的拖动条 */
:deep(.el-splitter-bar__dragger)::before,
:deep(.el-splitter-bar__dragger)::after {
  background-color: transparent !important;
}

:deep(.el-splitter-bar__collapse-icon) {
  background: transparent !important;
  opacity: 0 !important;
}
</style>
